import os, sys
from dotenv import load_dotenv

# Load backend/.env
env_path = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'backend', '.env'))
load_dotenv(env_path)

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'backend')))

import asyncio
from datetime import datetime, timezone, timedelta
from sqlalchemy import select
from core.vault.database import async_session, init_db
from core.vault.models import User, Subscription, UserTradingSettings
from core.auth_utils import hash_password, verify_password

async def main():
    await init_db()
    email = "alikhani091666@gmail.com"
    raw_password = "Ali0916/"
    
    async with async_session() as session:
        # Check if user exists
        stmt = select(User).where(User.email == email)
        res = await session.execute(stmt)
        user = res.scalar_one_or_none()
        
        pw_hash = hash_password(raw_password)
        now = datetime.now(timezone.utc)
        expires = now + timedelta(days=90)
        
        if not user:
            print("Creating new user...")
            user = User(
                id=f"usr_{int(now.timestamp())}",
                email=email,
                auth_provider="email_manual",
                full_name="Ali Khani",
                password_hash=pw_hash,
                role="user",
                is_verified=True,
                is_active=True
            )
            session.add(user)
            await session.flush()
        else:
            print(f"User already exists (id={user.id}). Updating password and status...")
            user.password_hash = pw_hash
            user.is_verified = True
            user.is_active = True
            user.failed_login_attempts = 0
            user.locked_until = None
        
        # Verify password matches
        assert verify_password(user.password_hash, raw_password)
        
        # Add 3-month subscription with bot addon
        sub = Subscription(
            user_id=user.id,
            plan_code="3m",
            plan_title="اشتراک ۳ ماهه ویژه با ربات تریدر هوشمند",
            has_bot_addon=True,
            price_usdt="119.0",
            price_toman=0,
            payment_method="admin_activation",
            tx_hash="MANUAL_ACTIVATION_ADMIN_VIP",
            payment_status="active",
            starts_at=now,
            expires_at=expires
        )
        session.add(sub)
        
        # Enable trading settings / bot for this user
        stmt_ts = select(UserTradingSettings).where(UserTradingSettings.user_id == user.id)
        res_ts = await session.execute(stmt_ts)
        ts = res_ts.scalar_one_or_none()
        if not ts:
            ts = UserTradingSettings(
                user_id=user.id,
                exchange_id="binance",
                bot_enabled=True,
                capital_allocation_pct=2,
                market_type="futures",
                auto_convert_to_usdt=True
            )
            session.add(ts)
        else:
            ts.bot_enabled = True
        
        await session.commit()
        print(f"SUCCESS: User {email} is active.")
        print(f"Subscription active until: {expires.strftime('%Y-%m-%d %H:%M:%S UTC')} with bot_addon=True.")

if __name__ == "__main__":
    asyncio.run(main())