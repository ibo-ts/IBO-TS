#!/usr/bin/env bash
# =================================================================
# IBO-TS Android — Keystore Setup
# فقط یک بار اجرا کن — بعد keystore رو هرگز پاک نکن!
# =================================================================
set -e

GREEN='\033[0;32m'; YELLOW='\033[1;33m'; RED='\033[0;31m'; NC='\033[0m'

echo -e "${GREEN}IBO-TS Android — Keystore Setup${NC}"
echo "================================="
echo ""
echo -e "${YELLOW}⚠️  مهم: این keystore را هرگز پاک نکن!${NC}"
echo "    هر بار که APK با همین keystore امضا بشه، Play Protect کمتر warning میده."
echo "    اگه keystore عوض بشه، از صفر شروع می‌شه."
echo ""

mkdir -p app/keystore

# Ensure keytool (JDK) is available — helpful in fresh Codespaces
if ! command -v keytool &>/dev/null; then
    echo -e "${YELLOW}keytool not found — installing JDK...${NC}"
    if command -v apt-get &>/dev/null; then
        sudo apt-get update -qq && sudo apt-get install -y -qq default-jdk-headless || \
            sudo apt-get install -y -qq openjdk-17-jdk-headless
    elif command -v brew &>/dev/null; then
        brew install openjdk
    else
        echo -e "${RED}keytool unavailable. Install JDK 17 manually, then rerun.${NC}"
        exit 1
    fi
fi

KEYSTORE_FILE="app/keystore/ibo-ts-release.jks"
KEYSTORE_PASSWORD="${KEYSTORE_PASSWORD:-${1:-}}"
if [ -z "$KEYSTORE_PASSWORD" ]; then
    echo -e "${RED}Set KEYSTORE_PASSWORD (or pass it as the first argument) before generating a release keystore.${NC}"
    exit 1
fi

if [ -f "$KEYSTORE_FILE" ]; then
    echo -e "${GREEN}✓ Keystore already exists: $KEYSTORE_FILE${NC}"
    echo "  حجم: $(du -sh $KEYSTORE_FILE | cut -f1)"
else
    echo "Generating new keystore (validity: 27 years)..."
    echo ""
    
    # Use non-interactive generation with provided DN
    keytool -genkey -v \
        -keystore "$KEYSTORE_FILE" \
        -alias ibots \
        -keyalg RSA \
        -keysize 2048 \
        -validity 10000 \
        -dname "CN=IBO-TS Trading, OU=Mobile, O=IBO-TS, L=Tehran, ST=Tehran, C=IR" \
        -storepass "$KEYSTORE_PASSWORD" \
        -keypass   "$KEYSTORE_PASSWORD"

    echo ""
    echo -e "${GREEN}✓ Keystore created: $KEYSTORE_FILE${NC}"
fi

echo ""
echo -e "${YELLOW}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo -e "${YELLOW}  GitHub Secrets — کپی این مقادیر را در GitHub بزن${NC}"
echo -e "${YELLOW}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo ""
echo -e "${GREEN}KEYSTORE_BASE64:${NC}"
base64 -w0 "$KEYSTORE_FILE"
echo ""
echo ""
echo -e "${GREEN}KEYSTORE_PASSWORD:${NC}  [set this secret in GitHub Actions]"
echo -e "${GREEN}KEY_ALIAS:${NC}          ibots"
echo -e "${GREEN}KEY_PASSWORD:${NC}       [same value as KEYSTORE_PASSWORD]"
echo ""
echo -e "${YELLOW}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo ""
echo "  مراحل GitHub:"
echo "  1. برو به: github.com/USERNAME/REPO → Settings → Secrets → Actions"
echo "  2. برای هر مقدار بالا یه secret جدید بساز"
echo "  3. بعدش:"
echo ""
echo "     git tag v2.1.0"
echo "     git push origin v2.1.0"
echo ""
echo -e "${GREEN}  ✅ GitHub خودکار APK می‌سازه و Release می‌کنه!${NC}"
