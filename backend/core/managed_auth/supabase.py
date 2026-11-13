"""Supabase JWT verification kept isolated from business authorization.

The verifier validates issuer/audience/expiry and returns only a normalized
external identity. Subscription, admin, vault and trading permissions remain
owned by IBO-TS and must resolve through the internal user table.
"""
from __future__ import annotations

import base64
import json
import os
import time
from dataclasses import dataclass
from typing import Any, Dict, Optional

import httpx
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import ec, padding, rsa


def _b64(value: str) -> bytes:
    return base64.urlsafe_b64decode(value + "=" * (-len(value) % 4))


@dataclass(frozen=True)
class SupabaseIdentity:
    issuer: str
    subject: str
    email: Optional[str]
    email_verified: bool
    role: str
    claims: Dict[str, Any]


class SupabaseVerifier:
    def __init__(self, project_url: Optional[str] = None, audience: str = "authenticated"):
        self.project_url = (project_url or os.getenv("SUPABASE_PROJECT_URL", "")).rstrip("/")
        self.issuer = f"{self.project_url}/auth/v1" if self.project_url else ""
        self.audience = audience
        self._jwks: Dict[str, Any] = {}

    @property
    def jwks_url(self) -> str:
        return f"{self.issuer}/.well-known/jwks.json"

    def _load_jwks(self) -> Dict[str, Any]:
        if self._jwks:
            return self._jwks
        response = httpx.get(self.jwks_url, timeout=10.0)
        response.raise_for_status()
        self._jwks = response.json()
        return self._jwks

    def verify(self, token: str) -> SupabaseIdentity:
        if not token or token.count(".") != 2:
            raise ValueError("Invalid Supabase JWT format")
        encoded_header, encoded_payload, encoded_signature = token.split(".")
        header = json.loads(_b64(encoded_header))
        payload = json.loads(_b64(encoded_payload))
        algorithm = header.get("alg")
        if algorithm not in {"RS256", "ES256"}:
            raise ValueError("Unsupported Supabase JWT algorithm")
        key = next((k for k in self._load_jwks().get("keys", []) if k.get("kid") == header.get("kid")), None)
        if not key:
            raise ValueError("Supabase JWT signing key not found")
        signing_input = f"{encoded_header}.{encoded_payload}".encode()
        if algorithm == "RS256" and key.get("kty") == "RSA":
            public_key = rsa.RSAPublicNumbers(int.from_bytes(_b64(key["e"]), "big"), int.from_bytes(_b64(key["n"]), "big")).public_key()
            public_key.verify(_b64(encoded_signature), signing_input, padding.PKCS1v15(), hashes.SHA256())
        elif algorithm == "ES256" and key.get("kty") == "EC" and key.get("crv") == "P-256":
            public_key = ec.EllipticCurvePublicNumbers(
                int.from_bytes(_b64(key["x"]), "big"), int.from_bytes(_b64(key["y"]), "big"), ec.SECP256R1()
            ).public_key()
            raw_signature = _b64(encoded_signature)
            if len(raw_signature) != 64:
                raise ValueError("Invalid ES256 signature")
            from cryptography.hazmat.primitives.asymmetric.utils import encode_dss_signature
            public_key.verify(encode_dss_signature(int.from_bytes(raw_signature[:32], "big"), int.from_bytes(raw_signature[32:], "big")), signing_input, ec.ECDSA(hashes.SHA256()))
        else:
            raise ValueError("Supabase JWT key type does not match algorithm")
        now = int(time.time())
        if self.issuer and payload.get("iss") != self.issuer:
            raise ValueError("Invalid Supabase JWT issuer")
        if payload.get("aud") != self.audience or int(payload.get("exp", 0)) <= now:
            raise ValueError("Invalid or expired Supabase JWT")
        subject = str(payload.get("sub", "")).strip()
        if not subject:
            raise ValueError("Supabase JWT subject is missing")
        return SupabaseIdentity(self.issuer, subject, payload.get("email"), bool(payload.get("email_confirmed_at")), str(payload.get("role", "authenticated")), payload)
