"""Async WebSocket client supporting `websockets` with `wsproto` fallback."""

from __future__ import annotations

import asyncio
import ssl
from typing import Any
from urllib.parse import urlparse

try:
    import websockets
    from websockets.asyncio.client import connect as _ws_connect

    HAS_WEBSOCKETS = True
except ImportError:  # pragma: no cover - exercised on minimal environments
    websockets = None
    _ws_connect = None
    HAS_WEBSOCKETS = False

from wsproto import ConnectionType, WSConnection
from wsproto.events import (
    AcceptConnection,
    CloseConnection,
    Ping,
    Pong,
    RejectConnection,
    Request,
    TextMessage,
)


class AsyncWSClient:
    """Minimal async text WebSocket client with ping/pong and SSL-skip support."""

    def __init__(self) -> None:
        self._backend: str = ""
        self._ws: Any = None
        self._reader: asyncio.StreamReader | None = None
        self._writer: asyncio.StreamWriter | None = None
        self._ws_conn: WSConnection | None = None
        self._msg_queue: asyncio.Queue[str | None] = asyncio.Queue()
        self._pump_task: asyncio.Task[None] | None = None
        self._open = False
        self._write_lock = asyncio.Lock()

    @property
    def is_open(self) -> bool:
        if not self._open:
            return False
        if self._backend == "websockets":
            state = getattr(self._ws, "state", None)
            if state is not None:
                return str(state).endswith("OPEN") or getattr(state, "value", None) == 1
            return not bool(getattr(self._ws, "closed", False))
        return self._writer is not None and not self._writer.is_closing()

    async def connect(self, url: str, ssl_verify: bool = False, timeout: float = 6.0) -> None:
        await self.close()
        self._msg_queue = asyncio.Queue()
        ssl_ctx: ssl.SSLContext | None = None
        if url.startswith("wss://"):
            if ssl_verify:
                ssl_ctx = ssl.create_default_context()
            else:
                ssl_ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
                ssl_ctx.check_hostname = False
                ssl_ctx.verify_mode = ssl.CERT_NONE

        if HAS_WEBSOCKETS and _ws_connect is not None:
            kwargs: dict[str, Any] = {
                "open_timeout": timeout,
                "ping_interval": None,
                "close_timeout": 2.0,
            }
            if ssl_ctx is not None:
                kwargs["ssl"] = ssl_ctx
            self._ws = await _ws_connect(url, **kwargs)
            self._backend = "websockets"
            self._open = True
            return

        # Fallback: RFC 6455 client using asyncio streams + wsproto
        parsed = urlparse(url)
        host = parsed.hostname or "127.0.0.1"
        port = parsed.port or (443 if parsed.scheme == "wss" else 80)
        target = parsed.path or "/"
        if parsed.query:
            target = f"{target}?{parsed.query}"

        reader, writer = await asyncio.wait_for(
            asyncio.open_connection(host, port, ssl=ssl_ctx),
            timeout=timeout,
        )
        ws_conn = WSConnection(ConnectionType.CLIENT)
        host_header = f"{host}:{port}" if parsed.port else host
        writer.write(ws_conn.send(Request(host=host_header, target=target)))
        await writer.drain()

        accepted = False
        init_buf: list[str] = []
        while not accepted:
            data = await asyncio.wait_for(reader.read(65536), timeout=timeout)
            if not data:
                writer.close()
                raise ConnectionError("WebSocket server closed during handshake")
            ws_conn.receive_data(data)
            for event in ws_conn.events():
                if isinstance(event, AcceptConnection):
                    accepted = True
                elif isinstance(event, TextMessage):
                    init_buf.append(event.data)
                    if event.message_finished:
                        await self._msg_queue.put("".join(init_buf))
                        init_buf.clear()
                elif isinstance(event, RejectConnection):
                    writer.close()
                    raise ConnectionError(
                        f"WebSocket handshake rejected (HTTP {event.status_code})"
                    )

        self._reader = reader
        self._writer = writer
        self._ws_conn = ws_conn
        self._backend = "wsproto"
        self._open = True
        self._pump_task = asyncio.create_task(self._wsproto_pump(init_buf))

    async def _wsproto_pump(self, init_buf: list[str] | None = None) -> None:
        buf: list[str] = list(init_buf) if init_buf else []
        assert self._reader is not None and self._writer is not None and self._ws_conn is not None
        try:
            while self._open:
                data = await self._reader.read(65536)
                if not data:
                    break
                self._ws_conn.receive_data(data)
                for event in self._ws_conn.events():
                    if isinstance(event, TextMessage):
                        buf.append(event.data)
                        if event.message_finished:
                            await self._msg_queue.put("".join(buf))
                            buf.clear()
                    elif isinstance(event, Ping):
                        async with self._write_lock:
                            if self._writer and not self._writer.is_closing():
                                self._writer.write(self._ws_conn.send(event.response()))
                                await self._writer.drain()
                    elif isinstance(event, Pong):
                        continue
                    elif isinstance(event, CloseConnection):
                        async with self._write_lock:
                            if self._writer and not self._writer.is_closing():
                                try:
                                    self._writer.write(self._ws_conn.send(event.response()))
                                    await self._writer.drain()
                                except OSError:
                                    pass
                        self._open = False
                        return
        except (OSError, asyncio.CancelledError):
            pass
        finally:
            self._open = False
            await self._msg_queue.put(None)

    async def send_text(self, text: str) -> None:
        if not self.is_open:
            raise ConnectionError("WebSocket is not open")
        if self._backend == "websockets":
            await self._ws.send(text)
            return
        assert self._writer is not None and self._ws_conn is not None
        async with self._write_lock:
            self._writer.write(self._ws_conn.send(TextMessage(data=text)))
            await self._writer.drain()

    async def recv_text(self, timeout: float = 5.0) -> str:
        if self._backend == "websockets":
            msg = await asyncio.wait_for(self._ws.recv(), timeout=timeout)
            return msg if isinstance(msg, str) else msg.decode("utf-8", errors="replace")
        item = await asyncio.wait_for(self._msg_queue.get(), timeout=timeout)
        if item is None:
            raise ConnectionError("WebSocket connection closed")
        return item

    async def ping(self, timeout: float = 3.0) -> bool:
        if not self.is_open:
            return False
        try:
            if self._backend == "websockets":
                waiter = await self._ws.ping()
                await asyncio.wait_for(waiter, timeout=timeout)
                return True
            assert self._writer is not None and self._ws_conn is not None
            async with self._write_lock:
                self._writer.write(self._ws_conn.send(Ping(payload=b"snaptv")))
                await asyncio.wait_for(self._writer.drain(), timeout=timeout)
            return True
        except Exception:
            self._open = False
            return False

    async def close(self) -> None:
        self._open = False
        if self._pump_task is not None:
            self._pump_task.cancel()
            try:
                await self._pump_task
            except (asyncio.CancelledError, Exception):
                pass
            self._pump_task = None

        if self._backend == "websockets" and self._ws is not None:
            try:
                await self._ws.close()
            except Exception:
                pass
            self._ws = None
        elif self._writer is not None:
            if self._ws_conn is not None and not self._writer.is_closing():
                try:
                    self._writer.write(self._ws_conn.send(CloseConnection(code=1000)))
                    await self._writer.drain()
                except Exception:
                    pass
            try:
                self._writer.close()
                await self._writer.wait_closed()
            except Exception:
                pass
            self._writer = None
            self._reader = None
            self._ws_conn = None
        self._backend = ""
