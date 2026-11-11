import io, os, sys

# Add backend to path
sys.path.insert(0, os.path.join(os.getcwd(), 'backend'))

# Test 1: AES-256-GCM crypto round-trip
from core.vault.crypto import encrypt_secret, decrypt_secret, mask_secret
plain = "my-secret-api-key-12345"
enc = encrypt_secret(plain)
dec = decrypt_secret(enc)
assert dec == plain, f"Crypto round-trip failed: {dec!r} != {plain!r}"
assert enc != plain, "Ciphertext must differ from plaintext"
assert mask_secret(plain) == "my-s***2345", f"Mask failed: {mask_secret(plain)}"
print("[OK] AES-256-GCM crypto round-trip + mask")

# Test 2: JWT refresh/revocation
from core.auth_utils import (create_access_token, verify_access_token,
                             create_refresh_token, verify_refresh_token,
                             revoke_refresh_token, is_refresh_token_revoked)
at = create_access_token("u1", "a@b.com", "user")
assert verify_access_token(at)["sub"] == "u1"
rt = create_refresh_token("u1", "a@b.com", "user")
assert verify_refresh_token(rt)["sub"] == "u1"
assert not is_refresh_token_revoked(rt)
revoke_refresh_token(rt)
assert is_refresh_token_revoked(rt)
assert verify_refresh_token(rt) is None
print("[OK] JWT refresh/revocation lifecycle")

# Test 3: Key vault loads desktop keys
from core.ai_switcher.key_vault import key_vault
summary = key_vault.get_summary()
print(f"[OK] Key vault summary: {summary['total_keys']} keys "
      f"(gemini={summary['by_provider'].get('gemini', {}).get('total', 0)}, "
      f"openrouter={summary['by_provider'].get('openrouter', {}).get('total', 0)})")
assert summary["total_keys"] >= 9, f"Expected >=9 keys, got {summary['total_keys']}"

# Test 4: Auto-switcher mode switching
from core.ai_switcher.auto_switcher import auto_switcher
assert auto_switcher.set_mode("speed") == "speed"
assert auto_switcher.set_mode("deep") == "deep"
assert auto_switcher.set_mode("balanced") == "balanced"
assert auto_switcher.set_mode("invalid") == "balanced"
eng = auto_switcher.get_current_active_engine()
assert "mode" in eng
print(f"[OK] Auto-switcher modes: {eng}")

# Test 5: Admin price validation (Pydantic)
from api.routes.admin_routes import UpdatePlanPriceRequest
try:
    UpdatePlanPriceRequest(base_price_toman=-1, base_price_usdt=0,
                           bot_addon_price_toman=0, bot_addon_price_usdt=0)
    raise SystemExit("[FAIL] Negative price should be rejected")
except Exception:
    pass
req = UpdatePlanPriceRequest(base_price_toman=100000, base_price_usdt=100,
                             bot_addon_price_toman=10000, bot_addon_price_usdt=10,
                             discount_label="20% off", is_popular=True, is_active=True)
assert req.base_price_toman == 100000
print("[OK] Admin price validation")

print("\n=== ALL LOCAL TESTS PASSED ===")