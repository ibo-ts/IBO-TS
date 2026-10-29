#!/bin/bash
# ==============================================================
# IBO-TS VPS Provisioning — Step 1: Base System Setup
# Run as root on fresh Debian 13 (trixie) VPS
# ==============================================================
set -euo pipefail

LOG_FILE="/var/log/ibo-ts-provision.log"
exec > >(tee -a "$LOG_FILE") 2>&1

echo "=== [$(date)] Starting IBO-TS VPS Base Setup ==="

# ─── Non-root user ──────────────────────────────────────────
IBO_USER="ibo-ts"
getent group docker >/dev/null || groupadd docker
getent group sudo >/dev/null || groupadd sudo
if ! id "$IBO_USER" &>/dev/null; then
    useradd -m -s /bin/bash -G docker,sudo "$IBO_USER"
    echo "Created user: $IBO_USER"
else
    usermod -aG docker,sudo "$IBO_USER"
    echo "User $IBO_USER exists, added to docker/sudo groups"
fi

# ─── Install SSH key for ibo-ts user (before hardening!) ────
mkdir -p /home/ibo-ts/.ssh
chmod 700 /home/ibo-ts/.ssh
if [ -f /root/.ssh/authorized_keys ]; then
    cp /root/.ssh/authorized_keys /home/ibo-ts/.ssh/authorized_keys
    chown -R ibo-ts:ibo-ts /home/ibo-ts/.ssh
    chmod 600 /home/ibo-ts/.ssh/authorized_keys
    echo "SSH key copied to ibo-ts user"
else
    echo "WARNING: /root/.ssh/authorized_keys missing — SSH hardening may lock you out!"
fi

# ─── SSH Hardening ──────────────────────────────────────────
SSHD_CONFIG="/etc/ssh/sshd_config"
cp "$SSHD_CONFIG" "${SSHD_CONFIG}.bak.$(date +%s)"

cat > /etc/ssh/sshd_config.d/99-ibo-ts-hardening.conf <<'EOF'
# IBO-TS SSH Hardening
Port 22
Protocol 2

# Authentication
PermitRootLogin no
PubkeyAuthentication yes
PasswordAuthentication no
PermitEmptyPasswords no
ChallengeResponseAuthentication no
UsePAM yes

# Key types
PubkeyAcceptedAlgorithms ssh-ed25519,ssh-rsa
HostKeyAlgorithms ssh-ed25519,ssh-rsa

# Sessions
ClientAliveInterval 300
ClientAliveCountMax 2
MaxAuthTries 3
MaxSessions 4
LoginGraceTime 30

# Restrictions
AllowUsers ibo-ts
DenyUsers root
AllowGroups ibo-ts docker sudo

# Logging
SyslogFacility AUTH
LogLevel VERBOSE

# Security
X11Forwarding no
AllowTcpForwarding no
AllowAgentForwarding no
PermitTunnel no
DebianBanner no
EOF

systemctl reload sshd
echo "SSH hardened (root login disabled, keys only, ibo-ts user only)"

# ─── Firewall (ufw) ─────────────────────────────────────────
apt-get update -qq
apt-get install -y -qq ufw fail2ban curl wget gnupg2 ca-certificates lsb-release

ufw --force reset
ufw default deny incoming
ufw default allow outgoing
ufw allow 22/tcp comment 'SSH'
ufw allow 80/tcp comment 'HTTP (nginx)'
ufw allow 443/tcp comment 'HTTPS (nginx)'
# Docker ports (internal only, not exposed)
# ufw allow 3001/tcp comment 'Backend API (internal)'
# ufw allow 5500/tcp comment 'Scanner (internal)'
ufw --force enable
echo "UFW configured: 22, 80, 443 allowed"

# ─── Fail2ban ───────────────────────────────────────────────
cat > /etc/fail2ban/jail.d/ibo-ts.local <<'EOF'
[sshd]
enabled = true
port = ssh
filter = sshd
logpath = /var/log/auth.log
maxretry = 3
bantime = 3600
findtime = 600
backend = systemd

[nginx-http-auth]
enabled = true
filter = nginx-http-auth
logpath = /var/log/nginx/error.log
maxretry = 3
bantime = 3600

[nginx-botsearch]
enabled = true
filter = nginx-botsearch
logpath = /var/log/nginx/access.log
maxretry = 2
bantime = 86400

[nginx-limit-req]
enabled = true
filter = nginx-limit-req
logpath = /var/log/nginx/error.log
maxretry = 5
bantime = 3600
EOF

systemctl enable --now fail2ban
echo "Fail2ban configured and started"

# ─── Automatic Security Updates ─────────────────────────────
apt-get install -y -qq unattended-upgrades apt-listchanges
cat > /etc/apt/apt.conf.d/51-ibo-ts-unattended <<'EOF'
Unattended-Upgrade::Allowed-Origins {
    "${distro_id}:${distro_codename}-security";
    "${distro_id}:${distro_codename}-updates";
    "origin=Debian,codename=${distro_codename},label=Debian-Security";
};
Unattended-Upgrade::Package-Blacklist { };
Unattended-Upgrade::AutoFixInterruptedDpkg "true";
Unattended-Upgrade::MinimalSteps "true";
Unattended-Upgrade::Remove-Unused-Kernel-Packages "true";
Unattended-Upgrade::Remove-New-Unused-Dependencies "true";
Unattended-Upgrade::Automatic-Reboot "false";
Unattended-Upgrade::Mail "root";
Unattended-Upgrade::MailReport "on-change";
EOF

systemctl enable --now unattended-upgrades
echo "Unattended upgrades enabled"

# ─── Time Synchronization ───────────────────────────────────
timedatectl set-timezone UTC
if systemctl list-unit-files | grep -q systemd-timesyncd; then
    systemctl enable --now systemd-timesyncd
elif systemctl list-unit-files | grep -q chrony; then
    systemctl enable --now chrony
fi
echo "Timezone set to UTC, NTP enabled"

# ─── Essential Packages ─────────────────────────────────────
apt-get install -y -qq \
    git \
    htop \
    iotop \
    ncdu \
    jq \
    tree \
    vim \
    rsync \
    cron \
    logrotate \
    net-tools \
    iproute2 \
    dnsutils
# NOTE: no certbot/host-nginx here. TLS terminates at the Cloudflare edge;
# the origin nginx runs in Docker and must own port 80 on the host.

echo "Essential packages installed"

# ─── Directory Structure ────────────────────────────────────
mkdir -p /opt/ibo-ts/{data,backups,logs,nginx/ssl,panel}
chown -R ibo-ts:ibo-ts /opt/ibo-ts
chmod 750 /opt/ibo-ts
chmod 700 /opt/ibo-ts/backups
echo "Directory structure created at /opt/ibo-ts"

# ─── Docker Installation ────────────────────────────────────
if ! command -v docker &>/dev/null; then
    curl -fsSL https://get.docker.com | sh
    usermod -aG docker ibo-ts
    systemctl enable --now docker
    echo "Docker installed and enabled"
else
    echo "Docker already installed: $(docker --version)"
fi

# ─── Docker Compose (plugin) ────────────────────────────────
if ! docker compose version &>/dev/null; then
    apt-get install -y -qq docker-compose-plugin
    echo "Docker Compose plugin installed"
fi

# ─── Cloudflared ────────────────────────────────────────────
if ! command -v cloudflared &>/dev/null; then
    ARCH=$(dpkg --print-architecture)
    case "$ARCH" in
        amd64) CF_ARCH="amd64" ;;
        arm64) CF_ARCH="arm64" ;;
        *) echo "Unsupported arch: $ARCH"; exit 1 ;;
    esac
    curl -fsSL "https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-linux-${CF_ARCH}.deb" -o /tmp/cloudflared.deb
    dpkg -i /tmp/cloudflared.deb
    rm /tmp/cloudflared.deb
    echo "Cloudflared installed: $(cloudflared --version)"
else
    echo "Cloudflared already installed: $(cloudflared --version)"
fi

# ─── Logrotate for IBO-TS ───────────────────────────────────
cat > /etc/logrotate.d/ibo-ts <<'EOF'
/opt/ibo-ts/logs/*.log {
    daily
    missingok
    rotate 30
    compress
    delaycompress
    notifempty
    create 640 ibo-ts ibo-ts
    sharedscripts
    postrotate
        docker kill -s USR1 ibo-ts-nginx 2>/dev/null || true
    endscript
}

/var/log/nginx/*.log {
    daily
    missingok
    rotate 14
    compress
    delaycompress
    notifempty
    create 640 www-data adm
    sharedscripts
    postrotate
        [ -f /var/run/nginx.pid ] && kill -USR1 $(cat /var/run/nginx.pid) 2>/dev/null || true
    endscript
}
EOF

echo "Logrotate configured for IBO-TS"

# ─── Kernel Parameters (Security & Performance) ─────────────
cat > /etc/sysctl.d/99-ibo-ts.conf <<'EOF'
# Network security
net.ipv4.conf.all.rp_filter = 1
net.ipv4.conf.default.rp_filter = 1
net.ipv4.conf.all.accept_redirects = 0
net.ipv4.conf.default.accept_redirects = 0
net.ipv4.conf.all.send_redirects = 0
net.ipv4.icmp_echo_ignore_broadcasts = 1
net.ipv4.icmp_ignore_bogus_error_responses = 1
net.ipv4.tcp_syncookies = 1
net.ipv6.conf.all.accept_redirects = 0
net.ipv6.conf.default.accept_redirects = 0

# Performance
net.core.somaxconn = 65535
net.core.netdev_max_backlog = 5000
net.ipv4.tcp_max_syn_backlog = 8192
net.ipv4.tcp_fin_timeout = 15
net.ipv4.tcp_keepalive_time = 300
net.ipv4.tcp_keepalive_intvl = 30
net.ipv4.tcp_keepalive_probes = 5

# File handles
fs.file-max = 1000000
fs.inotify.max_user_watches = 524288
EOF

sysctl --system
echo "Kernel parameters applied"

# ─── Swap (if not present, create 4GB) ──────────────────────
if ! swapon --show | grep -q '^/'; then
    fallocate -l 4G /swapfile
    chmod 600 /swapfile
    mkswap /swapfile
    swapon /swapfile
    echo '/swapfile none swap sw 0 0' >> /etc/fstab
    echo "4GB swap created and enabled"
fi

# ─── Verify Setup ───────────────────────────────────────────
echo ""
echo "=== VERIFICATION ==="
echo "OS: $(lsb_release -ds)"
echo "Kernel: $(uname -r)"
echo "User: $(id ibo-ts)"
echo "Docker: $(docker --version)"
echo "Docker Compose: $(docker compose version)"
echo "Cloudflared: $(cloudflared --version)"
echo "UFW Status: $(ufw status)"
echo "Fail2ban: $(systemctl is-active fail2ban)"
echo "SSH Config Test: $(sshd -t && echo OK || echo FAIL)"
echo "Time: $(timedatectl show --property=Timezone --value)"
echo ""
echo "=== [$(date)] Base Setup COMPLETE ==="
echo "Next: Run 02-deploy-code.sh as ibo-ts user"