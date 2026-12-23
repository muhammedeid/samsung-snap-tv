"""Meeting Guard — auto-mute/pause TV when Windows microphone is in use by calls/meetings."""

from __future__ import annotations

import asyncio
import sys
from collections.abc import Awaitable, Callable
from typing import Any, Protocol

from snaptv.config import MeetingConfig
from snaptv.samsung.client import SamsungTVClient, SamsungTVError

CONSENT_MIC_PATH = r"Software\Microsoft\Windows\CurrentVersion\CapabilityAccessManager\ConsentStore\microphone"


class MicUsageProbe(Protocol):
    """Returns list of active external app names currently capturing the microphone."""

    def active_apps(self, ignored: list[str]) -> list[str]: ...


class WindowsRegistryMicProbe:
    """Checks Windows ConsentStore registry keys for active Zoom/Teams/Meet/etc. mic usage."""

    def active_apps(self, ignored: list[str]) -> list[str]:
        if sys.platform != "win32":
            return []
        try:
            import winreg  # type: ignore[import-not-found]
        except ImportError:
            return []

        ignored_lower = {p.lower() for p in ignored}
        found: list[str] = []

        def _scan_subkey(base_path: str) -> None:
            try:
                with winreg.OpenKey(winreg.HKEY_CURRENT_USER, base_path) as parent:
                    idx = 0
                    while True:
                        try:
                            name = winreg.EnumKey(parent, idx)
                            idx += 1
                        except OSError:
                            break
                        if name.lower() == "nonpackaged":
                            continue
                        try:
                            with winreg.OpenKey(parent, name) as child:
                                start, _ = winreg.QueryValueEx(child, "LastUsedTimeStart")
                                stop, _ = winreg.QueryValueEx(child, "LastUsedTimeStop")
                                if int(start) > 0 and int(stop) == 0:
                                    label = name.replace("#", "\\").split("\\")[-1]
                                    stem = label.lower().removesuffix(".exe")
                                    if stem not in ignored_lower and not any(
                                        ig in label.lower() for ig in ignored_lower
                                    ):
                                        found.append(label)
                        except OSError:
                            continue
            except OSError:
                return

        _scan_subkey(CONSENT_MIC_PATH)
        _scan_subkey(f"{CONSENT_MIC_PATH}\\NonPackaged")
        return found


class MeetingGuardService:
    """Monitors active laptop calls (via Windows registry probe or manual override)."""

    def __init__(
        self,
        config: MeetingConfig,
        tv: SamsungTVClient,
        probe: MicUsageProbe | None = None,
        on_event: Callable[[str, dict[str, Any]], Awaitable[None]] | None = None,
        on_config_update: Callable[[MeetingConfig], None] | None = None,
    ) -> None:
        self.config = config
        self.tv = tv
        self._probe: MicUsageProbe = probe or WindowsRegistryMicProbe()
        self._on_event = on_event
        self._on_config_update = on_config_update
        self._task: asyncio.Task[None] | None = None
        self._stopping = False
        self._manual_meeting = False
        self._active_apps: list[str] = []
        self._in_meeting = False
        self._did_suppress_tv = False
        self._suppressed_action = ""

    def get_status(self) -> dict[str, Any]:
        return {
            **self.config.model_dump(mode="json"),
            "platform_supported": sys.platform == "win32",
            "in_meeting": self._in_meeting,
            "manual_meeting": self._manual_meeting,
            "active_apps": list(self._active_apps),
            "suppressed_tv": self._did_suppress_tv,
        }

    def update_config(self, config: MeetingConfig) -> dict[str, Any]:
        self.config = config
        if self._on_config_update is not None:
            self._on_config_update(self.config)
        return self.get_status()

    async def _emit(self, event_type: str, data: dict[str, Any]) -> None:
        if self._on_event is not None:
            try:
                await self._on_event(event_type, data)
            except Exception:
                pass

    async def check_once(self) -> dict[str, Any]:
        if not self.config.enabled:
            self._active_apps = []
            if self._in_meeting and not self._manual_meeting:
                await self._exit_meeting()
            return self.get_status()

        apps = await asyncio.to_thread(self._probe.active_apps, self.config.ignored_processes)
        # Filter ignored names defensively even for custom probes
        ignored_lower = {p.lower() for p in self.config.ignored_processes}
        apps = [
            a
            for a in apps
            if a.lower().removesuffix(".exe") not in ignored_lower
            and not any(ig in a.lower() for ig in ignored_lower)
        ]
        self._active_apps = apps
        detected = bool(apps) or self._manual_meeting

        if detected and not self._in_meeting:
            await self._enter_meeting()
        elif not detected and self._in_meeting:
            await self._exit_meeting()
        return self.get_status()

    async def set_manual_meeting(self, active: bool) -> dict[str, Any]:
        self._manual_meeting = bool(active)
        if self._manual_meeting and not self._in_meeting:
            await self._enter_meeting()
        elif not self._manual_meeting and not self._active_apps and self._in_meeting:
            await self._exit_meeting()
        else:
            await self._emit("meeting_status", self.get_status())
        return self.get_status()

    async def _enter_meeting(self) -> None:
        self._in_meeting = True
        self._did_suppress_tv = False
        action = self.config.action
        try:
            if action == "mute" and not self.tv.is_muted:
                await self.tv.volume_action("mute")
                self._did_suppress_tv = True
                self._suppressed_action = "mute"
            elif action == "pause" and not self.tv.is_paused:
                await self.tv.pause()
                self._did_suppress_tv = True
                self._suppressed_action = "pause"
        except SamsungTVError:
            pass
        await self._emit("meeting_status", self.get_status())
        await self._emit(
            "notification",
            {
                "level": "info",
                "code": "meeting_started",
                "message_ar": f"بدأ اجتماع — تم {'كتم صوت' if action == 'mute' else 'إيقاف'} الشاشة تلقائياً.",
                "message_en": f"Meeting detected — TV {action}d automatically.",
            },
        )

    async def _exit_meeting(self) -> None:
        self._in_meeting = False
        if self.config.auto_restore and self._did_suppress_tv:
            try:
                if self._suppressed_action == "mute" and self.tv.is_muted:
                    await self.tv.volume_action("mute")
                elif self._suppressed_action == "pause" and self.tv.is_paused:
                    await self.tv.play()
            except SamsungTVError:
                pass
        self._did_suppress_tv = False
        self._suppressed_action = ""
        await self._emit("meeting_status", self.get_status())

    async def start(self) -> None:
        self._stopping = False
        if self._task is None or self._task.done():
            self._task = asyncio.create_task(self._loop())

    async def stop(self) -> None:
        self._stopping = True
        if self._task is not None:
            self._task.cancel()
            try:
                await self._task
            except (asyncio.CancelledError, Exception):
                pass
            self._task = None

    async def _loop(self) -> None:
        while not self._stopping:
            await asyncio.sleep(max(1, self.config.poll_interval_seconds))
            try:
                await self.check_once()
            except Exception:
                continue
