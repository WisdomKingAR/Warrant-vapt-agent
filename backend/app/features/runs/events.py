"""WebSocket delivery for run events, docs/06 section 6.

The run loop is synchronous and may execute in a worker thread, so the sink
hands each event to the owning event loop with run_coroutine_threadsafe.
Connections are grouped per run id; a run with no open socket simply drops
its events instead of buffering them.
"""

import asyncio
from typing import Dict, List, Optional

from fastapi import WebSocket

from app.features.runs.service import EventSink


class ConnectionManager:
    def __init__(self) -> None:
        self._connections: Dict[str, List[WebSocket]] = {}

    async def connect(self, run_id: str, websocket: WebSocket) -> None:
        await websocket.accept()
        self._connections.setdefault(run_id, []).append(websocket)

    def disconnect(self, run_id: str, websocket: WebSocket) -> None:
        conns = self._connections.get(run_id, [])
        if websocket in conns:
            conns.remove(websocket)
        if not conns:
            self._connections.pop(run_id, None)

    async def broadcast(self, run_id: str, event: dict) -> None:
        for websocket in list(self._connections.get(run_id, [])):
            try:
                await websocket.send_json(event)
            except Exception:
                self.disconnect(run_id, websocket)


manager = ConnectionManager()


class WebSocketSink(EventSink):
    """EventSink that broadcasts each event to that run's WebSocket clients."""

    def __init__(self, run_id: str, loop: Optional[asyncio.AbstractEventLoop] = None) -> None:
        self.run_id = run_id
        try:
            self._loop = loop or asyncio.get_running_loop()
        except RuntimeError:
            self._loop = None

    def emit(self, event: dict) -> None:
        if self._loop is None or self._loop.is_closed():
            return
        try:
            asyncio.run_coroutine_threadsafe(
                manager.broadcast(self.run_id, event), self._loop
            )
        except RuntimeError:
            # The loop is shutting down; dropping the event is honest and safe.
            return
