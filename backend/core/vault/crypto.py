"""Cryptographic encryption and decryption for User API Keys and Secret Keys (AES-256-GCM).

Replaces the legacy Fernet construction with an authenticated AES-256-GCM
envelope: a random 96-bit nonce + ciphertext + 16-byte GCM tag, all base64url
encoded into a single compact string.  GCM provides both confidentiality and
integrity verification, and unlike Fernet it does not leak a timestamp in the
ciphertext header, so re-encrypted values are not trivially distinguishable.

Wire format (base64url of concatenation):
    nonce (12 bytes) || ciphertext (N bytes) || tag (16 bytes)
"""

import os
import base64
import hashlib
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from cryptography.hazmat.primitives import hashes
from core.config import settings

# Salt is derived from VAULT_MASTER_KEY so a single secret change invalidates
# every previously encrypted value in one shot.  PBKDF2 stretches the master
# key into a 32-byte AES-256 key with a fixed iteration count.
_KDF_SALT = b"ibo-ts-vault-aes256gcm-v1"
_KDF_ITERATIONS = 200_000
_AES_KEY_LEN = 32
_NONCE_LEN = 12
_TAG_LEN = 16


def _derive_aes_key() -> bytes:
    secret = os.getenv("VAULT_MASTER_KEY", "")
    if not secret:
        raise RuntimeError(
            "VAULT_MASTER_KEY is not set in environment! "
            "Set VAULT_MASTER_KEY in backend/.env before starting the backend."
        )
    kdf = PBKDF2HMAC(
        algorithm=hashes.SHA256(),
        length=_AES_KEY_LEN,
        salt=_KDF_SALT,
        iterations=_KDF_ITERATIONS,
    )
    return kdf.derive(secret.encode("utf-8"))


def _get_aesgcm() -> AESGCM:
    return AESGCM(_derive_aes_key())


def encrypt_secret(plain_text: str) -> str:
    """Encrypts plaintext secret (API Key, Secret Key, Passphrase) into an
    authenticated AES-256-GCM ciphertext envelope."""
    if not plain_text:
        return ""
    aesgcm = _get_aesgcm()
    nonce = os.urandom(_NONCE_LEN)
    ciphertext = aesgcm.encrypt(nonce, plain_text.encode("utf-8"), None)
    # ciphertext layout: nonce || ct||tag (AESGCM appends the tag automatically)
    envelope = nonce + ciphertext
    return base64.urlsafe_b64encode(envelope).decode("utf-8")


def decrypt_secret(cipher_text: str) -> str:
    """Decrypts an AES-256-GCM envelope back into plaintext secret."""
    if not cipher_text:
        return ""
    aesgcm = _get_aesgcm()
    try:
        raw = base64.urlsafe_b64decode(cipher_text.encode("utf-8"))
    except Exception as exc:
        raise ValueError("Invalid base64 ciphertext") from exc
    if len(raw) < _NONCE_LEN + _TAG_LEN:
        raise ValueError("Ciphertext too short for AES-256-GCM envelope")
    nonce = raw[:_NONCE_LEN]
    payload = raw[_NONCE_LEN:]
    decrypted = aesgcm.decrypt(nonce, payload, None)
    return decrypted.decode("utf-8")


def mask_secret(secret: str, visible_chars: int = 4) -> str:
    """Masks secret for secure display in API responses (e.g. 'ak_***4a2b')."""
    if not secret:
        return ""
    if len(secret) <= visible_chars * 2:
        return "***"
    return f"{secret[:visible_chars]}***{secret[-visible_chars:]}"


# Backwards-compatible shim: some callers historically imported Fernet helpers.
def _get_master_fernet():
    """Deprecated shim kept for import compatibility — prefer _get_aesgcm()."""
    return _get_aesgcm()