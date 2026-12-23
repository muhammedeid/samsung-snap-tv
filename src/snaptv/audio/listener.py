"""Audio listener service supporting sounddevice mic, browser mic PCM stream, and simulation."""

from __future__ import annotations

import asyncio
import time
from collections import deque
from collections.abc import Awaitable, Callable, Sequence
from typing import Any

from snaptv.config import AudioConfig, CalibrationConfig

try:
    import sounddevice as sd

    HAS_SOUNDDEVICE = True
except Exception:  # pragma: no cover - sounddevice unavailable in headless VM
    sd = None
    HAS_SOUNDDEVICE = False

from .detector import CalibrationSession, GestureEvent, SnapGestureDetector
from .dsp import BLOCK_SIZE, SAMPLE_RATE, FrameFeatures, analyze_frame, pcm16_bytes_to_floats


class AudioListenerService:
    """Manages microphone listening, live telemetry, calibration, and gesture callbacks."""

    def __init__(
        self,
        config: AudioConfig,
        on_gesture: Callable[[GestureEvent], Awaitable[None]] | None = None,
        on_event: Callable[[str, dict[str, Any]], Awaitable[None]] | None = None,
        on_config_update: Callable[[AudioConfig], None] | None = None,
    ) -> None:
        self.config = config
        self._on_gesture = on_gesture
        self._on_event = on_event
        self._on_config_update = on_config_update
        self.detector = SnapGestureDetector(config)
        self.calibration = CalibrationSession()
        self._running = False
        self._source = "stopped"  # stopped | native | browser
        self._stream: Any = None
        self._loop: asyncio.AbstractEventLoop | None = None
        self._last_meter_emit = 0.0
        self._last_features = FrameFeatures(0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, -96.0)
        self._recent_gestures: deque[dict[str, Any]] = deque(maxlen=25)
        self._flush_task: asyncio.Task[None] | None = None
        self._last_error = ""

    def list_devices(self) -> list[dict[str, Any]]:
        """List available microphone input devices (native + browser fallback)."""
        devices: list[dict[str, Any]] = []
        if HAS_SOUNDDEVICE and sd is not None:
            try:
                default_in = sd.default.device[0] if isinstance(sd.default.device, (list, tuple)) else None
                for idx, dev in enumerate(sd.query_devices()):
                    if int(dev.get("max_input_channels", 0)) > 0:
                        devices.append(
                            {
                                "index": idx,
                                "name": str(dev.get("name", f"Microphone {idx}")),
                                "default": idx == default_in,
                                "source": "native",
                            }
                        )
            except Exception as exc:
                self._last_error = str(exc)

        devices.append(
            {
                "index": -1,
                "name": "Browser Microphone (Edge / Chrome)",
                "default": len(devices) == 0,
                "source": "browser",
            }
        )
        return devices

    def get_status(self) -> dict[str, Any]:
        return {
            "running": self._running,
            "source": self._source,
            "native_audio_available": HAS_SOUNDDEVICE,
            "device_index": self.config.device_index,
            "noise_floor": round(self.detector.noise_floor, 5),
            "last_features": {
                k: round(v, 4) for k, v in self._last_features.to_dict().items()
            },
            "gesture_map": dict(self.config.gesture_map),
            "snap_window_ms": self.config.snap_window_ms,
            "min_gap_ms": self.config.min_gap_ms,
            "cooldown_ms": self.config.cooldown_ms,
            "calibration": self.config.calibration.model_dump(mode="json"),
            "calibration_session": self.calibration.status(),
            "recent_gestures": list(self._recent_gestures),
            "last_error": self._last_error,
        }

    def update_config(self, config: AudioConfig) -> None:
        self.config = config
        self.detector.update_config(config)
        if self._on_config_update is not None:
            self._on_config_update(self.config)

    async def start(self, device_index: int | None = None, source: str = "auto") -> dict[str, Any]:
        self._loop = asyncio.get_running_loop()
        if device_index is not None:
            self.config.device_index = device_index
        self._last_error = ""
        self.detector.reset()

        want_browser = source == "browser" or self.config.device_index == -1
        if not want_browser and HAS_SOUNDDEVICE and sd is not None:
            try:
                await self.stop()
                dev_arg = None if self.config.device_index in (None, -1) else self.config.device_index

                def _callback(indata: Any, frames: int, time_info: Any, status: Any) -> None:
                    if self._loop is None or not self._running:
                        return
                    samples = [float(x[0]) for x in indata]
                    ts = time.monotonic()
                    self._loop.call_soon_threadsafe(
                        lambda s=samples, t=ts: asyncio.create_task(self.ingest_samples(s, t))
                    )

                self._stream = sd.InputStream(
                    samplerate=SAMPLE_RATE,
                    channels=1,
                    blocksize=BLOCK_SIZE,
                    dtype="float32",
                    device=dev_arg,
                    callback=_callback,
                )
                self._stream.start()
                self._running = True
                self._source = "native"
                self.config.enabled = True
                self._ensure_flush_loop()
                await self._emit_status()
                return self.get_status()
            except Exception as exc:
                self._last_error = f"Native mic failed ({exc}); switch to Browser Mic or Simulator."
                self._stream = None

        # Browser mic mode (client streams Int16 PCM frames via /ws/mic)
        self._running = True
        self._source = "browser"
        self.config.enabled = True
        self._ensure_flush_loop()
        await self._emit_status()
        return self.get_status()

    async def stop(self) -> dict[str, Any]:
        self._running = False
        self._source = "stopped"
        self.config.enabled = False
        if self._stream is not None:
            try:
                self._stream.stop()
                self._stream.close()
            except Exception:
                pass
            self._stream = None
        if self._flush_task is not None:
            self._flush_task.cancel()
            try:
                await self._flush_task
            except (asyncio.CancelledError, Exception):
                pass
            self._flush_task = None
        self.detector.reset()
        await self._emit_status()
        return self.get_status()

    def _ensure_flush_loop(self) -> None:
        if self._flush_task is None or self._flush_task.done():
            self._flush_task = asyncio.create_task(self._flush_loop())

    async def _flush_loop(self) -> None:
        while self._running:
            await asyncio.sleep(0.08)
            event = self.detector.flush(time.monotonic())
            if event is not None:
                await self._handle_gesture(event)

    async def ingest_pcm16(self, pcm_bytes: bytes) -> GestureEvent | None:
        """Process raw Int16 mono 16kHz PCM audio streamed from the browser."""
        samples = pcm16_bytes_to_floats(pcm_bytes)
        if not samples:
            return None
        return await self.ingest_samples(samples, time.monotonic())

    async def ingest_samples(
        self, samples: Sequence[float], timestamp: float | None = None
    ) -> GestureEvent | None:
        ts = timestamp if timestamp is not None else time.monotonic()
        features = analyze_frame(samples, SAMPLE_RATE)
        self._last_features = features

        if self.calibration.phase is not None:
            self.calibration.add_frame(features)

        # Throttled live meter push (~16 Hz max)
        if self._on_event is not None and (ts - self._last_meter_emit) >= 0.06:
            self._last_meter_emit = ts
            try:
                await self._on_event(
                    "audio_meter",
                    {
                        "db": round(features.db, 1),
                        "rms": round(features.rms, 4),
                        "crest": round(features.crest_factor, 2),
                        "ratio": round(features.high_low_ratio, 2),
                        "noise_floor": round(self.detector.noise_floor, 5),
                        "calibration_phase": self.calibration.phase,
                    },
                )
            except Exception:
                pass

        if not self._running and self.calibration.phase is None:
            return None
        if self.calibration.phase is not None:
            # Don't accidentally trigger the TV while calibrating!
            return None

        event = self.detector.process_frame(features, ts)
        if event is not None:
            await self._handle_gesture(event)
        return event

    async def simulate_snaps(self, count: int) -> dict[str, Any]:
        """Trigger a simulated 1-, 2-, or 3-snap gesture end-to-end."""
        snap_count = max(1, min(3, int(count)))
        action = self.config.gesture_map.get(str(snap_count), "play_pause")
        event = GestureEvent(
            snap_count=snap_count,
            action=action,
            confidence=0.98,
            timestamp=time.time(),
            features={"rms": 0.24, "crest_factor": 4.9, "high_low_ratio": 3.4, "db": -12.4},
        )
        await self._handle_gesture(event)
        return event.to_dict()

    def start_calibration_phase(self, phase: str) -> dict[str, Any]:
        self.calibration.start_phase(phase)
        return self.calibration.status()

    def finish_calibration(self) -> tuple[CalibrationConfig, dict[str, Any]]:
        self.calibration.stop_phase()
        profile, report = self.calibration.compute_profile(self.config.calibration)
        self.config.calibration = profile
        self.detector.update_config(self.config)
        if self._on_config_update is not None:
            self._on_config_update(self.config)
        return profile, report

    async def _handle_gesture(self, event: GestureEvent) -> None:
        entry = event.to_dict()
        self._recent_gestures.appendleft(entry)
        if self._on_event is not None:
            try:
                await self._on_event("gesture", entry)
            except Exception:
                pass
        if self._on_gesture is not None:
            try:
                await self._on_gesture(event)
            except Exception:
                pass

    async def _emit_status(self) -> None:
        if self._on_event is not None:
            try:
                await self._on_event("audio_status", self.get_status())
            except Exception:
                pass
