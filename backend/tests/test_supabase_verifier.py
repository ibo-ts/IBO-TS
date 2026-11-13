import base64
import json
import time

import pytest

from core.managed_auth.supabase import SupabaseVerifier


def test_rejects_malformed_and_wrong_algorithm_tokens():
    verifier = SupabaseVerifier("https://example.supabase.co")
    with pytest.raises(ValueError):
        verifier.verify("not-a-jwt")
    header = base64.urlsafe_b64encode(json.dumps({"alg": "HS256"}).encode()).decode().rstrip("=")
    payload = base64.urlsafe_b64encode(json.dumps({"aud": "authenticated", "exp": int(time.time()) + 60}).encode()).decode().rstrip("=")
    with pytest.raises(ValueError, match="algorithm"):
        verifier.verify(f"{header}.{payload}.x")
