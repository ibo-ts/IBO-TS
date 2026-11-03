"""Web Push notification delivery service for IBO-TS PWA & Web users.

Dispatches RFC 8291 / 8292 standard WebPush notifications with VAPID
to browsers (Chrome, Firefox, Edge, Safari, Android WebView PWA).
"""

import json
import logging
import os
from typing import Any, Dict, List, Optional
from pywebpush import webpush, WebPushException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from core.vault.database import async_session
from core.vault.models import PushSubscription, UserNotificationSettings, Subscription, get_utc_now

logger = logging.getLogger("core.push_service")


def get_vapid_claims() -> Dict[str, str]:
    email = os.getenv("VAPID_CLAIM_EMAIL", "mailto:support@ibo-ts.com")
    return {"sub": email}


async def broadcast_signal_push(signal_data: Dict[str, Any]) -> Dict[str, int]:
    """Broadcasts a high-priority trading signal push notification to all active subscribers.

    Filters subscribers who have enabled push notifications and have an active subscription.
    """
    vapid_private_key = os.getenv("VAPID_PRIVATE_KEY", "")
    if not vapid_private_key:
        logger.warning("Push broadcast skipped: VAPID_PRIVATE_KEY not configured.")
        return {"total": 0, "sent": 0, "failed": 0}

    symbol = signal_data.get("symbol", "CRYPTO")
    side = signal_data.get("side", signal_data.get("action", "BUY")).upper()
    side_fa = "خرید (LONG)" if side in ("BUY", "LONG") else "فروش (SHORT)"
    entry_price = signal_data.get("entry_price", signal_data.get("price", "—"))
    sl = signal_data.get("stop_loss", "—")
    tp1 = signal_data.get("take_profit_1", signal_data.get("tp1", "—"))

    payload = {
        "title": f"🔔 سیگنال جدید {symbol} — {side_fa}",
        "body": f"ورود: {entry_price} | حد ضرر: {sl} | تارگت: {tp1}",
        "icon": "/static/assets/icons/icon-192.png",
        "badge": "/static/assets/icons/favicon.png",
        "url": "/signals",
        "symbol": symbol,
        "data": {
            "symbol": symbol,
            "side": side,
            "url": "/signals"
        }
    }
    payload_json = json.dumps(payload, ensure_ascii=False)

    sent_count = 0
    failed_count = 0
    stale_ids = []

    async with async_session() as db:
        # Fetch all push subscriptions
        stmt = select(PushSubscription)
        result = await db.execute(stmt)
        subs = result.scalars().all()

        for s in subs:
            # Check user subscription status if user_id is linked
            if s.user_id:
                # Check user settings
                st_stmt = select(UserNotificationSettings).where(UserNotificationSettings.user_id == s.user_id)
                st_res = await db.execute(st_stmt)
                settings = st_res.scalar_one_or_none()
                if settings and not settings.push_enabled:
                    continue

                # Check active subscription
                sub_stmt = select(Subscription).where(Subscription.user_id == s.user_id)
                sub_res = await db.execute(sub_stmt)
                user_sub = sub_res.scalar_one_or_none()
                if user_sub and user_sub.payment_status != "active":
                    continue

            subscription_info = {
                "endpoint": s.endpoint,
                "keys": {
                    "p256dh": s.p256dh or "",
                    "auth": s.auth or ""
                }
            }

            try:
                # pywebpush is synchronous; invoke with short timeout
                webpush(
                    subscription_info=subscription_info,
                    data=payload_json,
                    vapid_private_key=vapid_private_key,
                    vapid_claims=get_vapid_claims(),
                    ttl=300
                )
                sent_count += 1
            except WebPushException as ex:
                failed_count += 1
                resp = ex.response
                # 404 Not Found or 410 Gone means the browser unsubscribed or subscription expired
                if resp is not None and resp.status_code in (404, 410):
                    stale_ids.append(s.id)
            except Exception as e:
                failed_count += 1
                logger.debug(f"WebPush delivery error for endpoint {s.endpoint[:30]}...: {e}")

        # Clean up stale / expired subscriptions
        if stale_ids:
            from sqlalchemy import delete
            del_stmt = delete(PushSubscription).where(PushSubscription.id.in_(stale_ids))
            await db.execute(del_stmt)
            await db.commit()

    return {"total": len(subs), "sent": sent_count, "failed": failed_count}
