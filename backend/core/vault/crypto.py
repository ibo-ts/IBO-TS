"""Cryptographic encryption and decryption for User API Keys and Secret Keys (AES-256 / Fernet)."""

import os
import base64
import hashlib
from cryptography.fernet import Fernet
from core.config import settings

# Master vault encryption key derivation
_FALLBACK_WARNED = False

def _get_master_fernet() -> Fernet:
    global _FALLBACK_WARNED
    secret = os.getenv("VAULT_MASTER_KEY", "")
    if not secret:
        # Dev-only concession: derive from AUTH_SECRET_KEY so local runs work.
        # Never use a hardcoded constant — that would make every deployment's
        # "encrypted" vault readable by anyone with the source code.
        secret = os.getenv("AUTH_SECRET_KEY", "")
        if not secret:
            raise RuntimeError(
                "VAULT_MASTER_KEY is not set — refusing to encrypt/decrypt the vault "
                "with a public fallback key. Set VAULT_MASTER_KEY in the environment."
            )
        if not _FALLBACK_WARNED:
            print("[VAULT WARNING] VAULT_MASTER_KEY not set — falling back to AUTH_SECRET_KEY. "
                  "Set a dedicated VAULT_MASTER_KEY before production.")
            _FALLBACK_WARNED = True
    # Derive deterministic 32-byte url-safe base64 key using SHA-256
    derived = hashlib.sha256(secret.encode("utf-8")).digest()
    fernet_key = base64.urlsafe_b64encode(derived)
    return Fernet(fernet_key)


def encrypt_secret(plain_text: str) -> str:
    """Encrypts plaintext secret (API Key, Secret Key, Passphrase) into cipher string."""
    if not plain_text:
        return ""
    fernet = _get_master_fernet()
    encrypted_bytes = fernet.encrypt(plain_text.encode("utf-8"))
    return encrypted_bytes.decode("utf-8")


def decrypt_secret(cipher_text: str) -> str:
    """Decrypts ciphertext string back into plaintext secret."""
    if not cipher_text:
        return ""
    fernet = _get_master_fernet()
    decrypted_bytes = fernet.decrypt(cipher_text.encode("utf-8"))
    return decrypted_bytes.decode("utf-8")


def mask_secret(secret: str, visible_chars: int = 4) -> str:
    """Masks secret for secure display in API responses (e.g. 'ak_***4a2b')."""
    if not secret:
        return ""
    if len(secret) <= visible_chars * 2:
        return "***"
    return f"{secret[:visible_chars]}***{secret[-visible_chars:]}"
