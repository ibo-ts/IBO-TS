#!/bin/bash
# ==============================================================
# IBO-TS VPS Provisioning — Step 4: Monitoring Stack
# Run as root after 03-services-systemd.sh
# ==============================================================
set -euo pipefail

LOG_FILE="/var/log/ibo-ts-provision-04.log"
exec > >(tee -a "$LOG_FILE") 2>&1

echo "=== [$(date)] Starting Monitoring Stack Setup ==="

# ─── Create Monitoring Directory Structure ──────────────────
mkdir -p /opt/ibo-ts/monitoring/{prometheus,loki,grafana,alertmanager,promtail}
chown -R ibo-ts:ibo-ts /opt/ibo-ts/monitoring

# ─── Prometheus Configuration ───────────────────────────────
cat > /opt/ibo-ts/monitoring/prometheus.yml <<'EOF'
global:
  scrape_interval: 15s
  evaluation_interval: 15s
  external_labels:
    cluster: 'ibo-ts-vps'
    environment: 'production'

alerting:
  alertmanagers:
    - static_configs:
        - targets: ['alertmanager:9093']

rule_files:
  - '/etc/prometheus/rules/*.yml'

scrape_configs:
  # Prometheus self
  - job_name: 'prometheus'
    static_configs:
      - targets: ['localhost:9090']

  # Node Exporter (host metrics)
  - job_name: 'node'
    static_configs:
      - targets: ['host.docker.internal:9100']

  # Backend API (FastAPI instrumentator)
  - job_name: 'backend'
    metrics_path: '/metrics'
    static_configs:
      - targets: ['backend:3001']

  # Scanner
  - job_name: 'scanner'
    metrics_path: '/metrics'
    static_configs:
      - targets: ['scanner:5500']

  # Nginx (if nginx-prometheus-exporter added)
  - job_name: 'nginx'
    static_configs:
      - targets: ['nginx:9113']

  # Docker / Cadvisor
  - job_name: 'docker'
    static_configs:
      - targets: ['host.docker.internal:9323']

  # Cadvisor (container metrics)
  - job_name: 'cadvisor'
    static_configs:
      - targets: ['cadvisor:8080']
EOF

# ─── Prometheus Alert Rules ─────────────────────────────────
mkdir -p /opt/ibo-ts/monitoring/prometheus/rules
cat > /opt/ibo-ts/monitoring/prometheus/rules/ibo-ts-alerts.yml <<'EOF'
groups:
  - name: ibo-ts-infrastructure
    interval: 30s
    rules:
      - alert: ServiceDown
        expr: up == 0
        for: 2m
        labels:
          severity: critical
        annotations:
          summary: "Service {{ $labels.job }} ({{ $labels.instance }}) is down"
          description: "{{ $labels.job }} has been down for more than 2 minutes."

      - alert: HighErrorRate
        expr: |
          sum(rate(http_requests_total{status=~"5.."}[5m])) by (job, instance)
          /
          sum(rate(http_requests_total[5m])) by (job, instance)
          > 0.05
        for: 3m
        labels:
          severity: warning
        annotations:
          summary: "High 5xx error rate on {{ $labels.job }}"
          description: "Error rate > 5% for 3 minutes."

      - alert: HighLatency
        expr: |
          histogram_quantile(0.95, sum(rate(http_request_duration_seconds_bucket[5m])) by (le, job, instance)) > 2
        for: 5m
        labels:
          severity: warning
        annotations:
          summary: "High latency on {{ $labels.job }}"
          description: "P95 latency > 2s for 5 minutes."

  - name: ibo-ts-system
    interval: 60s
    rules:
      - alert: DiskSpaceCritical
        expr: |
          (node_filesystem_avail_bytes{mountpoint="/"} / node_filesystem_size_bytes{mountpoint="/"} ) < 0.15
        for: 5m
        labels:
          severity: critical
        annotations:
          summary: "Disk space critical on {{ $labels.instance }}"
          description: "Less than 15% disk space remaining."

      - alert: MemoryHigh
        expr: |
          (1 - (node_memory_MemAvailable_bytes / node_memory_MemTotal_bytes)) > 0.9
        for: 10m
        labels:
          severity: warning
        annotations:
          summary: "Memory usage high on {{ $labels.instance }}"
          description: "Memory usage > 90% for 10 minutes."

      - alert: CPULoadHigh
        expr: |
          node_load1 > (count by (instance) (node_cpu_seconds_total{mode="system"}) * 2)
        for: 15m
        labels:
          severity: warning
        annotations:
          summary: "CPU load high on {{ $labels.instance }}"
          description: "1-minute load average > 2x CPU cores for 15 minutes."

  - name: ibo-ts-application
    interval: 60s
    rules:
      - alert: ScannerSilent
        expr: |
          time() - scanner_last_signal_timestamp > 300
        for: 5m
        labels:
          severity: warning
        annotations:
          summary: "Scanner not emitting signals"
          description: "No new signals for 5 minutes."

      - alert: DBConnectionFailed
        expr: |
          increase(db_connection_errors_total[5m]) > 10
        for: 1m
        labels:
          severity: critical
        annotations:
          summary: "Database connection failures"
          description: "More than 10 DB connection errors in 5 minutes."

      - alert: ActiveUsersDrop
        expr: |
          (active_users offset 5m - active_users) / active_users offset 5m > 0.5
        for: 5m
        labels:
          severity: warning
        annotations:
          summary: "Active users dropped significantly"
          description: "Active users dropped > 50% in 5 minutes."

      - alert: SubscriptionRevenueDrop
        expr: |
          (subscription_revenue offset 1h - subscription_revenue) / subscription_revenue offset 1h > 0.3
        for: 10m
        labels:
          severity: warning
        annotations:
          summary: "Subscription revenue dropped"
          description: "Revenue dropped > 30% in 1 hour."
EOF

# ─── Loki Configuration ─────────────────────────────────────
cat > /opt/ibo-ts/monitoring/loki-config.yaml <<'EOF'
auth_enabled: false

server:
  http_listen_port: 3100
  grpc_listen_port: 9096

common:
  path_prefix: /loki
  storage:
    filesystem:
      chunks_directory: /loki/chunks
      rules_directory: /loki/rules
  replication_factor: 1
  ring:
    instance_addr: 127.0.0.1
    kvstore:
      store: inmemory

schema_config:
  configs:
    - from: 2024-01-01
      store: boltdb-shipper
      object_store: filesystem
      schema: v11
      index:
        prefix: index_
        period: 24h

limits_config:
  reject_old_samples: true
  reject_old_samples_max_age: 168h
  ingestion_rate_mb: 20
  ingestion_burst_size_mb: 50

compactor:
  working_directory: /loki/compactor
  shared_store: filesystem
  compaction_interval: 10m
  retention_enabled: true
  retention_delete_delay: 2h
  delete_request_store: filesystem
EOF

# ─── Promtail Configuration ─────────────────────────────────
cat > /opt/ibo-ts/monitoring/promtail-config.yaml <<'EOF'
server:
  http_listen_port: 9080
  grpc_listen_port: 0

positions:
  filename: /tmp/positions.yaml

clients:
  - url: http://loki:3100/loki/api/v1/push

scrape_configs:
  - job_name: docker-containers
    static_configs:
      - targets:
          - localhost
        labels:
          job: docker
          __path__: /var/lib/docker/containers/*/*.log
    pipeline_stages:
      - json:
          expressions:
            container: container_name
            stream: stream
            log: log
      - labels:
          container:
          stream:
      - timestamp:
          source: time
          format: RFC3339Nano

  - job_name: nginx-access
    static_configs:
      - targets:
          - localhost
        labels:
          job: nginx
          type: access
          __path__: /var/log/nginx/access.log
    pipeline_stages:
      - regex:
          expression: '^(?P<remote_addr>\S+) - (?P<remote_user>\S+) \[(?P<time_local>[^\]]+)\] "(?P<request>[^"]+)" (?P<status>\d+) (?P<body_bytes_sent>\d+) "(?P<http_referer>[^"]*)" "(?P<http_user_agent>[^"]*)"'
      - labels:
          status:
          type:

  - job_name: nginx-error
    static_configs:
      - targets:
          - localhost
        labels:
          job: nginx
          type: error
          __path__: /var/log/nginx/error.log

  - job_name: ibo-ts-application
    static_configs:
      - targets:
          - localhost
        labels:
          job: ibo-ts-app
          __path__: /opt/ibo-ts/logs/*.log
EOF

# ─── Grafana Datasources ────────────────────────────────────
mkdir -p /opt/ibo-ts/monitoring/grafana/provisioning/datasources
cat > /opt/ibo-ts/monitoring/grafana/provisioning/datasources/datasources.yaml <<'EOF'
apiVersion: 1

datasources:
  - name: Prometheus
    type: prometheus
    access: proxy
    url: http://prometheus:9090
    isDefault: true
    editable: false
    jsonData:
      timeInterval: "15s"

  - name: Loki
    type: loki
    access: proxy
    url: http://loki:3100
    editable: false
    jsonData:
      maxLines: 1000
      derivedFields:
        - name: traceId
          matcherRegex: "trace[=:]([a-f0-9]+)"
          url: "http://jaeger:16686/trace/$${__value.raw}"
EOF

# ─── Grafana Dashboards Provisioning ────────────────────────
mkdir -p /opt/ibo-ts/monitoring/grafana/provisioning/dashboards
cat > /opt/ibo-ts/monitoring/grafana/provisioning/dashboards/dashboards.yaml <<'EOF'
apiVersion: 1

providers:
  - name: 'IBO-TS Dashboards'
    orgId: 1
    folder: 'IBO-TS'
    type: file
    disableDeletion: false
    updateIntervalSeconds: 30
    allowUiUpdates: true
    options:
      path: /var/lib/grafana/dashboards
EOF

# ─── Grafana Dashboards (JSON) ──────────────────────────────
mkdir -p /opt/ibo-ts/monitoring/grafana/dashboards

# System Overview Dashboard
cat > /opt/ibo-ts/monitoring/grafana/dashboards/system-overview.json <<'EOF'
{
  "dashboard": {
    "title": "IBO-TS System Overview",
    "uid": "ibo-ts-system",
    "tags": ["ibo-ts", "system"],
    "timezone": "utc",
    "panels": [
      {
        "title": "CPU Usage",
        "type": "graph",
        "datasource": "Prometheus",
        "targets": [
          { "expr": "100 - (avg by(instance) (rate(node_cpu_seconds_total{mode=\"idle\"}[5m])) * 100)", "legendFormat": "{{instance}}" }
        ],
        "gridPos": {"x": 0, "y": 0, "w": 12, "h": 8}
      },
      {
        "title": "Memory Usage",
        "type": "graph",
        "datasource": "Prometheus",
        "targets": [
          { "expr": "(1 - (node_memory_MemAvailable_bytes / node_memory_MemTotal_bytes)) * 100", "legendFormat": "Memory %" }
        ],
        "gridPos": {"x": 12, "y": 0, "w": 12, "h": 8}
      },
      {
        "title": "Disk Usage",
        "type": "gauge",
        "datasource": "Prometheus",
        "targets": [
          { "expr": "(1 - (node_filesystem_avail_bytes{mountpoint=\"/\"} / node_filesystem_size_bytes{mountpoint=\"/\"})) * 100", "legendFormat": "Disk %" }
        ],
        "gridPos": {"x": 0, "y": 8, "w": 6, "h": 8}
      },
      {
        "title": "Network I/O",
        "type": "graph",
        "datasource": "Prometheus",
        "targets": [
          { "expr": "rate(node_network_receive_bytes_total[5m])", "legendFormat": "RX {{device}}" },
          { "expr": "rate(node_network_transmit_bytes_total[5m])", "legendFormat": "TX {{device}}" }
        ],
        "gridPos": {"x": 6, "y": 8, "w": 18, "h": 8}
      },
      {
        "title": "Docker Containers Status",
        "type": "table",
        "datasource": "Prometheus",
        "targets": [
          { "expr": "up{job=~\"backend|scanner|nginx|cadvisor\"}", "legendFormat": "{{job}}" }
        ],
        "gridPos": {"x": 0, "y": 16, "w": 24, "h": 8}
      }
    ],
    "time": {"from": "now-1h", "to": "now"},
    "refresh": "30s"
  }
}
EOF

# Application Dashboard
cat > /opt/ibo-ts/monitoring/grafana/dashboards/application.json <<'EOF'
{
  "dashboard": {
    "title": "IBO-TS Application Metrics",
    "uid": "ibo-ts-app",
    "tags": ["ibo-ts", "application"],
    "timezone": "utc",
    "panels": [
      {
        "title": "HTTP Requests Rate",
        "type": "graph",
        "datasource": "Prometheus",
        "targets": [
          { "expr": "sum(rate(http_requests_total[5m])) by (job, method, path)", "legendFormat": "{{job}} {{method}} {{path}}" }
        ],
        "gridPos": {"x": 0, "y": 0, "w": 12, "h": 8}
      },
      {
        "title": "HTTP Error Rate",
        "type": "graph",
        "datasource": "Prometheus",
        "targets": [
          { "expr": "sum(rate(http_requests_total{status=~\"5..\"}[5m])) by (job)", "legendFormat": "5xx {{job}}" },
          { "expr": "sum(rate(http_requests_total{status=~\"4..\"}[5m])) by (job)", "legendFormat": "4xx {{job}}" }
        ],
        "gridPos": {"x": 12, "y": 0, "w": 12, "h": 8}
      },
      {
        "title": "Request Latency (P95)",
        "type": "graph",
        "datasource": "Prometheus",
        "targets": [
          { "expr": "histogram_quantile(0.95, sum(rate(http_request_duration_seconds_bucket[5m])) by (le, job))", "legendFormat": "P95 {{job}}" }
        ],
        "gridPos": {"x": 0, "y": 8, "w": 12, "h": 8}
      },
      {
        "title": "Active Users",
        "type": "graph",
        "datasource": "Prometheus",
        "targets": [
          { "expr": "active_users", "legendFormat": "Active Users" }
        ],
        "gridPos": {"x": 12, "y": 8, "w": 12, "h": 8}
      },
      {
        "title": "Signals Generated",
        "type": "graph",
        "datasource": "Prometheus",
        "targets": [
          { "expr": "rate(scanner_signals_generated_total[5m])", "legendFormat": "Signals/sec" }
        ],
        "gridPos": {"x": 0, "y": 16, "w": 12, "h": 8}
      },
      {
        "title": "Subscription Revenue",
        "type": "graph",
        "datasource": "Prometheus",
        "targets": [
          { "expr": "subscription_revenue", "legendFormat": "Revenue (USDT)" }
        ],
        "gridPos": {"x": 12, "y": 16, "w": 12, "h": 8}
      }
    ],
    "time": {"from": "now-1h", "to": "now"},
    "refresh": "30s"
  }
}
EOF

# ─── Alertmanager Configuration ─────────────────────────────
cat > /opt/ibo-ts/monitoring/alertmanager.yml <<'EOF'
global:
  resolve_timeout: 5m

route:
  group_by: ['alertname', 'job', 'severity']
  group_wait: 30s
  group_interval: 5m
  repeat_interval: 4h
  receiver: 'default'
  routes:
    - match:
        severity: critical
      receiver: 'critical-alerts'
      continue: true
    - match:
        severity: warning
      receiver: 'warning-alerts'

receivers:
  - name: 'default'
    webhook_configs:
      - url: 'http://backend:3000/api/v1/alerts/webhook'
        send_resolved: true

  - name: 'critical-alerts'
    webhook_configs:
      - url: 'http://backend:3000/api/v1/alerts/webhook'
        send_resolved: true

  - name: 'warning-alerts'

inhibit_rules:
  - source_match:
      severity: 'critical'
    target_match:
      severity: 'warning'
    equal: ['alertname', 'job', 'instance']
EOF

# ─── Docker Compose for Monitoring Stack ────────────────────
cat > /opt/ibo-ts/docker-compose.monitoring.yml <<'EOF'
# Monitoring Stack — deploy with: docker compose -f docker-compose.yml -f docker-compose.monitoring.yml up -d
services:
  prometheus:
    image: prom/prometheus:v2.54.1
    container_name: ibo-ts-prometheus
    restart: unless-stopped
    ports: ["9090:9090"]
    volumes:
      - ./monitoring/prometheus.yml:/etc/prometheus/prometheus.yml:ro
      - ./monitoring/prometheus/rules:/etc/prometheus/rules:ro
      - prometheus_data:/prometheus
    networks: [ibo-net]
    command:
      - '--config.file=/etc/prometheus/prometheus.yml'
      - '--storage.tsdb.path=/prometheus'
      - '--storage.tsdb.retention.time=30d'
      - '--web.enable-lifecycle'
    healthcheck:
      test: ["CMD", "wget", "-q", "--spider", "http://localhost:9090/-/healthy"]
      interval: 30s
      timeout: 10s
      retries: 3

  node-exporter:
    image: prom/node-exporter:v1.8.2
    container_name: ibo-ts-node-exporter
    restart: unless-stopped
    pid: host
    network_mode: host
    volumes:
      - /:/host:ro,rslave
      - /proc:/host/proc:ro
      - /sys:/host/sys:ro
    command:
      - '--path.rootfs=/host'
      - '--collector.filesystem.mount-points-exclude=^/(sys|proc|dev|host|etc)($$|/)'

  cadvisor:
    image: gcr.io/cadvisor/cadvisor:v0.49.1
    container_name: ibo-ts-cadvisor
    restart: unless-stopped
    ports: ["8081:8080"]
    volumes:
      - /:/rootfs:ro
      - /var/run:/var/run:ro
      - /sys:/sys:ro
      - /var/lib/docker/:/var/lib/docker:ro
      - /dev/disk/:/dev/disk:ro
    networks: [ibo-net]

  loki:
    image: grafana/loki:2.9.8
    container_name: ibo-ts-loki
    restart: unless-stopped
    ports: ["3100:3100"]
    volumes:
      - ./monitoring/loki-config.yaml:/etc/loki/local-config.yaml:ro
      - loki_data:/loki
    networks: [ibo-net]

  promtail:
    image: grafana/promtail:2.9.8
    container_name: ibo-ts-promtail
    restart: unless-stopped
    volumes:
      - /var/log:/var/log:ro
      - /opt/ibo-ts/logs:/opt/ibo-ts/logs:ro
      - /var/lib/docker/containers:/var/lib/docker/containers:ro
      - ./monitoring/promtail-config.yaml:/etc/promtail/config.yml:ro
    networks: [ibo-net]
    depends_on: [loki]

  grafana:
    image: grafana/grafana:11.2.0
    container_name: ibo-ts-grafana
    restart: unless-stopped
    ports: ["3000:3000"]
    environment:
      - GF_SECURITY_ADMIN_USER=admin
      - GF_SECURITY_ADMIN_PASSWORD=${GRAFANA_PASSWORD:-admin}
      - GF_USERS_ALLOW_SIGN_UP=false
      - GF_SERVER_ROOT_URL=https://monitor.ibo-ts.com
    volumes:
      - ./monitoring/grafana/provisioning:/etc/grafana/provisioning:ro
      - ./monitoring/grafana/dashboards:/var/lib/grafana/dashboards:ro
      - grafana_data:/var/lib/grafana
    networks: [ibo-net]
    depends_on: [prometheus, loki]
    healthcheck:
      test: ["CMD", "wget", "-q", "--spider", "http://localhost:3000/api/health"]
      interval: 30s
      timeout: 10s
      retries: 3

  alertmanager:
    image: prom/alertmanager:v0.27.0
    container_name: ibo-ts-alertmanager
    restart: unless-stopped
    ports: ["9093:9093"]
    volumes:
      - ./monitoring/alertmanager.yml:/etc/alertmanager/alertmanager.yml:ro
      - alertmanager_data:/alertmanager
    networks: [ibo-net]

volumes:
  prometheus_data:
    driver: local
  loki_data:
    driver: local
  grafana_data:
    driver: local
  alertmanager_data:
    driver: local

EOF

# ─── Systemd Service for Monitoring Stack ───────────────────
cat > /etc/systemd/system/ibo-ts-monitoring.service <<'EOF'
[Unit]
Description=IBO-TS Monitoring Stack (Prometheus, Grafana, Loki, Alertmanager)
Requires=docker.service ibo-ts-stack.service
After=docker.service ibo-ts-stack.service network-online.target
Wants=network-online.target

[Service]
Type=oneshot
RemainAfterExit=yes
WorkingDirectory=/opt/ibo-ts
User=ibo-ts
Group=ibo-ts
Environment=COMPOSE_PROJECT_NAME=ibo-ts
ExecStart=/usr/bin/docker compose -f docker-compose.yml -f docker-compose.monitoring.yml up -d
ExecStop=/usr/bin/docker compose -f docker-compose.yml -f docker-compose.monitoring.yml down
TimeoutStartSec=180
TimeoutStopSec=60

[Install]
WantedBy=multi-user.target
EOF

systemctl daemon-reload
systemctl enable ibo-ts-monitoring.service
echo "Created and enabled ibo-ts-monitoring.service"

# ─── Grafana Password (generate if not set) ─────────────────
if [ -z "${GRAFANA_PASSWORD:-}" ]; then
    GRAFANA_PASSWORD=$(openssl rand -base64 16 | tr -d '/+=')
    echo "GRAFANA_PASSWORD=$GRAFANA_PASSWORD" >> /opt/ibo-ts/.env
    echo "Generated Grafana password: $GRAFANA_PASSWORD"
fi

echo ""
echo "=== [$(date)] Monitoring Stack Setup COMPLETE ==="
echo "To start: systemctl start ibo-ts-monitoring"
echo "Access: https://monitor.ibo-ts.com (admin / \$GRAFANA_PASSWORD)"