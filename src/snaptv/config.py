"""Persistent configuration models and LAN utilities for SnapTV Studio."""

from __future__ import annotations

import json
import os
import socket
import tempfile
import threading
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, Field

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = PROJECT_ROOT / "data"
MEDIA_DIR = PROJECT_ROOT / "media" / "photos"
WEB_DIR = PROJECT_ROOT / "web"

DEFAULT_PRAYERS = ["Fajr", "Dhuhr", "Asr", "Maghrib", "Isha"]


def get_lan_ip() -> str:
    """Return this machine's primary LAN IPv4 address without sending packets."""
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
            sock.settimeout(0.5)
            sock.connect(("8.8.8.8", 80))
            ip = sock.getsockname()[0]
            if ip and not ip.startswith("127."):
                return ip
    except OSError:
        pass
    try:
        ip = socket.gethostbyname(socket.gethostname())
        if ip and not ip.startswith("127."):
            return ip
    except OSError:
        pass
    return "127.0.0.1"


class TVConfig(BaseModel):
    """Samsung Smart TV connection settings."""

    ip: str = ""
    mac: str = ""
    name: str = "Samsung TV"
    model: str = ""
    port: int = 8002
    use_ssl: bool = True
    token: str = ""
    play_pause_mode: Literal["smart_toggle", "key_play_back"] = "smart_toggle"
    demo_mode: bool = False
    remote_name: str = "SnapTV Studio"


class ServerConfig(BaseModel):
    """Local HTTP/WebSocket server settings."""

    host: str = "0.0.0.0"
    port: int = 8765
    language: Literal["ar", "en"] = "ar"


class CalibrationConfig(BaseModel):
    """Acoustic snap detector thresholds tuned via 3-step calibration."""

    noise_floor: float = 0.004
    min_rms: float = 0.045
    onset_ratio: float = 4.2
    min_crest: float = 2.8
    min_high_low_ratio: float = 1.35
    max_sustain_frames: int = 3
    calibrated: bool = False


class AudioConfig(BaseModel):
    """Acoustic listener & multi-snap gesture settings."""

    enabled: bool = False
    device_index: int | None = None
    gesture_map: dict[str, str] = Field(
        default_factory=lambda: {
            "1": "play_pause",
            "2": "power_toggle",
            "3": "mute_toggle",
        }
    )
    snap_window_ms: int = 650
    min_gap_ms: int = 140
    cooldown_ms: int = 700
    calibration: CalibrationConfig = Field(default_factory=CalibrationConfig)


class BedtimeConfig(BaseModel):
    """Gradual volume fade + auto power-off schedule."""

    enabled: bool = False
    start_time: str = "23:00"
    steps: int = 10
    interval_seconds: float = 60.0
    power_off_after: bool = True


class ScreenTimeConfig(BaseModel):
    """Daily TV viewing budget tracker."""

    enabled: bool = False
    daily_limit_minutes: int = 120
    warn_before_minutes: int = 5
    auto_power_off: bool = True


class PrayerConfig(BaseModel):
    """Cairo prayer times & Azan/Iftar automation settings."""

    enabled: bool = True
    city: str = "Cairo"
    country: str = "Egypt"
    latitude: float = 30.0444
    longitude: float = 31.2357
    method: int = 5
    auto_mute_on_azan: bool = True
    action: Literal["mute", "pause"] = "mute"
    restore_after_minutes: int = 4
    prayers_to_mute: list[str] = Field(default_factory=lambda: list(DEFAULT_PRAYERS))
    cannon_on_maghrib: bool = True


class MeetingConfig(BaseModel):
    """Auto-mute/pause TV when Windows microphone is active in a meeting app."""

    enabled: bool = True
    action: Literal["mute", "pause"] = "mute"
    auto_restore: bool = True
    poll_interval_seconds: int = 3
    ignored_processes: list[str] = Field(
        default_factory=lambda: ["python", "pythonw", "snaptv", "snap_tv"]
    )


class AppConfig(BaseModel):
    """Top-level SnapTV configuration persisted to data/config.json."""

    tv: TVConfig = Field(default_factory=TVConfig)
    server: ServerConfig = Field(default_factory=ServerConfig)
    audio: AudioConfig = Field(default_factory=AudioConfig)
    bedtime: BedtimeConfig = Field(default_factory=BedtimeConfig)
    screentime: ScreenTimeConfig = Field(default_factory=ScreenTimeConfig)
    prayer: PrayerConfig = Field(default_factory=PrayerConfig)
    meeting: MeetingConfig = Field(default_factory=MeetingConfig)


class ConfigStore:
    """Thread-safe atomic JSON configuration loader/saver."""

    def __init__(self, path: Path | None = None) -> None:
        self.path = path or (DATA_DIR / "config.json")
        self._lock = threading.RLock()
        self.config = self.load()

    def load(self) -> AppConfig:
        with self._lock:
            if not self.path.exists():
                return AppConfig()
            try:
                raw = json.loads(self.path.read_text(encoding="utf-8"))
                return AppConfig.model_validate(raw)
            except (OSError, ValueError, TypeError):
                return AppConfig()

    def save(self, config: AppConfig | None = None) -> AppConfig:
        with self._lock:
            if config is not None:
                self.config = config
            self.path.parent.mkdir(parents=True, exist_ok=True)
            payload = json.dumps(
                self.config.model_dump(mode="json"),
                ensure_ascii=False,
                indent=2,
            )
            fd, tmp_name = tempfile.mkstemp(
                prefix="config_",
                suffix=".tmp",
                dir=str(self.path.parent),
            )
            try:
                with os.fdopen(fd, "w", encoding="utf-8") as fh:
                    fh.write(payload)
                os.replace(tmp_name, self.path)
            except Exception:
                if os.path.exists(tmp_name):
                    os.unlink(tmp_name)
                raise
            return self.config
