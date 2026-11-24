"""Regression coverage for immutable Google-to-local account mapping."""
import asyncio
from uuid import uuid4

import pytest
from sqlalchemy import select

from api.routes.auth_google import GOOGLE_IDENTITY_ISSUER, _upsert_google_user
from core.vault.database import async_session
from core.vault.models import ExternalIdentity, User


def test_google_subject_is_persisted_and_email_collision_is_rejected():
    async def scenario():
        suffix = uuid4().hex
        subject = f"google-subject-{suffix}"
        email = f"google-{suffix}@ibo-ts.test"
        async with async_session() as session:
            created = await _upsert_google_user(session, subject, email, "Google Test")
            link = (await session.execute(select(ExternalIdentity).where(
                ExternalIdentity.issuer == GOOGLE_IDENTITY_ISSUER,
                ExternalIdentity.subject == subject,
            ))).scalar_one()
            assert link.user_id == created.id

            same_user = await _upsert_google_user(session, subject, email, "Changed Name")
            assert same_user.id == created.id

            with pytest.raises(Exception) as exc_info:
                await _upsert_google_user(session, f"other-{subject}", email, "Impostor")
            assert getattr(exc_info.value, "status_code", None) == 409

    asyncio.run(scenario())


def test_existing_email_user_can_login_and_auto_links_google_identity():
    """Verify that a user who registered via email/OTP can subsequently log in with Google without getting a 409 error."""
    async def scenario():
        suffix = uuid4().hex
        email = f"legacy-{suffix}@ibo-ts.test"
        google_subject = f"google-sub-{suffix}"

        async with async_session() as session:
            # 1. Existing user registered via email
            legacy_user = User(
                id=f"usr_legacy_{suffix}",
                email=email,
                auth_provider="email_manual",
                full_name="Legacy Email User",
                is_verified=True,
                is_active=True,
            )
            session.add(legacy_user)
            await session.commit()

            # 2. User logs in with Google using that verified email
            resolved_user = await _upsert_google_user(session, google_subject, email, "Legacy User Google")
            assert resolved_user.id == legacy_user.id

            # 3. Check that ExternalIdentity was automatically created
            link = (await session.execute(select(ExternalIdentity).where(
                ExternalIdentity.issuer == GOOGLE_IDENTITY_ISSUER,
                ExternalIdentity.subject == google_subject,
            ))).scalar_one_or_none()
            assert link is not None
            assert link.user_id == legacy_user.id
            assert link.email_at_link == email

            # 4. Subsequent Google logins resolve immediately via the link
            second_login = await _upsert_google_user(session, google_subject, email, "Legacy User Google")
            assert second_login.id == legacy_user.id

    asyncio.run(scenario())
