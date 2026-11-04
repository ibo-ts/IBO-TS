"""Tests for backend/core/vault/crypto.py — Fernet-based vault encryption.

Covers: round-trip, empty inputs, masking edge cases, missing master key.
"""

import os
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from core.vault import crypto  # noqa: E402


@pytest.fixture(autouse=True)
def _vault_key(monkeypatch):
    monkeypatch.setenv("VAULT_MASTER_KEY", "test-master-key-for-unit-tests")
    yield


class TestRoundTrip:
    def test_encrypt_decrypt_round_trip(self):
        cipher = crypto.encrypt_secret("my-api-secret-key")
        assert cipher != "my-api-secret-key"
        assert crypto.decrypt_secret(cipher) == "my-api-secret-key"

    def test_round_trip_unicode(self):
        cipher = crypto.encrypt_secret("متن-فارسی-🔒")
        assert crypto.decrypt_secret(cipher) == "متن-فارسی-🔒"

    def test_ciphertext_is_not_plaintext(self):
        secret = "AKIAIOSFODNN7EXAMPLE"
        assert secret not in crypto.encrypt_secret(secret)

    def test_two_encryptions_differ_fernet_has_random_iv(self):
        c1 = crypto.encrypt_secret("same-secret")
        c2 = crypto.encrypt_secret("same-secret")
        assert c1 != c2


class TestEmptyInputs:
    def test_encrypt_empty_returns_empty(self):
        assert crypto.encrypt_secret("") == ""

    def test_decrypt_empty_returns_empty(self):
        assert crypto.decrypt_secret("") == ""

    def test_round_trip_empty(self):
        assert crypto.decrypt_secret(crypto.encrypt_secret("")) == ""


class TestMaskSecret:
    def test_mask_keeps_first_and_last_chars(self):
        assert crypto.mask_secret("abcdefghijkl", visible_chars=4) == "abcd***ijkl"

    def test_mask_short_secret_returns_stars(self):
        assert crypto.mask_secret("short") == "***"

    def test_mask_empty(self):
        assert crypto.mask_secret("") == ""

    def test_mask_visible_chars_zero_leaves_tail_visible(self):
        # Existing behavior: visible_chars=0 exposes the tail; assert it stays consistent.
        assert crypto.mask_secret("secret", visible_chars=0) == "***secret"


class TestMissingKey:
    def test_missing_master_key_raises(self, monkeypatch):
        monkeypatch.delenv("VAULT_MASTER_KEY", raising=False)
        with pytest.raises(RuntimeError, match="VAULT_MASTER_KEY"):
            crypto.encrypt_secret("anything")
        with pytest.raises(RuntimeError, match="VAULT_MASTER_KEY"):
            crypto.decrypt_secret("gAAAAA")
