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
