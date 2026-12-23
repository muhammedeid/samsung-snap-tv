"""Resilient Samsung Tizen Smart TV client with keep-alive, auto-reconnect, WoL, and Demo Mode."""

from __future__ import annotations

import asyncio
import base64
import json
import time
import urllib.error
import urllib.request
from collections import deque
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from typing import Any
from urllib.parse import quote

from snaptv.config import TVConfig

from .discovery import probe_samsung_rest
from .keys import (
    KEY_FF,
    KEY_MUTE,
    KEY_PAUSE,
    KEY_PLAY,
    KEY_PLAY_BACK,
    KEY_POWER,
    KEY_REWIND,
    KEY_STOP,
    KEY_VOLDOWN,
    KEY_VOLUP,
    extract_youtube_video_id,
    get_app_by_alias,
)
from .wol import send_wol
from .ws_transport import AsyncWSClient

KEEP_ALIVE_INTERVAL_S = 25.0
POWER_OFF_COOLDOWN_S = 8.0


class SamsungTVError(RuntimeError):
    """Raised when a TV command fails with a user-actionable explanation."""


@dataclass
class DemoTVState:
    """Simulated Samsung QLED 65\" TV state for offline testing and preview."""

    power_on: bool = True
    is_paused: bool = False
    is_muted: bool = False
    volume: int = 24
    active_app: str = "YouTube"
    active_app_id: str = "111299001912"
    last_text: str = ""
    last_url: str = ""
    last_key: str = ""
    history: deque[dict[str, Any]] = field(default_factory=lambda: deque(maxlen=40))


class SamsungTVClient:
    """High-reliability Samsung Smart TV controller over local Wi-Fi."""

    def __init__(
        self,
        config: TVConfig,
        on_config_update: Callable[[TVConfig], None] | None = None,
        on_event: Callable[[str, dict[str, Any]], Awaitable[None]] | None = None,
        rest_port: int = 8001,
    ) -> None:
        self.config = config
        self._on_config_update = on_config_update
        self._on_event = on_event
        self._rest_port = rest_port
        self._ws = AsyncWSClient()
        self._lock = asyncio.Lock()
        self._keepalive_task: asyncio.Task[None] | None = None
        self._connected = False
        self._is_paused = False
        self._is_muted = False
        self._power_on = False
        self._last_power_off_ts = 0.0
        self._last_error = ""
        self._last_command = ""
        self._last_command_at = 0.0
        self._reconnect_count = 0
        self._demo = DemoTVState()
        self._stopping = False

    def _emit_sync_config(self) -> None:
        if self._on_config_update is not None:
            self._on_config_update(self.config)

    async def _emit(self, event_type: str, data: dict[str, Any]) -> None:
        if self._on_event is not None:
            try:
                await self._on_event(event_type, data)
            except Exception:
                pass

    def _record_command(self, kind: str, detail: str) -> None:
        self._last_command = f"{kind}: {detail}"
        self._last_command_at = time.time()
        if self.config.demo_mode:
            self._demo.history.appendleft(
                {"kind": kind, "detail": detail, "ts": self._last_command_at}
            )

    @property
    def is_connected(self) -> bool:
        return True if self.config.demo_mode else (self._connected and self._ws.is_open)

    @property
    def is_paused(self) -> bool:
        return self._demo.is_paused if self.config.demo_mode else self._is_paused

    @property
    def is_muted(self) -> bool:
        return self._demo.is_muted if self.config.demo_mode else self._is_muted

    def sync_playback_state(self, paused: bool) -> None:
        """Align internal play/pause tracking with what is currently on screen."""
        self._is_paused = bool(paused)
        self._demo.is_paused = bool(paused)

    def get_status(self) -> dict[str, Any]:
        if self.config.demo_mode:
            return {
                "connected": True,
                "demo_mode": True,
                "ip": self.config.ip or "192.168.1.24 (Demo)",
                "mac": self.config.mac or "AA:BB:CC:DD:EE:FF",
                "name": self.config.name or "Samsung QLED 65\" (Demo)",
                "model": self.config.model or "QN65Q70D",
                "port": self.config.port,
                "use_ssl": self.config.use_ssl,
                "paired": True,
                "power_state": "on" if self._demo.power_on else "standby",
                "is_paused": self._demo.is_paused,
                "is_muted": self._demo.is_muted,
                "volume": self._demo.volume,
                "active_app": self._demo.active_app,
                "active_app_id": self._demo.active_app_id,
                "last_text": self._demo.last_text,
                "last_url": self._demo.last_url,
                "last_key": self._demo.last_key,
                "last_command": self._last_command,
                "last_command_at": self._last_command_at,
                "last_error": self._last_error,
                "reconnect_count": self._reconnect_count,
                "play_pause_mode": self.config.play_pause_mode,
            }
        return {
            "connected": self.is_connected,
            "demo_mode": False,
            "ip": self.config.ip,
            "mac": self.config.mac,
            "name": self.config.name,
            "model": self.config.model,
            "port": self.config.port,
            "use_ssl": self.config.use_ssl,
            "paired": bool(self.config.token),
            "power_state": "on" if self._power_on else ("standby" if self.config.ip else "unknown"),
            "is_paused": self._is_paused,
            "is_muted": self._is_muted,
            "volume": None,
            "active_app": "",
            "active_app_id": "",
            "last_text": "",
            "last_url": "",
            "last_key": "",
            "last_command": self._last_command,
            "last_command_at": self._last_command_at,
            "last_error": self._last_error,
            "reconnect_count": self._reconnect_count,
            "play_pause_mode": self.config.play_pause_mode,
        }

    def _build_ws_url(self, port: int | None = None, use_ssl: bool | None = None) -> str:
        p = port if port is not None else self.config.port
        ssl_flag = self.config.use_ssl if use_ssl is None else use_ssl
        scheme = "wss" if ssl_flag else "ws"
        name_b64 = base64.b64encode(self.config.remote_name.encode("utf-8")).decode("ascii")
        url = f"{scheme}://{self.config.ip}:{p}/api/v2/channels/samsung.remote.control?name={quote(name_b64)}"
        if self.config.token:
            url += f"&token={quote(self.config.token)}"
        return url

    async def start(self) -> None:
        self._stopping = False
        if not self.config.demo_mode and self.config.ip:
            try:
                await self.connect(timeout=4.0)
            except SamsungTVError as exc:
                self._last_error = str(exc)
        if self._keepalive_task is None or self._keepalive_task.done():
            self._keepalive_task = asyncio.create_task(self._keepalive_loop())

    async def stop(self) -> None:
        self._stopping = True
        if self._keepalive_task is not None:
            self._keepalive_task.cancel()
            try:
                await self._keepalive_task
            except (asyncio.CancelledError, Exception):
                pass
            self._keepalive_task = None
        await self.disconnect()

    async def connect(self, timeout: float = 12.0) -> dict[str, Any]:
        """Connect to the Samsung TV WebSocket and persist pairing token on Allow."""
        if self.config.demo_mode:
            self._connected = True
            self._power_on = self._demo.power_on
            self._last_error = ""
            await self._emit("tv_status", self.get_status())
            return self.get_status()

        if not self.config.ip:
            raise SamsungTVError(
                "TV IP address is not configured. Use Discover or enter the Samsung TV IP."
            )

        async with self._lock:
            return await self._connect_locked(timeout=timeout)

    async def _connect_locked(self, timeout: float = 12.0) -> dict[str, Any]:
        # Probe REST info first to enrich model/MAC/token auth support when reachable
        info = await asyncio.to_thread(probe_samsung_rest, self.config.ip, self._rest_port, 1.4)
        if info is not None:
            self.config.name = info.name or self.config.name
            self.config.model = info.model or self.config.model
            if info.mac and not self.config.mac:
                self.config.mac = info.mac
            self._power_on = info.power_state == "on"
            self._emit_sync_config()

        candidates: list[tuple[int, bool]] = [(self.config.port, self.config.use_ssl)]
        if self.config.use_ssl and self.config.port == 8002:
            candidates.append((8001, False))

        last_exc: Exception | None = None
        for port, use_ssl in candidates:
            url = self._build_ws_url(port=port, use_ssl=use_ssl)
            try:
                await self._ws.connect(url, ssl_verify=False, timeout=min(timeout, 6.0))
                msg = await self._ws.recv_text(timeout=timeout)
                payload = json.loads(msg)
                event = str(payload.get("event") or "")
                if event == "ms.channel.connect":
                    data = payload.get("data") or {}
                    token = str(data.get("token") or "").strip()
                    if token and token != self.config.token:
                        self.config.token = token
                        self._emit_sync_config()
                    self.config.port = port
                    self.config.use_ssl = use_ssl
                    self._connected = True
                    self._power_on = True
                    self._last_error = ""
                    self._emit_sync_config()
                    await self._emit("tv_status", self.get_status())
                    return self.get_status()
                if event == "ms.channel.unauthorized":
                    raise SamsungTVError(
                        "Pairing denied on Samsung TV. Press 'Allow' on the TV prompt (or check External Device Manager > Device Connect Manager)."
                    )
                if event == "ms.channel.timeOut":
                    raise SamsungTVError(
                        "Pairing timed out waiting for approval on the Samsung TV screen."
                    )
                # Unknown initial frame: still mark connected if socket stayed open
                self._connected = True
                self._last_error = ""
                await self._emit("tv_status", self.get_status())
                return self.get_status()
            except SamsungTVError:
                await self._ws.close()
                raise
            except Exception as exc:
                last_exc = exc
                await self._ws.close()

        self._connected = False
        self._last_error = (
            f"Could not connect to Samsung TV at {self.config.ip} ({last_exc}). "
            "Check that TV and laptop are on the same Wi-Fi and TV is powered on."
        )
        await self._emit("tv_status", self.get_status())
        raise SamsungTVError(self._last_error)

    async def disconnect(self) -> None:
        self._connected = False
        await self._ws.close()
        await self._emit("tv_status", self.get_status())

    async def _keepalive_loop(self) -> None:
        """Keep Samsung's idle WS alive so the first snap after silence never drops."""
        while not self._stopping:
            await asyncio.sleep(KEEP_ALIVE_INTERVAL_S)
            if self._stopping or self.config.demo_mode or not self.config.ip:
                continue
            if self._ws.is_open:
                ok = await self._ws.ping(timeout=3.0)
                if ok:
                    continue
                self._connected = False
            # Proactively reconnect if TV reports power on
            info = await asyncio.to_thread(probe_samsung_rest, self.config.ip, self._rest_port, 1.2)
            if info is not None and info.power_state == "on":
                self._power_on = True
                try:
                    async with self._lock:
                        if not self._ws.is_open:
                            self._reconnect_count += 1
                            await self._connect_locked(timeout=6.0)
                except SamsungTVError:
                    pass
            elif info is not None:
                self._power_on = False

    async def _send_payload(self, payload: dict[str, Any], allow_retry: bool = True) -> None:
        """Send JSON over WS with automatic single reconnect + retry on dropped socket."""
        encoded = json.dumps(payload)
        async with self._lock:
            if not self._ws.is_open:
                self._reconnect_count += 1
                await self._connect_locked(timeout=6.0)
            try:
                await self._ws.send_text(encoded)
                return
            except Exception as first_err:
                self._connected = False
                await self._ws.close()
                if not allow_retry:
                    raise SamsungTVError(f"Failed to send TV command: {first_err}") from first_err
                # Retry once immediately after reconnecting (fixes Samsung 60s silent drop)
                self._reconnect_count += 1
                await self._connect_locked(timeout=6.0)
                await self._ws.send_text(encoded)

    async def send_key(self, key: str, times: int = 1, delay: float = 0.08) -> dict[str, Any]:
        """Send a Samsung remote key (e.g. KEY_PLAY, KEY_PAUSE, KEY_VOLUP)."""
        key = key.strip().upper()
        if not key.startswith("KEY_"):
            key = f"KEY_{key}"
        repeat = max(1, min(int(times), 30))

        if self.config.demo_mode:
            for _ in range(repeat):
                self._demo.last_key = key
                if key == KEY_VOLUP:
                    self._demo.volume = min(100, self._demo.volume + 1)
                    self._demo.is_muted = False
                elif key == KEY_VOLDOWN:
                    self._demo.volume = max(0, self._demo.volume - 1)
                elif key == KEY_MUTE:
                    self._demo.is_muted = not self._demo.is_muted
                elif key == KEY_PAUSE:
                    self._demo.is_paused = True
                elif key == KEY_PLAY:
                    self._demo.is_paused = False
                elif key == KEY_PLAY_BACK:
                    self._demo.is_paused = not self._demo.is_paused
                elif key == KEY_POWER:
                    self._demo.power_on = not self._demo.power_on
                    if not self._demo.power_on:
                        self._last_power_off_ts = time.monotonic()
            self._record_command("key", f"{key} x{repeat}")
            await self._emit("tv_status", self.get_status())
            return {"ok": True, "key": key, "times": repeat, "demo": True}

        for idx in range(repeat):
            await self._send_payload(
                {
                    "method": "ms.remote.control",
                    "params": {
                        "Cmd": "Click",
                        "DataOfCmd": key,
                        "Option": "false",
                        "TypeOfRemote": "SendRemoteKey",
                    },
                }
            )
            if key == KEY_MUTE:
                self._is_muted = not self._is_muted
            elif key == KEY_PAUSE:
                self._is_paused = True
            elif key == KEY_PLAY:
                self._is_paused = False
            elif key == KEY_PLAY_BACK:
                self._is_paused = not self._is_paused
            elif key == KEY_POWER:
                self._power_on = False
                self._last_power_off_ts = time.monotonic()
            if idx + 1 < repeat and delay > 0:
                await asyncio.sleep(delay)

        self._record_command("key", f"{key} x{repeat}")
        await self._emit("tv_status", self.get_status())
        return {"ok": True, "key": key, "times": repeat}

    async def play(self) -> dict[str, Any]:
        return await self.send_key(KEY_PLAY)

    async def pause(self) -> dict[str, Any]:
        return await self.send_key(KEY_PAUSE)

    async def play_pause(self) -> dict[str, Any]:
        """Explicitly send KEY_PLAY / KEY_PAUSE (never KEY_ENTER!)."""
        if self.config.play_pause_mode == "key_play_back":
            return await self.send_key(KEY_PLAY_BACK)
        target = KEY_PLAY if self.is_paused else KEY_PAUSE
        return await self.send_key(target)

    async def media_action(self, action: str) -> dict[str, Any]:
        act = action.strip().lower()
        if act == "play":
            return await self.play()
        if act == "pause":
            return await self.pause()
        if act in {"play_pause", "toggle"}:
            return await self.play_pause()
        if act == "stop":
            return await self.send_key(KEY_STOP)
        if act in {"rewind", "rw", "back10"}:
            return await self.send_key(KEY_REWIND)
        if act in {"ff", "fast_forward", "fwd"}:
            return await self.send_key(KEY_FF)
        raise SamsungTVError(f"Unsupported media action: {action}")

    async def volume_action(self, action: str, steps: int = 1) -> dict[str, Any]:
        act = action.strip().lower()
        if act == "up":
            return await self.send_key(KEY_VOLUP, times=steps)
        if act == "down":
            return await self.send_key(KEY_VOLDOWN, times=steps)
        if act in {"mute", "mute_toggle"}:
            return await self.send_key(KEY_MUTE)
        raise SamsungTVError(f"Unsupported volume action: {action}")

    async def is_power_on(self) -> bool:
        if self.config.demo_mode:
            return self._demo.power_on
        if not self.config.ip:
            return False
        info = await asyncio.to_thread(probe_samsung_rest, self.config.ip, self._rest_port, 1.2)
        if info is None:
            return False
        self._power_on = info.power_state == "on"
        return self._power_on

    async def power_on(self, wait_seconds: float = 12.0) -> dict[str, Any]:
        """Wake Samsung TV using Wake-on-LAN and wait until REST responds."""
        if self.config.demo_mode:
            self._demo.power_on = True
            self._power_on = True
            self._record_command("power", "on (demo)")
            await self._emit("tv_status", self.get_status())
            return {"ok": True, "action": "on", "demo": True}

        if await self.is_power_on():
            return {"ok": True, "action": "on", "already_on": True}

        since_off = time.monotonic() - self._last_power_off_ts
        if self._last_power_off_ts > 0 and since_off < POWER_OFF_COOLDOWN_S:
            await asyncio.sleep(POWER_OFF_COOLDOWN_S - since_off)

        if not self.config.mac:
            raise SamsungTVError(
                "TV MAC address is required for Wake-on-LAN. Discover the TV while it is ON once to save its MAC."
            )

        targets = await asyncio.to_thread(send_wol, self.config.mac, self.config.ip, 5, 0.35)
        deadline = time.monotonic() + max(1.0, wait_seconds)
        awake = False
        while time.monotonic() < deadline:
            if await self.is_power_on():
                awake = True
                break
            await asyncio.sleep(0.8)

        if awake:
            try:
                await self.connect(timeout=5.0)
            except SamsungTVError:
                pass
        self._record_command("power", f"wol -> {'awake' if awake else 'pending'}")
        await self._emit("tv_status", self.get_status())
        return {"ok": True, "action": "on", "awake": awake, "wol_targets": targets}

    async def power_off(self) -> dict[str, Any]:
        if self.config.demo_mode:
            self._demo.power_on = False
            self._power_on = False
            self._last_power_off_ts = time.monotonic()
            self._record_command("power", "off (demo)")
            await self._emit("tv_status", self.get_status())
            return {"ok": True, "action": "off", "demo": True}

        if not await self.is_power_on() and not self._ws.is_open:
            return {"ok": True, "action": "off", "already_off": True}

        res = await self.send_key(KEY_POWER)
        self._power_on = False
        self._last_power_off_ts = time.monotonic()
        self._connected = False
        await self._ws.close()
        await self._emit("tv_status", self.get_status())
        return {"ok": True, "action": "off", "key_result": res}

    async def power_toggle(self) -> dict[str, Any]:
        if await self.is_power_on():
            return await self.power_off()
        return await self.power_on()

    async def send_text(self, text: str, press_enter: bool = False) -> dict[str, Any]:
        """Type UTF-8 text into the currently focused input box on Samsung TV."""
        if not text:
            raise SamsungTVError("Text cannot be empty.")

        if self.config.demo_mode:
            self._demo.last_text = text
            self._record_command("text", text)
            await self._emit("tv_status", self.get_status())
            return {"ok": True, "text": text, "press_enter": press_enter, "demo": True}

        encoded = base64.b64encode(text.encode("utf-8")).decode("ascii")
        await self._send_payload(
            {
                "method": "ms.remote.control",
                "params": {
                    "Cmd": encoded,
                    "DataOfCmd": "base64",
                    "TypeOfRemote": "SendInputString",
                },
            }
        )
        if press_enter:
            await asyncio.sleep(0.15)
            await self.send_key("KEY_ENTER")

        self._record_command("text", text)
        await self._emit("tv_status", self.get_status())
        return {"ok": True, "text": text, "press_enter": press_enter}

    async def launch_app(
        self,
        app_id_or_name: str,
        meta_tag: str = "",
        action_type: str = "DEEP_LINK",
    ) -> dict[str, Any]:
        """Launch a Tizen app by ID or friendly English/Arabic name."""
        catalog_app = get_app_by_alias(app_id_or_name)
        app_id = catalog_app.id if catalog_app else app_id_or_name.strip()
        app_name = catalog_app.name if catalog_app else app_id
        resolved_action = (
            catalog_app.action_type if (catalog_app and not meta_tag and action_type == "DEEP_LINK") else action_type
        )
        if not app_id:
            raise SamsungTVError("App ID or name is required.")

        if self.config.demo_mode:
            self._demo.power_on = True
            self._demo.active_app = app_name
            self._demo.active_app_id = app_id
            if meta_tag:
                self._demo.last_url = meta_tag
            self._record_command("app", f"{app_name} ({meta_tag})" if meta_tag else app_name)
            await self._emit("tv_status", self.get_status())
            return {
                "ok": True,
                "app_id": app_id,
                "app_name": app_name,
                "meta_tag": meta_tag,
                "demo": True,
            }

        # Prefer WebSocket ed.apps.launch (supports deep-links and metaTag)
        try:
            await self._send_payload(
                {
                    "method": "ms.channel.emit",
                    "params": {
                        "event": "ed.apps.launch",
                        "to": "host",
                        "data": {
                            "appId": app_id,
                            "action_type": resolved_action,
                            "metaTag": meta_tag,
                        },
                    },
                }
            )
        except SamsungTVError:
            if meta_tag:
                raise
            # Fallback to Samsung REST POST /api/v2/applications/{app_id}
            ok = await asyncio.to_thread(self._rest_launch_app, app_id)
            if not ok:
                raise

        self._record_command("app", f"{app_name} ({meta_tag})" if meta_tag else app_name)
        await self._emit("tv_status", self.get_status())
        return {
            "ok": True,
            "app_id": app_id,
            "app_name": app_name,
            "meta_tag": meta_tag,
        }

    def _rest_launch_app(self, app_id: str) -> bool:
        url = f"http://{self.config.ip}:{self._rest_port}/api/v2/applications/{quote(app_id)}"
        req = urllib.request.Request(url, method="POST", data=b"")
        try:
            with urllib.request.urlopen(req, timeout=3.0) as resp:
                return 200 <= resp.status < 300
        except (urllib.error.URLError, TimeoutError, OSError):
            return False

    async def open_url(self, url: str) -> dict[str, Any]:
        """Cast a YouTube video to the YouTube app or open any URL in Samsung Internet."""
        cleaned = url.strip()
        if not cleaned:
            raise SamsungTVError("URL cannot be empty.")

        yt_id = extract_youtube_video_id(cleaned)
        if yt_id:
            if self.config.demo_mode:
                self._demo.last_url = f"https://www.youtube.com/watch?v={yt_id}"
            result = await self.launch_app(
                "111299001912",
                meta_tag=f"v={yt_id}",
                action_type="DEEP_LINK",
            )
            result["mode"] = "youtube_deep_link"
            result["video_id"] = yt_id
            return result

        if "://" not in cleaned:
            cleaned = f"http://{cleaned}"
        if self.config.demo_mode:
            self._demo.last_url = cleaned
        result = await self.launch_app(
            "org.tizen.browser",
            meta_tag=cleaned,
            action_type="NATIVE_LAUNCH",
        )
        result["mode"] = "samsung_browser"
        result["url"] = cleaned
        return result
