import os
import base64
import logging
import httpx
import importlib.util
from pathlib import Path
from typing import Dict, Any, Optional, List
try:
    from ..config import MYKET_API_BASE_URL, MYKET_PACKAGE_NAME, MYKET_API_KEY, MYKET_RSA_PUBLIC_KEY
except (ImportError, ValueError):
    # This directory name contains a hyphen, so the module is commonly loaded
    # as top-level ``tools``. Resolve its sibling config explicitly instead of
    # importing an unrelated ``config`` module from the application.
    _config_spec = importlib.util.spec_from_file_location(
        "ibo_myket_config", Path(__file__).resolve().parents[1] / "config.py"
    )
    if _config_spec is None or _config_spec.loader is None:
        raise ImportError("Unable to load Myket integration configuration")
    _config = importlib.util.module_from_spec(_config_spec)
    _config_spec.loader.exec_module(_config)
    MYKET_API_BASE_URL = _config.MYKET_API_BASE_URL
    MYKET_PACKAGE_NAME = _config.MYKET_PACKAGE_NAME
    MYKET_API_KEY = _config.MYKET_API_KEY
    MYKET_RSA_PUBLIC_KEY = _config.MYKET_RSA_PUBLIC_KEY

logger = logging.getLogger("MyketAPIClient")


class MyketAPIClient:
    """Official Myket Developer REST API client using X-Access-Token."""

    def __init__(self, api_key: Optional[str] = None, package_name: Optional[str] = None):
        self.api_key = (api_key or os.getenv("MYKET_API_KEY") or MYKET_API_KEY).strip()
        self.package_name = (package_name or os.getenv("MYKET_PACKAGE_NAME") or MYKET_PACKAGE_NAME).strip()
        self.base_url = MYKET_API_BASE_URL.rstrip("/")

    def _headers(self, custom_token: Optional[str] = None) -> Dict[str, str]:
        token = custom_token or self.api_key
        return {
            "X-Access-Token": token,
            "Content-Type": "application/json",
            "Accept": "application/json",
            "User-Agent": "IBO-TS-MyketMCP/1.0.0",
        }

    async def list_products(self, token: Optional[str] = None) -> Dict[str, Any]:
        """Fetch all in-app purchase products configured for the app on Myket."""
        url = f"{self.base_url}/partners/applications/{self.package_name}/products"
        async with httpx.AsyncClient(timeout=15.0) as client:
            try:
                resp = await client.get(url, headers=self._headers(token))
                return {
                    "status_code": resp.status_code,
                    "ok": resp.is_success,
                    "data": resp.json() if resp.is_success else resp.text,
                }
            except Exception as e:
                logger.error(f"Error fetching products from Myket: {e}")
                return {"status_code": 500, "ok": False, "error": str(e)}

    async def verify_purchase(
        self, sku: str, purchase_token: str, token: Optional[str] = None
    ) -> Dict[str, Any]:
        """Verify an in-app purchase token against Myket server."""
        url_partner = f"{self.base_url}/partners/applications/{self.package_name}/purchases/products/{sku}/tokens/{purchase_token}"
        url_legacy = f"{self.base_url}/applications/{self.package_name}/purchases/products/{sku}/tokens/{purchase_token}"

        async with httpx.AsyncClient(timeout=15.0) as client:
            try:
                resp = await client.get(url_partner, headers=self._headers(token))
                if resp.status_code == 200:
                    payload = resp.json()
                    # purchaseState 0 = purchased, 1 = canceled, 2 = refunded
                    return {
                        "status_code": 200,
                        "ok": True,
                        "valid": payload.get("purchaseState") == 0,
                        "payload": payload,
                    }

                # Fallback to legacy endpoint if partner route returns 404
                resp_legacy = await client.get(url_legacy, headers=self._headers(token))
                if resp_legacy.status_code == 200:
                    payload = resp_legacy.json()
                    return {
                        "status_code": 200,
                        "ok": True,
                        "valid": payload.get("purchaseState") == 0,
                        "payload": payload,
                    }

                return {
                    "status_code": resp.status_code,
                    "ok": False,
                    "valid": False,
                    "error": resp.text,
                }
            except Exception as e:
                logger.error(f"Error verifying purchase with Myket: {e}")
                return {"status_code": 500, "ok": False, "valid": False, "error": str(e)}

    async def consume_purchase(
        self, sku: str, purchase_token: str, token: Optional[str] = None
    ) -> Dict[str, Any]:
        """Consume a purchase token so subscription or consumable SKU can be bought again."""
        url = f"{self.base_url}/partners/applications/{self.package_name}/purchases/products/{sku}/tokens/{purchase_token}/consume"
        async with httpx.AsyncClient(timeout=15.0) as client:
            try:
                resp = await client.put(url, headers=self._headers(token))
                return {
                    "status_code": resp.status_code,
                    "ok": resp.status_code in (200, 204),
                    "data": resp.text,
                }
            except Exception as e:
                logger.error(f"Error consuming purchase with Myket: {e}")
                return {"status_code": 500, "ok": False, "error": str(e)}

    async def start_web_iap(
        self,
        sku: str,
        callback_url: str,
        developer_payload: str = "",
        token: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Start a direct purchase intent for Web / PWA clients."""
        url = f"{self.base_url}/partners/applications/{self.package_name}/purchases/iap/start"
        body = {
            "skuId": sku,
            "callbackUrl": callback_url,
            "developerPayload": developer_payload,
        }
        async with httpx.AsyncClient(timeout=15.0) as client:
            try:
                resp = await client.post(url, headers=self._headers(token), json=body)
                data = resp.json() if resp.is_success else {}
                redirect_url = data.get("redirectUrl") or data.get("paymentUrl") or data.get("url")
                return {
                    "status_code": resp.status_code,
                    "ok": resp.is_success,
                    "redirect_url": redirect_url,
                    "raw": data,
                }
            except Exception as e:
                logger.error(f"Error starting web IAP: {e}")
                return {"status_code": 500, "ok": False, "error": str(e)}

    def verify_rsa_signature(
        self, signed_data: str, signature_b64: str, public_key_b64: Optional[str] = None
    ) -> Dict[str, Any]:
        """Cryptographically verifies an In-App Purchase signature using Myket RSA Public Key (SHA1withRSA)."""
        pub_key = (public_key_b64 or MYKET_RSA_PUBLIC_KEY).strip()
        try:
            from cryptography.hazmat.primitives.serialization import load_der_public_key
            from cryptography.hazmat.primitives import hashes
            from cryptography.hazmat.primitives.asymmetric import padding

            der_bytes = base64.b64decode(pub_key)
            rsa_key = load_der_public_key(der_bytes)
            sig_bytes = base64.b64decode(signature_b64)

            rsa_key.verify(
                sig_bytes,
                signed_data.encode("utf-8"),
                padding.PKCS1v15(),
                hashes.SHA1()
            )
            return {"valid": True, "method": "SHA1withRSA", "message": "Cryptographic signature verified successfully."}
        except Exception as e:
            return {"valid": False, "method": "SHA1withRSA", "error": str(e)}

    async def list_release_bundles(
        self, status: Optional[str] = None, offset: int = 0, limit: int = 10, token: Optional[str] = None
    ) -> Dict[str, Any]:
        """Fetch release bundles for the app."""
        url = f"{self.base_url}/partners/applications/{self.package_name}/release-bundle"
        params = {"offset": offset, "limit": limit}
        if status:
            params["status"] = status
        async with httpx.AsyncClient(timeout=15.0) as client:
            try:
                resp = await client.get(url, headers=self._headers(token), params=params)
                return {
                    "status_code": resp.status_code,
                    "ok": resp.is_success,
                    "data": resp.json() if resp.is_success else resp.text,
                }
            except Exception as e:
                logger.error(f"Error querying release bundles: {e}")
                return {"status_code": 500, "ok": False, "error": str(e)}

    async def update_release_bundle(
        self,
        title: str,
        staged_rollout_percent: int = 100,
        translation_infos: Optional[List[Dict[str, str]]] = None,
        token: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Update metadata/descriptions for the active draft release bundle."""
        url = f"{self.base_url}/partners/applications/{self.package_name}/release-bundle"
        payload = {
            "title": title,
            "stagedRolloutPercent": staged_rollout_percent,
            "translationInfos": translation_infos or [],
        }
        async with httpx.AsyncClient(timeout=15.0) as client:
            try:
                resp = await client.put(url, headers=self._headers(token), json=payload)
                return {
                    "status_code": resp.status_code,
                    "ok": resp.is_success,
                    "data": resp.json() if resp.is_success else resp.text,
                }
            except Exception as e:
                logger.error(f"Error updating release bundle: {e}")
                return {"status_code": 500, "ok": False, "error": str(e)}

    async def commit_release_bundle(
        self, is_manual_publish: bool = False, token: Optional[str] = None
    ) -> Dict[str, Any]:
        """Commit the draft release bundle and submit it for Myket review."""
        url = f"{self.base_url}/partners/applications/{self.package_name}/release-bundle/commit"
        payload = {"isManualPublish": is_manual_publish}
        async with httpx.AsyncClient(timeout=20.0) as client:
            try:
                resp = await client.post(url, headers=self._headers(token), json=payload)
                return {
                    "status_code": resp.status_code,
                    "ok": resp.is_success,
                    "data": resp.json() if resp.is_success else resp.text,
                }
            except Exception as e:
                logger.error(f"Error committing release bundle: {e}")
                return {"status_code": 500, "ok": False, "error": str(e)}

    async def get_application_info(self, token: Optional[str] = None) -> Dict[str, Any]:
        """Retrieve application status, version codes, and release state from Myket."""
        url = f"{self.base_url}/partners/applications/{self.package_name}"
        async with httpx.AsyncClient(timeout=15.0) as client:
            try:
                resp = await client.get(url, headers=self._headers(token))
                return {
                    "status_code": resp.status_code,
                    "ok": resp.is_success,
                    "data": resp.json() if resp.is_success else resp.text,
                }
            except Exception as e:
                logger.error(f"Error querying app info: {e}")
                return {"status_code": 500, "ok": False, "error": str(e)}
