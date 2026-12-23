"""Shared pytest fixtures: local Mock Samsung Tizen TV server and live SnapTV server."""

from __future__ import annotations

import asyncio
import json
import socket
import threading
import time
from typing import Any

import pytest
import uvicorn
from fastapi import FastAPI, WebSocket, WebSocketDisconnect

from snaptv.server.app import create_app


def get_free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


class MockSamsungTV:
    """In-process mock Samsung Tizen TV serving REST v2 and WebSocket remote channel."""

    def __init__(self) -> None:
        self.port = get_free_port()
        self.power_state = "on"
        self.token_to_issue = "MOCK_TOKEN_98765"
        self.received_messages: list[dict[str, Any]] = []
        self.rest_launches: list[str] = []
        self.active_sockets: list[WebSocket] = []
        self.connect_count = 0
        self.loop: asyncio.AbstractEventLoop | None = None
        self._server: uvicorn.Server | None = None
        self._thread: threading.Thread | None = None
        self.app = self._build_app()

    def _build_app(self) -> FastAPI:
        mock = self
        app = FastAPI()

        @app.get("/api/v2/")
        async def info() -> dict[str, Any]:
            return {
                "id": "uuid:mock-samsung-tv",
                "name": "Living Room QLED",
                "device": {
                    "name": "Living Room QLED",
                    "modelName": "QN65Q70D",
                    "wifiMac": "11:22:33:44:55:66",
                    "OS": "Tizen",
                    "TokenAuthSupport": "false",
                    "PowerState": mock.power_state,
                },
            }

        @app.post("/api/v2/applications/{app_id}")
        async def launch_rest(app_id: str) -> dict[str, Any]:
            mock.rest_launches.append(app_id)
            return {"ok": True}

        @app.websocket("/api/v2/channels/samsung.remote.control")
        async def ws_remote(ws: WebSocket) -> None:
            mock.loop = asyncio.get_running_loop()
            await ws.accept()
            mock.connect_count += 1
            mock.active_sockets.append(ws)
            await ws.send_text(
                json.dumps(
                    {
                        "event": "ms.channel.connect",
                        "data": {"id": "mock-client", "token": mock.token_to_issue},
                    }
                )
            )
            try:
                while True:
                    raw = await ws.receive_text()
                    mock.received_messages.append(json.loads(raw))
            except (WebSocketDisconnect, Exception):
                pass
            finally:
                if ws in mock.active_sockets:
                    mock.active_sockets.remove(ws)

        return app

    def start(self) -> None:
        config = uvicorn.Config(self.app, host="127.0.0.1", port=self.port, log_level="error")
        self._server = uvicorn.Server(config)
        self._thread = threading.Thread(target=self._server.run, daemon=True)
        self._thread.start()
        deadline = time.monotonic() + 5.0
        while time.monotonic() < deadline and not self._server.started:
            time.sleep(0.02)

    def stop(self) -> None:
        if self._server is not None:
            self._server.should_exit = True
        if self._thread is not None:
            self._thread.join(timeout=3.0)

    def force_drop_sockets(self) -> None:
        """Simulate Samsung's 60s silent WebSocket drop."""
        if self.loop is None:
            return
        for ws in list(self.active_sockets):
            fut = asyncio.run_coroutine_threadsafe(ws.close(code=1001), self.loop)
            try:
                fut.result(timeout=2.0)
            except Exception:
                pass
        time.sleep(0.1)


@pytest.fixture
def mock_tv() -> MockSamsungTV:
    tv = MockSamsungTV()
    tv.start()
    yield tv
    tv.stop()


@pytest.fixture
def live_snaptv_server(tmp_path):
    """Run the real SnapTV FastAPI app on an ephemeral localhost port in Demo Mode."""
    port = get_free_port()
    app = create_app(
        config_path=tmp_path / "config.json",
        db_path=tmp_path / "screentime.db",
        media_dir=tmp_path / "photos",
        demo_mode=True,
        port_override=port,
        start_background_tasks=False,
    )
    config = uvicorn.Config(app, host="127.0.0.1", port=port, log_level="error")
    server = uvicorn.Server(config)
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    deadline = time.monotonic() + 5.0
    while time.monotonic() < deadline and not server.started:
        time.sleep(0.02)
    yield f"http://127.0.0.1:{port}", app.state.snaptv
    server.should_exit = True
    thread.join(timeout=3.0)
