import logging
logger = logging.getLogger(__name__)
"""High-Level Service for Multi-Tenant User Management and Encrypted Credential Vault."""

import json
import datetime
from typing import List, Optional, Dict, Any
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update, delete

from core.vault.models import User, UserExchangeCredential, VaultAuditLog
from core.vault.crypto import encrypt_secret, decrypt_secret, mask_secret
from core.models import ExchangeCredentials
from core.exceptions import ExchangeError, AuthenticationError
from exchanges.registry import create_exchange_instance, get_exchange_class


class VaultService:
    """Enterprise credential storage and user management service."""

    @staticmethod
    async def get_or_create_user(
        session: AsyncSession,
        user_id: str,
        email: str,
        auth_provider: str = "email_manual",
        full_name: Optional[str] = None
    ) -> User:
        """Finds or creates a user account partitioned by auth provider (Email / Google SSO / One-Click)."""
        stmt = select(User).where(User.id == user_id)
        result = await session.execute(stmt)
        user = result.scalars().first()

        if not user:
            user = User(
                id=user_id,
                email=email.lower().strip(),
                auth_provider=auth_provider,
                full_name=full_name,
                is_active=True
            )
            session.add(user)
            await session.commit()
            await session.refresh(user)
        else:
            # Update metadata if needed
            if full_name and user.full_name != full_name:
                user.full_name = full_name
            if auth_provider and user.auth_provider != auth_provider:
                user.auth_provider = auth_provider
            await session.commit()

        return user

    @staticmethod
    async def save_or_replace_credential(
        session: AsyncSession,
        user_id: str,
        exchange_id: str,
        api_key: str,
        secret_key: str,
        passphrase: Optional[str] = None,
        label: str = "Primary",
        testnet: bool = False,
        additional_headers: Optional[Dict[str, str]] = None
    ) -> Dict[str, Any]:
        """Saves or replaces encrypted exchange credentials for a specific user."""
        exchange_key = exchange_id.lower().strip()
        # Verify that exchange is valid
        get_exchange_class(exchange_key)

        # Ensure user exists — do NOT create placeholder accounts (security risk)
        stmt_u = select(User).where(User.id == user_id)
        res_u = await session.execute(stmt_u)
        user = res_u.scalars().first()
        if not user:
            raise ValueError(f"User {user_id} not found. Create account first.")

        # Check existing credential
        stmt = select(UserExchangeCredential).where(
            UserExchangeCredential.user_id == user_id,
            UserExchangeCredential.exchange_id == exchange_key,
            UserExchangeCredential.label == label
        )
        result = await session.execute(stmt)
        cred = result.scalars().first()

        enc_key = encrypt_secret(api_key)
        enc_secret = encrypt_secret(secret_key)
        enc_pass = encrypt_secret(passphrase) if passphrase else None
        headers_json = json.dumps(additional_headers) if additional_headers else None

        action = "UPDATE" if cred else "CREATE"

        if cred:
            cred.encrypted_api_key = enc_key
            cred.encrypted_secret_key = enc_secret
            cred.encrypted_passphrase = enc_pass
            cred.additional_headers_json = headers_json
            cred.testnet = testnet
            cred.is_active = True
            cred.updated_at = datetime.datetime.now(datetime.timezone.utc)
        else:
            cred = UserExchangeCredential(
                user_id=user_id,
                exchange_id=exchange_key,
                encrypted_api_key=enc_key,
                encrypted_secret_key=enc_secret,
                encrypted_passphrase=enc_pass,
                additional_headers_json=headers_json,
                label=label,
                testnet=testnet,
                is_active=True
            )
            session.add(cred)

        # Audit log
        audit = VaultAuditLog(
            user_id=user_id,
            exchange_id=exchange_key,
            action=action,
            details=f"Credential for {exchange_key} ({label}) {action.lower()}d."
        )
        session.add(audit)

        await session.commit()
        await session.refresh(cred)

        return {
            "id": cred.id,
            "user_id": cred.user_id,
            "exchange_id": cred.exchange_id,
            "label": cred.label,
            "api_key_masked": mask_secret(api_key),
            "testnet": cred.testnet,
            "is_active": cred.is_active,
            "updated_at": cred.updated_at.isoformat()
        }

    @staticmethod
    async def get_decrypted_credentials(
        session: AsyncSession,
        user_id: str,
        exchange_id: str,
        label: str = "Primary"
    ) -> ExchangeCredentials:
        """Retrieves and decrypts user credentials for order execution."""
        exchange_key = exchange_id.lower().strip()
        stmt = select(UserExchangeCredential).where(
            UserExchangeCredential.user_id == user_id,
            UserExchangeCredential.exchange_id == exchange_key,
            UserExchangeCredential.label == label,
            UserExchangeCredential.is_active == True
        )
        result = await session.execute(stmt)
        cred = result.scalars().first()

        if not cred:
            raise AuthenticationError(
                f"No active credentials found in vault for user '{user_id}' on exchange '{exchange_id}' ({label}).",
                exchange=exchange_id
            )

        api_key = decrypt_secret(cred.encrypted_api_key)
        secret_key = decrypt_secret(cred.encrypted_secret_key)
        passphrase = decrypt_secret(cred.encrypted_passphrase) if cred.encrypted_passphrase else None
        headers = json.loads(cred.additional_headers_json) if cred.additional_headers_json else {}

        return ExchangeCredentials(
            api_key=api_key,
            secret_key=secret_key,
            passphrase=passphrase,
            testnet=bool(cred.testnet),
            additional_headers=headers
        )

    @staticmethod
    async def list_user_credentials(
        session: AsyncSession,
        user_id: str
    ) -> List[Dict[str, Any]]:
        """Lists all credentials configured for a user with masked secrets."""
        stmt = select(UserExchangeCredential).where(UserExchangeCredential.user_id == user_id)
        result = await session.execute(stmt)
        creds = result.scalars().all()

        output = []
        for c in creds:
            try:
                raw_key = decrypt_secret(c.encrypted_api_key)
                masked_key = mask_secret(raw_key)
            except Exception as exc:
                logger.debug("suppressed exception in service.py: %s", exc)
                masked_key = "***"

            output.append({
                "id": c.id,
                "user_id": c.user_id,
                "exchange_id": c.exchange_id,
                "label": c.label,
                "api_key_masked": masked_key,
                "has_passphrase": bool(c.encrypted_passphrase),
                "testnet": c.testnet,
                "is_active": c.is_active,
                "last_verified_at": c.last_verified_at.isoformat() if c.last_verified_at else None,
                "created_at": c.created_at.isoformat(),
                "updated_at": c.updated_at.isoformat()
            })
        return output

    @staticmethod
    async def delete_credential(
        session: AsyncSession,
        user_id: str,
        exchange_id: str,
        label: str = "Primary"
    ) -> bool:
        """Permanently deletes user credentials for a specific exchange."""
        exchange_key = exchange_id.lower().strip()
        stmt = delete(UserExchangeCredential).where(
            UserExchangeCredential.user_id == user_id,
            UserExchangeCredential.exchange_id == exchange_key,
            UserExchangeCredential.label == label
        )
        res = await session.execute(stmt)
        
        audit = VaultAuditLog(
            user_id=user_id,
            exchange_id=exchange_key,
            action="DELETE",
            details=f"Credential for {exchange_key} ({label}) deleted."
        )
        session.add(audit)
        await session.commit()
        return res.rowcount > 0

    @staticmethod
    async def test_and_verify_credential(
        session: AsyncSession,
        user_id: str,
        exchange_id: str,
        label: str = "Primary"
    ) -> Dict[str, Any]:
        """Tests live connectivity with the exchange using stored encrypted credentials."""
        creds = await VaultService.get_decrypted_credentials(session, user_id, exchange_id, label)
        ex = create_exchange_instance(exchange_id, credentials=creds)

        async with ex:
            balances = await ex.fetch_balance()
            
            # Update last verified timestamp
            stmt = update(UserExchangeCredential).where(
                UserExchangeCredential.user_id == user_id,
                UserExchangeCredential.exchange_id == exchange_id.lower().strip(),
                UserExchangeCredential.label == label
            ).values(last_verified_at=datetime.datetime.now(datetime.timezone.utc))
            await session.execute(stmt)
            await session.commit()

            return {
                "status": "connected",
                "exchange": exchange_id,
                "user_id": user_id,
                "verified": True,
                "balances_count": len(balances.balances),
                "sample_assets": [b.asset for b in balances.balances[:5]]
            }
