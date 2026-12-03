"""High-Performance In-Memory Signal Bus & Event Hub.

Eliminates disk polling latency between Market Scanner and Central Auto-Trader.
Transfers signals in-memory (< 1ms latency) while maintaining asynchronous
background disk persistence for complete data preservation.
"""

import asyncio
import collections
import json
import logging
import os
from pathlib import Path
from typing import Dict, Any, List, Callable, Optional, Awaitable, Union

logger = logging.getLogger("SignalBus")


def read_tail_lines(path: Path, limit: int = 50, max_bytes: int = 262144) -> List[str]:
    """Read up to the last `limit` non-empty lines without loading huge JSONL files."""
    if not path.exists():
        return []
    with open(path, "rb") as fh:
        fh.seek(0, os.SEEK_END)
        size = fh.tell()
        if size <= 0:
            return []
        offset = max(0, size - max_bytes)
        fh.seek(offset, os.SEEK_SET)
        chunk = fh.read().decode("utf-8", errors="replace")
    lines = chunk.splitlines()
    if offset > 0 and lines:
        lines = lines[1:]
    non_empty = [ln.strip() for ln in lines if ln.strip()]
    return non_empty[-limit:] if limit > 0 else non_empty


class SignalBus:
    """Ultra-low latency in-memory event bus for trading signals."""
    
    _subscribers: List[Callable[[Dict[str, Any]], Union[Awaitable[None], None]]] = []
    _recent_signals: collections.deque = collections.deque(maxlen=200)
    _signal_queue: Optional[asyncio.Queue] = None
    _writer_task: Optional[asyncio.Task] = None
    _journal_path: Optional[Path] = None

    @classmethod
    def clear(cls) -> None:
        """Reset in-memory state for testing and initialization."""
        cls._recent_signals.clear()
        cls._subscribers.clear()
        cls._signal_queue = None
        cls._writer_task = None

    @classmethod
    def set_journal_path(cls, path: Union[str, Path]) -> None:
        cls._journal_path = Path(path)
        cls._journal_path.parent.mkdir(parents=True, exist_ok=True)

    @classmethod
    def get_journal_path(cls) -> Path:
        if cls._journal_path is None:
            # Default to standard scanner data path
            from core.central.auto_trader import JOURNAL_PATH
            cls._journal_path = JOURNAL_PATH
        return cls._journal_path

    @classmethod
    def subscribe(cls, callback: Callable[[Dict[str, Any]], Union[Awaitable[None], None]]) -> None:
        """Register a consumer callback (e.g., AutoTrader)."""
        if callback not in cls._subscribers:
            cls._subscribers.append(callback)

    @classmethod
    def unsubscribe(cls, callback: Callable[[Dict[str, Any]], Union[Awaitable[None], None]]) -> None:
        if callback in cls._subscribers:
            cls._subscribers.remove(callback)

    @classmethod
    async def publish(cls, signal: Dict[str, Any]) -> None:
        """Publishes a signal in-memory to all subscribers and enqueues disk persistence."""
        if not isinstance(signal, dict) or not signal.get("symbol"):
            return

        # 1. Update In-Memory Ring Buffer
        cls._recent_signals.append(dict(signal))

        # 2. Dispatch in-memory to subscribers immediately (< 1ms)
        for sub in list(cls._subscribers):
            try:
                res = sub(signal)
                if asyncio.iscoroutine(res):
                    asyncio.create_task(res)
            except Exception as e:
                logger.error(f"Error in signal subscriber {sub}: {e}")

        # 3. Enqueue for background async batch disk persistence
        if cls._signal_queue is not None:
            try:
                cls._signal_queue.put_nowait(signal)
            except Exception as exc:
                logger.debug("suppressed exception in signal_bus.py: %s", exc)
                pass
        else:
            # Fallback sync append if loop not running
            cls._sync_persist(signal)

    @classmethod
    def get_recent_signals(cls, limit: int = 50) -> List[Dict[str, Any]]:
        """Reads signals instantly from RAM instead of disk."""
        signals = list(cls._recent_signals)
        if signals:
            return signals[-limit:]
        
        # Cold start fallback: populate from journal file once
        return cls._seed_from_journal(limit)

    @classmethod
    def _seed_from_journal(cls, limit: int = 50) -> List[Dict[str, Any]]:
        journal = cls.get_journal_path()
        if not journal.exists():
            return []
        loaded: List[Dict[str, Any]] = []
        try:
            for line in read_tail_lines(journal, limit=limit):
                try:
                    s = json.loads(line)
                    if isinstance(s, dict) and s.get("symbol"):
                        loaded.append(s)
                        cls._recent_signals.append(s)
                except Exception as exc:
                    logger.debug("suppressed exception in signal_bus.py: %s", exc)
                    continue
        except Exception as e:
            logger.warning(f"Could not seed signals from journal: {e}")
        return loaded

    @classmethod
    def _sync_persist(cls, signal: Dict[str, Any]) -> None:
        if os.getenv("PYTEST_CURRENT_TEST"):
            return  # Prevent test assertions from contaminating real journal file
        journal = cls.get_journal_path()
        try:
            with open(journal, "a", encoding="utf-8") as f:
                f.write(json.dumps(signal, ensure_ascii=False) + "\n")
        except Exception as e:
            logger.error(f"Failed to persist signal to journal: {e}")

    @classmethod
    async def start_background_writer(cls) -> None:
        """Starts the async non-blocking file writer task."""
        if cls._writer_task is not None and not cls._writer_task.done():
            return
        cls._signal_queue = asyncio.Queue(maxsize=10000)
        # Pre-seed recent signals in RAM
        cls._seed_from_journal(100)
        cls._writer_task = asyncio.create_task(cls._writer_loop())

    @classmethod
    async def stop_background_writer(cls) -> None:
        if cls._writer_task:
            cls._writer_task.cancel()
            try:
                await cls._writer_task
            except asyncio.CancelledError:
                pass
            cls._writer_task = None

    @classmethod
    async def _writer_loop(cls) -> None:
        journal = cls.get_journal_path()
        while True:
            try:
                signal = await cls._signal_queue.get()
                batch = [signal]
                # Collect any pending signals in queue to write as a single batch
                while not cls._signal_queue.empty() and len(batch) < 50:
                    try:
                        batch.append(cls._signal_queue.get_nowait())
                    except asyncio.QueueEmpty:
                        break

                # Non-blocking threadpool file append
                def _write():
                    with open(journal, "a", encoding="utf-8") as f:
                        for s in batch:
                            f.write(json.dumps(s, ensure_ascii=False) + "\n")

                await asyncio.to_thread(_write)
                for _ in batch:
                    cls._signal_queue.task_done()
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Error writing signals to journal: {e}")
                await asyncio.sleep(1.0)
