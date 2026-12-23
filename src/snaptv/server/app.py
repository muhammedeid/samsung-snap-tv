"""FastAPI backend, REST API, WebSocket hub, media manager, and HTML routes for SnapTV Studio."""

from __future__ import annotations

import asyncio
import json
import re
import time
from collections import deque
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

from fastapi import FastAPI, File, HTTPException, Query, UploadFile, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from snaptv import __version__
from snaptv.audio.detector import GestureEvent
from snaptv.audio.listener import AudioListenerService
from snaptv.automations.bedtime import BedtimeFadeManager
from snaptv.automations.meeting import MeetingGuardService, MicUsageProbe
from snaptv.automations.prayer import PrayerTimesService
from snaptv.automations.scenes import SceneRunner
from snaptv.automations.screentime import ScreenTimeTracker
from snaptv.config import (
    DATA_DIR,
    MEDIA_DIR,
    PROJECT_ROOT,
    WEB_DIR,
    AudioConfig,
    BedtimeConfig,
    ConfigStore,
    MeetingConfig,
    PrayerConfig,
    ScreenTimeConfig,
    TVConfig,
    get_lan_ip,
)
from snaptv.samsung.client import SamsungTVClient, SamsungTVError
from snaptv.samsung.discovery import discover_samsung_tvs
from snaptv.samsung.keys import SAMSUNG_APPS

from .qr import generate_qr_svg
from .seed_media import ensure_seed_photos

ALLOWED_MEDIA_EXTS = {".png", ".jpg", ".jpeg", ".webp", ".gif", ".mp4", ".webm"}
_SAFE_NAME_RE = re.compile(r"[^A-Za-z0-9_.\-]")


class EventHub:
    """Broadcasts live telemetry and notifications to connected browser WebSockets."""

    def __init__(self) -> None:
        self._clients: set[WebSocket] = set()
        self._lock = asyncio.Lock()
        self.logs: deque[dict[str, Any]] = deque(maxlen=60)

    async def connect(self, ws: WebSocket) -> None:
        await ws.accept()
        async with self._lock:
            self._clients.add(ws)

    async def disconnect(self, ws: WebSocket) -> None:
        async with self._lock:
            self._clients.discard(ws)

    async def broadcast(self, event_type: str, data: dict[str, Any]) -> None:
        if event_type in {"gesture", "notification", "command"}:
            self.logs.appendleft({"type": event_type, "data": data, "ts": time.time()})
        message = json.dumps({"type": event_type, "data": data}, ensure_ascii=False)
        async with self._lock:
            targets = list(self._clients)
        dead: list[WebSocket] = []
        for ws in targets:
            try:
                await ws.send_text(message)
            except Exception:
                dead.append(ws)
        if dead:
            async with self._lock:
                for ws in dead:
                    self._clients.discard(ws)


class AppState:
    """Holds all live services bound to a FastAPI app instance."""

    def __init__(
        self,
        config_path: Path | None = None,
        db_path: Path | None = None,
        media_dir: Path | None = None,
        demo_mode: bool | None = None,
        rest_port: int = 8001,
        meeting_probe: MicUsageProbe | None = None,
        port_override: int | None = None,
    ) -> None:
        self.store = ConfigStore(path=config_path or (DATA_DIR / "config.json"))
        if demo_mode is not None:
            self.store.config.tv.demo_mode = demo_mode
        if port_override is not None:
            self.store.config.server.port = port_override
        self.media_dir = media_dir or MEDIA_DIR
        self.hub = EventHub()

        self.tv = SamsungTVClient(
            config=self.store.config.tv,
            on_config_update=self._save_tv_cfg,
            on_event=self.hub.broadcast,
            rest_port=rest_port,
        )
        self.audio = AudioListenerService(
            config=self.store.config.audio,
            on_gesture=self._dispatch_gesture,
            on_event=self.hub.broadcast,
            on_config_update=self._save_audio_cfg,
        )
        self.bedtime = BedtimeFadeManager(
            config=self.store.config.bedtime,
            tv=self.tv,
            on_event=self.hub.broadcast,
            on_config_update=self._save_bedtime_cfg,
        )
        self.screentime = ScreenTimeTracker(
            config=self.store.config.screentime,
            tv=self.tv,
            db_path=db_path or (DATA_DIR / "screentime.db"),
            on_event=self.hub.broadcast,
            on_config_update=self._save_screentime_cfg,
        )
        self.prayer = PrayerTimesService(
            config=self.store.config.prayer,
            tv=self.tv,
            cache_path=(db_path.parent / "prayer_cache.json") if db_path else None,
            on_event=self.hub.broadcast,
            on_config_update=self._save_prayer_cfg,
        )
        self.meeting = MeetingGuardService(
            config=self.store.config.meeting,
            tv=self.tv,
            probe=meeting_probe,
            on_event=self.hub.broadcast,
            on_config_update=self._save_meeting_cfg,
        )
        self.scenes = SceneRunner(
            tv=self.tv,
            bedtime=self.bedtime,
            screentime=self.screentime,
            server_port=self.store.config.server.port,
        )

    def _save_tv_cfg(self, cfg: TVConfig) -> None:
        self.store.config.tv = cfg
        self.store.save()

    def _save_audio_cfg(self, cfg: AudioConfig) -> None:
        self.store.config.audio = cfg
        self.store.save()

    def _save_bedtime_cfg(self, cfg: BedtimeConfig) -> None:
        self.store.config.bedtime = cfg
        self.store.save()

    def _save_screentime_cfg(self, cfg: ScreenTimeConfig) -> None:
        self.store.config.screentime = cfg
        self.store.save()

    def _save_prayer_cfg(self, cfg: PrayerConfig) -> None:
        self.store.config.prayer = cfg
        self.store.save()

    def _save_meeting_cfg(self, cfg: MeetingConfig) -> None:
        self.store.config.meeting = cfg
        self.store.save()

    async def _dispatch_gesture(self, event: GestureEvent) -> None:
        action = event.action
        try:
            if action == "play_pause":
                await self.tv.play_pause()
            elif action == "power_toggle":
                await self.tv.power_toggle()
            elif action == "mute_toggle":
                await self.tv.volume_action("mute")
            elif action == "volume_up":
                await self.tv.volume_action("up", steps=2)
            elif action == "volume_down":
                await self.tv.volume_action("down", steps=2)
            elif action == "pause":
                await self.tv.pause()
            elif action == "play":
                await self.tv.play()
        except SamsungTVError as exc:
            await self.hub.broadcast(
                "notification",
                {
                    "level": "error",
                    "code": "gesture_tv_error",
                    "message_ar": f"تعذر تنفيذ أمر الشاشة: {exc}",
                    "message_en": str(exc),
                },
            )

    def lan_base_url(self) -> str:
        return f"http://{get_lan_ip()}:{self.store.config.server.port}"

    def full_status(self) -> dict[str, Any]:
        return {
            "version": __version__,
            "language": self.store.config.server.language,
            "lan_url": self.lan_base_url(),
            "remote_url": f"{self.lan_base_url()}/remote",
            "tv": self.tv.get_status(),
            "audio": self.audio.get_status(),
            "bedtime": self.bedtime.get_status(),
            "screentime": self.screentime.get_status(),
            "prayer": self.prayer.get_today_schedule(),
            "meeting": self.meeting.get_status(),
            "logs": list(self.hub.logs)[:20],
        }


# --- Request schemas ---


class ConnectRequest(BaseModel):
    ip: str = ""
    mac: str = ""
    name: str = ""
    model: str = ""
    port: int = 8002
    use_ssl: bool = True
    demo_mode: bool = False
    play_pause_mode: str = "smart_toggle"


class PowerRequest(BaseModel):
    action: str = "toggle"  # on | off | toggle


class KeyRequest(BaseModel):
    key: str
    times: int = 1


class MediaRequest(BaseModel):
    action: str  # play | pause | play_pause | stop | rewind | ff
    sync_paused: bool | None = None


class VolumeRequest(BaseModel):
    action: str  # up | down | mute
    steps: int = 1


class TextRequest(BaseModel):
    text: str
    press_enter: bool = False


class AppLaunchRequest(BaseModel):
    app: str
    meta_tag: str = ""


class OpenUrlRequest(BaseModel):
    url: str


class AudioStartRequest(BaseModel):
    device_index: int | None = None
    source: str = "auto"


class SimulateSnapRequest(BaseModel):
    count: int = 1


class CalibrateStartRequest(BaseModel):
    phase: str  # ambient | speech | snaps


class BedtimeStartRequest(BaseModel):
    steps: int | None = None
    interval_seconds: float | None = None
    power_off_after: bool | None = None


class ExtendRequest(BaseModel):
    minutes: int = 30


class MeetingToggleRequest(BaseModel):
    active: bool


class LanguageRequest(BaseModel):
    language: str


def _safe_html(filename: str) -> HTMLResponse:
    path = WEB_DIR / filename
    if not path.exists():
        raise HTTPException(status_code=404, detail=f"Missing UI template: {filename}")
    return HTMLResponse(path.read_text(encoding="utf-8"))


def create_app(
    config_path: Path | None = None,
    db_path: Path | None = None,
    media_dir: Path | None = None,
    demo_mode: bool | None = None,
    rest_port: int = 8001,
    meeting_probe: MicUsageProbe | None = None,
    port_override: int | None = None,
    start_background_tasks: bool = True,
) -> FastAPI:
    state = AppState(
        config_path=config_path,
        db_path=db_path,
        media_dir=media_dir,
        demo_mode=demo_mode,
        rest_port=rest_port,
        meeting_probe=meeting_probe,
        port_override=port_override,
    )

    @asynccontextmanager
    async def lifespan(_app: FastAPI):
        ensure_seed_photos(state.media_dir)
        if start_background_tasks:
            await state.tv.start()
            await state.bedtime.start()
            await state.screentime.start()
            await state.prayer.start()
            await state.meeting.start()
        try:
            yield
        finally:
            await state.audio.stop()
            await state.meeting.stop()
            await state.prayer.stop()
            await state.screentime.stop()
            await state.bedtime.stop()
            await state.tv.stop()

    app = FastAPI(title="SnapTV Studio", version=__version__, lifespan=lifespan)
    app.state.snaptv = state
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=False,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    static_dir = WEB_DIR / "static"
    if static_dir.exists():
        app.mount("/static", StaticFiles(directory=str(static_dir)), name="static")

    # --- HTML Pages ---

    @app.get("/", response_class=HTMLResponse)
    async def page_studio() -> HTMLResponse:
        return _safe_html("studio.html")

    @app.get("/remote", response_class=HTMLResponse)
    async def page_remote() -> HTMLResponse:
        return _safe_html("remote.html")

    @app.get("/tv/prayer", response_class=HTMLResponse)
    async def page_tv_prayer() -> HTMLResponse:
        return _safe_html("tv_prayer.html")

    @app.get("/tv/slideshow", response_class=HTMLResponse)
    async def page_tv_slideshow() -> HTMLResponse:
        return _safe_html("tv_slideshow.html")

    @app.get("/tv/ambient", response_class=HTMLResponse)
    async def page_tv_ambient() -> HTMLResponse:
        return _safe_html("tv_ambient.html")

    # --- General Status & Language ---

    @app.get("/api/status")
    async def api_status() -> dict[str, Any]:
        return state.full_status()

    @app.put("/api/config/language")
    async def api_set_language(req: LanguageRequest) -> dict[str, Any]:
        lang = "en" if req.language.lower().startswith("en") else "ar"
        state.store.config.server.language = lang  # type: ignore[assignment]
        state.store.save()
        return {"ok": True, "language": lang}

    # --- Samsung TV Control ---

    @app.post("/api/tv/discover")
    async def api_tv_discover(subnet_scan: bool = Query(default=True)) -> dict[str, Any]:
        tvs = await discover_samsung_tvs(timeout=2.2, subnet_scan=subnet_scan)
        return {"ok": True, "devices": [t.to_dict() for t in tvs]}

    @app.post("/api/tv/connect")
    async def api_tv_connect(req: ConnectRequest) -> dict[str, Any]:
        cfg = state.store.config.tv
        cfg.demo_mode = bool(req.demo_mode)
        if req.ip:
            cfg.ip = req.ip.strip()
        if req.mac:
            cfg.mac = req.mac.strip()
        if req.name:
            cfg.name = req.name.strip()
        if req.model:
            cfg.model = req.model.strip()
        cfg.port = int(req.port)
        cfg.use_ssl = bool(req.use_ssl)
        if req.play_pause_mode in {"smart_toggle", "key_play_back"}:
            cfg.play_pause_mode = req.play_pause_mode  # type: ignore[assignment]
        state.store.save()
        try:
            status = await state.tv.connect(timeout=12.0)
            return {"ok": True, "tv": status}
        except SamsungTVError as exc:
            raise HTTPException(status_code=502, detail=str(exc)) from exc

    @app.post("/api/tv/disconnect")
    async def api_tv_disconnect() -> dict[str, Any]:
        state.store.config.tv.demo_mode = False
        state.store.save()
        await state.tv.disconnect()
        return {"ok": True, "tv": state.tv.get_status()}

    @app.post("/api/tv/power")
    async def api_tv_power(req: PowerRequest) -> dict[str, Any]:
        act = req.action.strip().lower()
        try:
            if act == "on":
                res = await state.tv.power_on()
            elif act == "off":
                res = await state.tv.power_off()
            else:
                res = await state.tv.power_toggle()
            return {"ok": True, "result": res, "tv": state.tv.get_status()}
        except SamsungTVError as exc:
            raise HTTPException(status_code=502, detail=str(exc)) from exc

    @app.post("/api/tv/key")
    async def api_tv_key(req: KeyRequest) -> dict[str, Any]:
        try:
            res = await state.tv.send_key(req.key, times=req.times)
            return {"ok": True, "result": res, "tv": state.tv.get_status()}
        except SamsungTVError as exc:
            raise HTTPException(status_code=502, detail=str(exc)) from exc

    @app.post("/api/tv/media")
    async def api_tv_media(req: MediaRequest) -> dict[str, Any]:
        if req.sync_paused is not None:
            state.tv.sync_playback_state(req.sync_paused)
        try:
            res = await state.tv.media_action(req.action)
            return {"ok": True, "result": res, "tv": state.tv.get_status()}
        except SamsungTVError as exc:
            raise HTTPException(status_code=502, detail=str(exc)) from exc

    @app.post("/api/tv/volume")
    async def api_tv_volume(req: VolumeRequest) -> dict[str, Any]:
        try:
            res = await state.tv.volume_action(req.action, steps=req.steps)
            return {"ok": True, "result": res, "tv": state.tv.get_status()}
        except SamsungTVError as exc:
            raise HTTPException(status_code=502, detail=str(exc)) from exc

    @app.post("/api/tv/text")
    async def api_tv_text(req: TextRequest) -> dict[str, Any]:
        try:
            res = await state.tv.send_text(req.text, press_enter=req.press_enter)
            return {"ok": True, "result": res, "tv": state.tv.get_status()}
        except SamsungTVError as exc:
            raise HTTPException(status_code=502, detail=str(exc)) from exc

    @app.get("/api/tv/apps")
    async def api_tv_apps() -> dict[str, Any]:
        return {"ok": True, "apps": [a.to_dict() for a in SAMSUNG_APPS]}

    @app.post("/api/tv/app")
    async def api_tv_app(req: AppLaunchRequest) -> dict[str, Any]:
        try:
            res = await state.tv.launch_app(req.app, meta_tag=req.meta_tag)
            return {"ok": True, "result": res, "tv": state.tv.get_status()}
        except SamsungTVError as exc:
            raise HTTPException(status_code=502, detail=str(exc)) from exc

    @app.post("/api/tv/open-url")
    async def api_tv_open_url(req: OpenUrlRequest) -> dict[str, Any]:
        try:
            res = await state.tv.open_url(req.url)
            return {"ok": True, "result": res, "tv": state.tv.get_status()}
        except SamsungTVError as exc:
            raise HTTPException(status_code=502, detail=str(exc)) from exc

    # --- Acoustic Listener & Calibration ---

    @app.get("/api/audio/devices")
    async def api_audio_devices() -> dict[str, Any]:
        return {"ok": True, "devices": state.audio.list_devices()}

    @app.post("/api/audio/start")
    async def api_audio_start(req: AudioStartRequest) -> dict[str, Any]:
        return {"ok": True, "audio": await state.audio.start(req.device_index, req.source)}

    @app.post("/api/audio/stop")
    async def api_audio_stop() -> dict[str, Any]:
        return {"ok": True, "audio": await state.audio.stop()}

    @app.post("/api/audio/simulate")
    async def api_audio_simulate(req: SimulateSnapRequest) -> dict[str, Any]:
        ev = await state.audio.simulate_snaps(req.count)
        return {"ok": True, "event": ev, "tv": state.tv.get_status()}

    @app.post("/api/audio/calibrate/start")
    async def api_calibrate_start(req: CalibrateStartRequest) -> dict[str, Any]:
        try:
            status = state.audio.start_calibration_phase(req.phase)
            return {"ok": True, "session": status}
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.post("/api/audio/calibrate/finish")
    async def api_calibrate_finish() -> dict[str, Any]:
        profile, report = state.audio.finish_calibration()
        return {"ok": True, "calibration": profile.model_dump(mode="json"), "report": report}

    @app.put("/api/audio/settings")
    async def api_audio_settings(cfg: AudioConfig) -> dict[str, Any]:
        state.audio.update_config(cfg)
        return {"ok": True, "audio": state.audio.get_status()}

    # --- Automations ---

    @app.get("/api/automations/bedtime")
    async def api_bedtime_get() -> dict[str, Any]:
        return state.bedtime.get_status()

    @app.put("/api/automations/bedtime")
    async def api_bedtime_put(cfg: BedtimeConfig) -> dict[str, Any]:
        return {"ok": True, "bedtime": state.bedtime.update_config(cfg)}

    @app.post("/api/automations/bedtime/start")
    async def api_bedtime_start(req: BedtimeStartRequest) -> dict[str, Any]:
        st = await state.bedtime.start_fade(
            steps=req.steps,
            interval_seconds=req.interval_seconds,
            power_off_after=req.power_off_after,
        )
        return {"ok": True, "bedtime": st}

    @app.post("/api/automations/bedtime/cancel")
    async def api_bedtime_cancel() -> dict[str, Any]:
        return {"ok": True, "bedtime": await state.bedtime.cancel_fade()}

    @app.get("/api/automations/screentime")
    async def api_screentime_get() -> dict[str, Any]:
        return state.screentime.get_status()

    @app.put("/api/automations/screentime")
    async def api_screentime_put(cfg: ScreenTimeConfig) -> dict[str, Any]:
        return {"ok": True, "screentime": state.screentime.update_config(cfg)}

    @app.post("/api/automations/screentime/extend")
    async def api_screentime_extend(req: ExtendRequest) -> dict[str, Any]:
        return {"ok": True, "screentime": state.screentime.extend_today(req.minutes)}

    @app.post("/api/automations/screentime/reset")
    async def api_screentime_reset() -> dict[str, Any]:
        return {"ok": True, "screentime": state.screentime.reset_today()}

    @app.get("/api/automations/prayer")
    async def api_prayer_get() -> dict[str, Any]:
        return state.prayer.get_today_schedule()

    @app.put("/api/automations/prayer")
    async def api_prayer_put(cfg: PrayerConfig) -> dict[str, Any]:
        return {"ok": True, "prayer": state.prayer.update_config(cfg)}

    @app.post("/api/automations/prayer/refresh")
    async def api_prayer_refresh() -> dict[str, Any]:
        return {"ok": True, "prayer": await state.prayer.refresh_from_aladhan()}

    @app.get("/api/automations/meeting")
    async def api_meeting_get() -> dict[str, Any]:
        return state.meeting.get_status()

    @app.put("/api/automations/meeting")
    async def api_meeting_put(cfg: MeetingConfig) -> dict[str, Any]:
        return {"ok": True, "meeting": state.meeting.update_config(cfg)}

    @app.post("/api/automations/meeting/toggle")
    async def api_meeting_toggle(req: MeetingToggleRequest) -> dict[str, Any]:
        return {"ok": True, "meeting": await state.meeting.set_manual_meeting(req.active)}

    # --- Scenes ---

    @app.get("/api/scenes")
    async def api_scenes_list() -> dict[str, Any]:
        return {"ok": True, "scenes": state.scenes.list_scenes()}

    @app.post("/api/scenes/{scene_id}/run")
    async def api_scene_run(scene_id: str) -> dict[str, Any]:
        try:
            res = await state.scenes.run(scene_id)
            return res
        except ValueError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except SamsungTVError as exc:
            raise HTTPException(status_code=502, detail=str(exc)) from exc

    # --- Media / Slideshow Photos ---

    @app.get("/api/media/photos")
    async def api_photos_list() -> dict[str, Any]:
        state.media_dir.mkdir(parents=True, exist_ok=True)
        files = sorted(
            [
                {
                    "name": p.name,
                    "url": f"/media/photos/{p.name}",
                    "kind": "video" if p.suffix.lower() in {".mp4", ".webm"} else "image",
                    "size": p.stat().st_size,
                }
                for p in state.media_dir.iterdir()
                if p.is_file() and p.suffix.lower() in ALLOWED_MEDIA_EXTS
            ],
            key=lambda x: x["name"],
        )
        return {"ok": True, "items": files}

    @app.post("/api/media/photos/upload")
    async def api_photos_upload(file: UploadFile = File(...)) -> dict[str, Any]:
        original = Path(file.filename or "photo.jpg").name
        ext = Path(original).suffix.lower()
        if ext not in ALLOWED_MEDIA_EXTS:
            raise HTTPException(status_code=400, detail=f"Unsupported media type: {ext}")
        stem = _SAFE_NAME_RE.sub("_", Path(original).stem).strip("._") or "photo"
        filename = f"{int(time.time())}_{stem}{ext}"
        dest = (state.media_dir / filename).resolve()
        if state.media_dir.resolve() not in dest.parents:
            raise HTTPException(status_code=400, detail="Invalid filename")
        state.media_dir.mkdir(parents=True, exist_ok=True)
        content = await file.read()
        if len(content) > 25 * 1024 * 1024:
            raise HTTPException(status_code=413, detail="File too large (max 25 MB)")
        dest.write_bytes(content)
        return {
            "ok": True,
            "item": {
                "name": filename,
                "url": f"/media/photos/{filename}",
                "kind": "video" if ext in {".mp4", ".webm"} else "image",
                "size": len(content),
            },
        }

    @app.delete("/api/media/photos/{filename}")
    async def api_photos_delete(filename: str) -> dict[str, Any]:
        target = (state.media_dir / Path(filename).name).resolve()
        if state.media_dir.resolve() not in target.parents or not target.exists():
            raise HTTPException(status_code=404, detail="Media item not found")
        target.unlink()
        return {"ok": True, "deleted": filename}

    @app.get("/media/photos/{filename}")
    async def serve_photo(filename: str) -> FileResponse:
        target = (state.media_dir / Path(filename).name).resolve()
        if state.media_dir.resolve() not in target.parents or not target.exists():
            raise HTTPException(status_code=404, detail="Media item not found")
        return FileResponse(str(target))

    # --- QR Code & MCP Config Snippets ---

    @app.get("/api/qr")
    async def api_qr(path: str = Query(default="/remote")) -> JSONResponse:
        clean_path = path if path.startswith("/") else f"/{path}"
        url = f"{state.lan_base_url()}{clean_path}"
        svg = generate_qr_svg(url)
        return JSONResponse({"ok": True, "url": url, "svg": svg})

    @app.get("/api/qr.svg")
    async def api_qr_svg(path: str = Query(default="/remote")) -> Response:
        clean_path = path if path.startswith("/") else f"/{path}"
        url = f"{state.lan_base_url()}{clean_path}"
        svg = generate_qr_svg(url)
        return Response(content=svg, media_type="image/svg+xml")

    @app.get("/api/mcp-config")
    async def api_mcp_config() -> dict[str, Any]:
        bat_path = str(PROJECT_ROOT / "run_mcp.bat")
        claude_desktop = {
            "mcpServers": {
                "samsung-snaptv": {
                    "command": bat_path,
                    "args": [],
                }
            }
        }
        claude_code_cmd = f'claude mcp add samsung-snaptv -- "{bat_path}"'
        return {
            "ok": True,
            "run_mcp_bat": bat_path,
            "api_url": f"http://127.0.0.1:{state.store.config.server.port}",
            "claude_desktop_config": claude_desktop,
            "claude_code_command": claude_code_cmd,
        }

    # --- WebSockets ---

    @app.websocket("/ws/events")
    async def ws_events(ws: WebSocket) -> None:
        await state.hub.connect(ws)
        try:
            await ws.send_text(
                json.dumps({"type": "snapshot", "data": state.full_status()}, ensure_ascii=False)
            )
            while True:
                await ws.receive_text()
        except (WebSocketDisconnect, Exception):
            pass
        finally:
            await state.hub.disconnect(ws)

    @app.websocket("/ws/mic")
    async def ws_mic(ws: WebSocket) -> None:
        await ws.accept()
        try:
            while True:
                data = await ws.receive_bytes()
                await state.audio.ingest_pcm16(data)
        except (WebSocketDisconnect, Exception):
            pass

    return app
