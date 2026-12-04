"""WebSocket Real-Time Streaming Server for User Portfolio and Live Trade Feeds."""

import asyncio
import json
from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Query
import logging
from typing import Optional, Dict, Set

from core.vault.database import async_session as AsyncSessionLocal
from core.central.portfolio_service import PortfolioService
from core.auth_utils import verify_access_token

logger = logging.getLogger(__name__)

router = APIRouter(tags=["WebSocket Real-Time Portfolio Streaming"])


class ConnectionManager:
    """Manages active WebSocket subscribers."""

    def __init__(self):
        self.active_connections: Dict[str, Set[WebSocket]] = {}

    async def connect(self, user_id: str, websocket: WebSocket):
        await websocket.accept()
        if user_id not in self.active_connections:
            self.active_connections[user_id] = set()
        self.active_connections[user_id].add(websocket)

    def disconnect(self, user_id: str, websocket: WebSocket):
        if user_id in self.active_connections:
            self.active_connections[user_id].discard(websocket)
            if not self.active_connections[user_id]:
                del self.active_connections[user_id]

    async def broadcast_to_user(self, user_id: str, message: dict):
        if user_id in self.active_connections:
            payload = json.dumps(message)
            dead_connections = []
            for connection in self.active_connections[user_id]:
                try:
                    await connection.send_text(payload)
                except Exception as exc:
                    logger.debug("ws send failed for user %s: %s", user_id, exc)
                    dead_connections.append(connection)
            for dead in dead_connections:
                self.disconnect(user_id, dead)


manager = ConnectionManager()


@router.websocket("/ws/portfolio/{user_id}")
async def websocket_portfolio_stream(
    websocket: WebSocket,
    user_id: str,
    exchange_id: Optional[str] = None
):
    """
    Real-time continuous WebSocket stream of a user's portfolio state.
    Periodically emits Net Asset Value (NAV), balances, active positions, and unrealized PnL.
    Accepts client actions: 'refresh', 'ping', 'set_interval'.
    Auth (F-09): prefer Authorization: Bearer <token>, then ibots_session_jwt cookie.
    Query param ?token= is accepted only as migration fallback for legacy browser
    clients that cannot set headers/cookies; tokens are never logged or echoed.
    Token subject must match {user_id} (admins may open any stream).
    """
    token = (websocket.headers.get("authorization") or "").strip()
    auth_source = "header"
    if not token:
        token = (websocket.cookies.get("ibots_session_jwt") or "").strip()
        auth_source = "cookie"
    if not token:
        token = (websocket.query_params.get("token") or "").strip()
        auth_source = "query"
    if token.lower().startswith("bearer "):
        token = token.split(" ", 1)[1].strip()
    payload = verify_access_token(token) if token else None
    if not payload or (payload.get("sub") != user_id and payload.get("role") != "admin"):
        await websocket.close(code=1008)
        return
    if auth_source == "query":
        logger.info("ws portfolio auth via query token (migration fallback) for user_id=%s", user_id)
    await manager.connect(user_id, websocket)
    interval = 3.0  # default stream cadence in seconds

    async def push_portfolio_loop():
        while True:
            try:
                async with AsyncSessionLocal() as session:
                    summary = await PortfolioService.get_user_portfolio_summary(
                        session=session,
                        user_id=user_id,
                        exchange_id=exchange_id
                    )
                    await websocket.send_text(json.dumps({
                        "event": "portfolio_update",
                        "user_id": user_id,
                        "data": summary
                    }))
                await asyncio.sleep(interval)
            except asyncio.CancelledError:
                break
            except Exception as e:
                try:
                    await websocket.send_text(json.dumps({
                        "event": "error",
                        "error": str(e)
                    }))
                except Exception as send_exc:
                    logger.debug("ws error frame send failed for user %s: %s", user_id, send_exc)
                    break
                await asyncio.sleep(interval)

    push_task = asyncio.create_task(push_portfolio_loop())

    try:
        while True:
            data_text = await websocket.receive_text()
            try:
                cmd = json.loads(data_text)
                action = cmd.get("action")
                if action == "ping":
                    await websocket.send_text(json.dumps({"event": "pong", "timestamp": int(asyncio.get_event_loop().time() * 1000)}))
                elif action == "set_interval":
                    interval = max(1.0, float(cmd.get("interval_seconds", 3.0)))
                    await websocket.send_text(json.dumps({"event": "interval_updated", "interval_seconds": interval}))
                elif action == "refresh":
                    async with AsyncSessionLocal() as session:
                        summary = await PortfolioService.get_user_portfolio_summary(
                            session=session,
                            user_id=user_id,
                            exchange_id=exchange_id
                        )
                        await websocket.send_text(json.dumps({
                            "event": "portfolio_update",
                            "user_id": user_id,
                            "data": summary
                        }))
            except Exception as exc:
                logger.debug("ws client message ignored for user %s: %s", user_id, exc)
    except WebSocketDisconnect:
        manager.disconnect(user_id, websocket)
        push_task.cancel()
    except Exception as exc:
        logger.debug("suppressed exception in websocket_stream.py: %s", exc)
        manager.disconnect(user_id, websocket)
        push_task.cancel()


@router.websocket("/ws/central")
async def websocket_central_events(websocket: WebSocket):
    """Inter-service WebSocket bus - admin/service authenticated only.

    F-09: query-param tokens are disallowed here (they leak via logs/proxies);
    callers must send `Authorization: Bearer <admin_token>`.
    """
    token = (websocket.headers.get("authorization") or "").strip()
    if token.lower().startswith("bearer "):
        token = token.split(" ", 1)[1].strip()
    payload = verify_access_token(token) if token else None
    if not payload or payload.get("role") != "admin":
        await websocket.close(code=1008)
        return

    await websocket.accept()
    try:
        await websocket.send_text(json.dumps({
            "event": "connected",
            "message": "IBO-TS Central Inter-Service Event Bus Connected"
        }))
        while True:
            msg = await websocket.receive_text()
            # Echo or broadcast back (authenticated admin/service channel only)
            await websocket.send_text(json.dumps({
                "event": "ack",
                "received": msg
            }))
    except WebSocketDisconnect:
        pass
