from __future__ import annotations
"""Safe mapping from a verified Supabase identity to an IBO-TS user.

Provider claims never grant subscriptions, admin, vault, or trading access.
Email matching is deliberately not an automatic account merge; an existing
account must first link the external identity through an authenticated flow.
"""

from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from core.vault.models import ExternalIdentity, User
from .supabase import SupabaseIdentity


class ExternalIdentityError(ValueError):
    """Raised when an external identity cannot be mapped safely."""


async def resolve_external_user(
    db: AsyncSession,
    identity: SupabaseIdentity,
    *,
    allow_provision: bool = False,
) -> Optional[User]:
    """Return the linked user, optionally provision a new verified user.

    Existing users are only resolved by the immutable issuer+subject pair.
    ``allow_provision`` is opt-in and still refuses an email collision, so a
    social login can never silently take over a pre-existing local account.
    """
    result = await db.execute(
        select(ExternalIdentity).where(
            ExternalIdentity.issuer == identity.issuer,
            ExternalIdentity.subject == identity.subject,
        )
    )
    link = result.scalar_one_or_none()
    if link:
        user = await db.get(User, link.user_id)
        if user is None or not user.is_active:
            raise ExternalIdentityError("Linked IBO-TS user is unavailable")
        link.last_seen_at = datetime.now(timezone.utc)
        await db.flush()
        return user

    if not allow_provision:
        return None
    email = (identity.email or "").strip().lower()
    if not email or not identity.email_verified:
        raise ExternalIdentityError("Verified email is required for first-time provisioning")
    existing = (await db.execute(select(User).where(User.email == email))).scalar_one_or_none()
    if existing is not None:
        raise ExternalIdentityError("Email already belongs to an IBO-TS account; explicit linking is required")

    user = User(
        id=f"supabase_{identity.subject}",
        email=email,
        auth_provider="supabase_google",
        full_name=email,
        is_verified=True,
        is_active=True,
    )
    db.add(user)
    db.add(ExternalIdentity(
        user_id=user.id,
        issuer=identity.issuer,
        subject=identity.subject,
        provider="supabase",
        email_at_link=email,
    ))
    await db.flush()
    return user
