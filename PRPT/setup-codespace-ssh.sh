#!/data/data/com.termux/files/usr/bin/bash
set -Eeuo pipefail

CONFIG_DIR="$HOME/.config/ibo-ts-codespace"
CODESPACE_FILE="$CONFIG_DIR/codespace_name"
RUN_FILE="$HOME/run.sh"

fail() { printf '\n[ERROR] %s\n' "$*" >&2; exit 1; }

[[ -d /data/data/com.termux/files/usr ]] || fail "این اسکریپت برای Termux نوشته شده است."

command -v pkg >/dev/null 2>&1 || fail "مدیر بسته Termux پیدا نشد."
pkg update -y
pkg install -y gh openssh

mkdir -p "$CONFIG_DIR" "$HOME/.ssh" "$HOME/.config/gh"
chmod 700 "$CONFIG_DIR" "$HOME/.ssh" "$HOME/.config/gh"

unset GH_TOKEN GITHUB_TOKEN GH_ENTERPRISE_TOKEN
printf '\nتوکن GitHub را وارد کن؛ ورودی مخفی است. توکن را در چت یا فایل اسکریپت قرار نده.\n'
read -r -s -p "GitHub PAT: " TOKEN
printf '\n'
[[ -n "$TOKEN" ]] || fail "توکن خالی است."

if ! printf '%s' "$TOKEN" | gh auth login --hostname github.com --with-token; then
  unset TOKEN
  fail "ورود GitHub ناموفق بود. اعتبار توکن، مجوزها و محدودیت‌های سازمان را بررسی کن."
fi
unset TOKEN

[[ ! -f "$HOME/.config/gh/hosts.yml" ]] || chmod 600 "$HOME/.config/gh/hosts.yml"
gh auth status --hostname github.com || fail "وضعیت ورود GitHub تأیید نشد."

printf '\nCodespaces در حساب:\n'
gh codespace list || fail "فهرست Codespaces دریافت نشد."

NAMES="$(gh codespace list --json name --jq '.[].name')" || fail "خواندن نام Codespace ناموفق بود."
[[ -n "$NAMES" ]] || fail "هیچ Codespaceای برای این حساب پیدا نشد."

printf '\nنام دقیق Codespace را از فهرست بالا وارد کن:\n'
read -r -p "Codespace name: " CODESPACE
[[ -n "$CODESPACE" ]] || fail "نام Codespace خالی است."
printf '%s\n' "$NAMES" | grep -Fxq -- "$CODESPACE" || fail "نام واردشده در فهرست Codespaces نیست."

printf '%s\n' "$CODESPACE" > "$CODESPACE_FILE"
chmod 600 "$CODESPACE_FILE"

cat > "$RUN_FILE" <<'RUN'
#!/data/data/com.termux/files/usr/bin/bash
set -Eeuo pipefail
CONFIG_DIR="$HOME/.config/ibo-ts-codespace"
CODESPACE_FILE="$CONFIG_DIR/codespace_name"
unset GH_TOKEN GITHUB_TOKEN GH_ENTERPRISE_TOKEN

command -v gh >/dev/null 2>&1 || { echo "[ERROR] gh نصب نیست."; exit 1; }
command -v ssh >/dev/null 2>&1 || { echo "[ERROR] openssh نصب نیست."; exit 1; }
[[ -s "$CODESPACE_FILE" ]] || { echo "[ERROR] نام Codespace ذخیره نشده؛ setup را دوباره اجرا کن."; exit 1; }
gh auth status --hostname github.com >/dev/null 2>&1 || { echo "[ERROR] ورود GitHub معتبر نیست؛ setup را دوباره اجرا کن."; exit 1; }

CODESPACE="$(cat "$CODESPACE_FILE")"
echo "Connecting to Codespace: $CODESPACE"
echo "برای خروج از نشست SSH دستور exit را وارد کن."
exec gh codespace ssh --codespace "$CODESPACE"
RUN
chmod 700 "$RUN_FILE"

printf '\nراه‌اندازی تمام شد. فایل اتصال مجدد: %s\n' "$RUN_FILE"
printf 'برای اتصال: ~/run.sh\n'
printf 'اکنون اتصال اولیه شروع می‌شود...\n'
exec "$RUN_FILE"
