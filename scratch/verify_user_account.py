import os, sys
from dotenv import load_dotenv

env_path = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'backend', '.env'))
load_dotenv(env_path)
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'backend')))

import asyncio
from sqlalchemy import select
from core.vault.database import async_session
from core.vault.models import User, Subscription, UserTradingSettings
from core.auth_utils import verify_password

async def test_auth():
    email = "alikhani091666@gmail.com"
    pwd = "Ali0916/"
    async with async_session() as s:
        res = await s.execute(select(User).where(User.email == email))
        user = res.scalar_one_or_none()
        assert user is not None
        assert verify_password(user.password_hash, pwd) is True
        
        # Check sub
        sub_res = await s.execute(select(Subscription).where(Subscription.user_id == user.id))
        subs = sub_res.scalars().all()
        assert len(subs) > 0
        latest_sub = subs[-1]
        print(f"User ID: {user.id}")
        print(f"Email: {user.email}")
        print(f"Verified: {user.is_verified}")
        print(f"Active: {user.is_active}")
        print(f"Plan Code: {latest_sub.plan_code}")
        print(f"Plan Title: {latest_sub.plan_title}")
        print(f"Bot Addon: {latest_sub.has_bot_addon}")
        print(f"Status: {latest_sub.payment_status}")
        print(f"Expires: {latest_sub.expires_at}")

        # Check trading settings
        ts_res = await s.execute(select(UserTradingSettings).where(UserTradingSettings.user_id == user.id))
        ts = ts_res.scalar_one_or_none()
        print(f"Bot Enabled in Settings: {ts.bot_enabled if ts else None}")

if __name__ == "__main__":
    asyncio.run(test_auth())

