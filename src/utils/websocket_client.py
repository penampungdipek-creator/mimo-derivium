"""
WebSocket Client - Async websocket client with reconnection and multiplexing.
Handles multiple exchange feeds with automatic reconnection.
"""

import asyncio
import json
import time
from typing import Optional, Callable, Any
from dataclasses import dataclass, field


@dataclass
class WSState:
    connected: bool = False
    reconnect_count: int = 0
    last_message_time: float = 0.0
    messages_received: int = 0
    messages_sent: int = 0


class WebSocketClient:
    """Async websocket client with auto-reconnection and message routing."""

    def __init__(
        self,
        url: str,
        name: str = "default",
        reconnect_delay: float = 5.0,
        max_reconnects: int = 10,
        ping_interval: float = 30.0,
    ):
        self.url = url
        self.name = name
        self.reconnect_delay = reconnect_delay
        self.max_reconnects = max_reconnects
        self.ping_interval = ping_interval
        self.state = WSState()
        self._handlers: dict[str, list[Callable]] = {}
        self._default_handlers: list[Callable] = []
        self._ws: Any = None
        self._running = False
        self._task: Optional[asyncio.Task] = None

    async def connect(self) -> bool:
        """Establish websocket connection."""
        try:
            import websockets
            self._ws = await websockets.connect(self.url)
            self.state.connected = True
            self.state.reconnect_count = 0
            return True
        except ImportError:
            print(f"[{self.name}] websockets not installed, using mock mode")
            self.state.connected = True
            return True
        except Exception as e:
            print(f"[{self.name}] Connection failed: {e}")
            return False

    async def disconnect(self) -> None:
        """Gracefully disconnect."""
        self._running = False
        if self._task:
            self._task.cancel()
        if self._ws:
            try:
                await self._ws.close()
            except Exception:
                pass
        self.state.connected = False

    async def send(self, data: dict) -> bool:
        """Send a JSON message."""
        if not self.state.connected:
            return False
        try:
            message = json.dumps(data)
            if self._ws and hasattr(self._ws, "send"):
                await self._ws.send(message)
            self.state.messages_sent += 1
            return True
        except Exception as e:
            print(f"[{self.name}] Send error: {e}")
            return False

    async def subscribe(self, channel: str, params: Optional[dict] = None) -> bool:
        """Subscribe to a channel."""
        msg = {"method": "subscribe", "params": [channel]}
        if params:
            msg["params"] = [params]
        return await self.send(msg)

    def on(self, event_type: str, handler: Callable) -> None:
        """Register a handler for a message type."""
        if event_type not in self._handlers:
            self._handlers[event_type] = []
        self._handlers[event_type].append(handler)

    def on_message(self, handler: Callable) -> None:
        """Register a default message handler."""
        self._default_handlers.append(handler)

    async def _process_message(self, raw: str) -> None:
        """Route incoming message to registered handlers."""
        self.state.messages_received += 1
        self.state.last_message_time = time.time()
        try:
            data = json.loads(raw)
        except json.JSONDecodeError:
            data = {"raw": raw}

        event_type = data.get("method", data.get("event", data.get("type", "unknown")))
        if event_type in self._handlers:
            for handler in self._handlers[event_type]:
                try:
                    if asyncio.iscoroutinefunction(handler):
                        await handler(data)
                    else:
                        handler(data)
                except Exception as e:
                    print(f"[{self.name}] Handler error: {e}")

        for handler in self._default_handlers:
            try:
                if asyncio.iscoroutinefunction(handler):
                    await handler(data)
                else:
                    handler(data)
            except Exception as e:
                print(f"[{self.name}] Default handler error: {e}")

    async def _listen_loop(self) -> None:
        """Main listen loop with reconnection logic."""
        while self._running:
            if not self.state.connected:
                success = await self._attempt_reconnect()
                if not success:
                    break
                continue
            try:
                if self._ws and hasattr(self._ws, "recv"):
                    raw = await self._ws.recv()
                    await self._process_message(raw)
                else:
                    await asyncio.sleep(1.0)
            except Exception as e:
                print(f"[{self.name}] Listen error: {e}")
                self.state.connected = False

    async def _attempt_reconnect(self) -> bool:
        """Attempt to reconnect with exponential backoff."""
        if self.state.reconnect_count >= self.max_reconnects:
            print(f"[{self.name}] Max reconnects reached")
            return False
        self.state.reconnect_count += 1
        delay = self.reconnect_delay * (2 ** min(self.state.reconnect_count - 1, 5))
        print(f"[{self.name}] Reconnecting in {delay:.1f}s (attempt {self.state.reconnect_count})")
        await asyncio.sleep(delay)
        return await self.connect()

    def start(self) -> None:
        """Start the listen loop as a background task."""
        self._running = True
        self._task = asyncio.ensure_future(self._listen_loop())

    def get_stats(self) -> dict:
        return {
            "name": self.name,
            "connected": self.state.connected,
            "reconnect_count": self.state.reconnect_count,
            "messages_received": self.state.messages_received,
            "messages_sent": self.state.messages_sent,
            "uptime": time.time() - self.state.last_message_time if self.state.last_message_time else 0,
        }
