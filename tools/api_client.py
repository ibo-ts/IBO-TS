"""Myket Developer API client (server-side).

Only the pieces required for secure purchase verification live here.  The
public key used to verify Myket purchase signatures is read from
``MYKET_PUBLIC_KEY`` (PEM text, a path to a PEM file, or the bare base64 body)
and verification fails closed when it is absent.

Note: a signature-verification public key is *not* an API credential.  Portal
access uses ``MYKET_API_KEY`` and is only sent in the ``X-Access-Token`` header.
"""

from __future__ import annotations

import base64
import os
from pathlib import Path
from typing import Any, Dict, Optional

BASE_URL = "https://developer.myket.ir/api"


class MyketAPIClient:
    """Minimal Myket billing client with strict signature verification."""

    def __init__(
        self,
        package_name: str = "com.ibots.trading",
        access_token: Optional[str] = None,
        public_key: Optional[str] = None,
        base_url: str = BASE_URL,
    ) -> None:
        self.package_name = package_name
        self.base_url = base_url.rstrip("/")
        self.access_token = access_token or os.getenv("MYKET_API_KEY", "")
        self._public_key = public_key if public_key is not None else os.getenv("MYKET_PUBLIC_KEY", "")

    def _load_public_key(self):
        raw = (self._public_key or "").strip()
        if not raw:
            return None

        if "BEGIN PUBLIC KEY" in raw:
            pem = raw
        else:
            candidate = Path(raw)
            if candidate.is_file():
                pem = candidate.read_text(encoding="utf-8")
            else:
                # Bare base64 body copied from the developer portal.
                body = "".join(raw.split())
                pem = (
                    "-----BEGIN PUBLIC KEY-----\n"
                    + "\n".join(body[i:i + 64] for i in range(0, len(body), 64))
                    + "\n-----END PUBLIC KEY-----\n"
                )

        try:
            from cryptography.hazmat.primitives.serialization import load_pem_public_key

            return load_pem_public_key(pem.encode("utf-8"))
        except Exception:
            return None

    def verify_rsa_signature(self, payload: str, signature_b64: str) -> Dict[str, Any]:
        """Verifies a Myket purchase signature (RSA PKCS#1 v1.5 / SHA-256).

        Returns ``{"valid": True}`` only for a cryptographically valid
        signature.  Every other outcome returns ``valid=False`` plus an
        ``error`` description (fail closed).
        """
        key = self._load_public_key()
        if key is None:
            return {"valid": False, "error": "Myket public key is not configured"}

        try:
            signature = base64.b64decode(signature_b64, validate=True)
        except Exception:
            return {"valid": False, "error": "Malformed base64 signature"}

        try:
            from cryptography.hazmat.primitives import hashes
            from cryptography.hazmat.primitives.asymmetric import padding

            key.verify(signature, payload.encode("utf-8"), padding.PKCS1v15(), hashes.SHA256())
            return {"valid": True}
        except Exception as exc:  # InvalidSignature and any key/format error
            return {"valid": False, "error": f"Signature verification failed: {type(exc).__name__}"}
