"""Bedtime Fade automation — gradually lowers TV volume then powers off."""

from __future__ import annotations

import asyncio
import datetime as dt
import time
from collections.abc import Awaitable, Callable
from typing import Any

from snaptv.config import BedtimeConfig
from snaptv.samsung.client import SamsungTVClient, SamsungTVError


class BedtimeFadeManager:
    """Schedules daily bedtime volume fade or executes an instant fade-out."""

    def __init__(
        self,
        config: BedtimeConfig,
        tv: SamsungTVClient,
        on_event: Callable[[str, dict[str, Any]], Awaitable[None]] | None = None,
        on_config_update: Callable[[BedtimeConfig], None] | None = None,
    ) -> None:
        self.config = config
        self.tv = tv
        self._on_event = on_event
        self._on_config_update = on_config_update
        self._scheduler_task: asyncio.Task[None] | None = None
        self._fade_task: asyncio.Task[None] | None = None
        self._active = False
        self._total_steps = 0
        self._completed_steps = 0
        self._remaining_steps = 0
        self._next_step_at = 0.0
        self._power_off_after = True
        self._last_triggered_date = ""
        self._stopping = False

    async def _emit(self, event_type: str, data: dict[str, Any]) -> None:
        if self._on_event is not None:
            try:
                await self._on_event(event_type, data)
            except Exception:
                pass

    def get_status(self) -> dict[str, Any]:
        return {
            **self.config.model_dump(mode="json"),
            "active": self._active,
            "total_steps": self._total_steps,
            "completed_steps": self._completed_steps,
            "remaining_steps": self._remaining_steps,
            "next_step_in_seconds": max(0, round(self._next_step_at - time.time()))
            if self._active and self._next_step_at > 0
            else 0,
            "power_off_after_active": self._power_off_after if self._active else self.config.power_off_after,
        }

    def update_config(self, config: BedtimeConfig) -> dict[str, Any]:
        self.config = config
        if self._on_config_update is not None:
            self._on_config_update(self.config)
        return self.get_status()

    async def start(self) -> None:
        self._stopping = False
        if self._scheduler_task is None or self._scheduler_task.done():
            self._scheduler_task = asyncio.create_task(self._schedule_loop())

    async def stop(self) -> None:
        self._stopping = True
        await self.cancel_fade()
        if self._scheduler_task is not None:
            self._scheduler_task.cancel()
            try:
                await self._scheduler_task
            except (asyncio.CancelledError, Exception):
                pass
            self._scheduler_task = None

    async def _schedule_loop(self) -> None:
        while not self._stopping:
            await asyncio.sleep(20)
            if not self.config.enabled or self._active:
                continue
            now = dt.datetime.now()
            today = now.date().isoformat()
            if self._last_triggered_date == today:
                continue
            current_hhmm = now.strftime("%H:%M")
            if current_hhmm == self.config.start_time.strip():
                self._last_triggered_date = today
                await self.start_fade()

    async def start_fade(
        self,
        steps: int | None = None,
        interval_seconds: float | None = None,
        power_off_after: bool | None = None,
    ) -> dict[str, Any]:
        await self.cancel_fade()
        total = max(1, min(30, int(steps if steps is not None else self.config.steps)))
        interval = max(
            0.05, float(interval_seconds if interval_seconds is not None else self.config.interval_seconds)
        )
        do_off = self.config.power_off_after if power_off_after is None else bool(power_off_after)

        self._active = True
        self._total_steps = total
        self._completed_steps = 0
        self._remaining_steps = total
        self._power_off_after = do_off
        self._next_step_at = time.time() + interval
        self._fade_task = asyncio.create_task(self._run_fade(total, interval, do_off))
        await self._emit("bedtime_status", self.get_status())
        return self.get_status()

    async def _run_fade(self, total: int, interval: float, power_off_after: bool) -> None:
        try:
            for step in range(total):
                self._next_step_at = time.time() + interval
                await self._emit("bedtime_status", self.get_status())
                try:
                    await self.tv.volume_action("down", steps=1)
                except SamsungTVError:
                    pass
                self._completed_steps = step + 1
                self._remaining_steps = total - self._completed_steps
                if step + 1 < total:
                    await asyncio.sleep(interval)
            if power_off_after:
                try:
                    await self.tv.power_off()
                except SamsungTVError:
                    pass
            await self._emit(
                "notification",
                {
                    "level": "info",
                    "code": "bedtime_complete",
                    "message_ar": "انتهى وضع النوم وتم خفض الصوت وإغلاق الشاشة.",
                    "message_en": "Bedtime fade completed.",
                },
            )
        except asyncio.CancelledError:
            pass
        finally:
            self._active = False
            self._next_step_at = 0.0
            await self._emit("bedtime_status", self.get_status())

    async def cancel_fade(self) -> dict[str, Any]:
        if self._fade_task is not None and not self._fade_task.done():
            self._fade_task.cancel()
            try:
                await self._fade_task
            except (asyncio.CancelledError, Exception):
                pass
        self._fade_task = None
        self._active = False
        self._remaining_steps = 0
        self._next_step_at = 0.0
        await self._emit("bedtime_status", self.get_status())
        return self.get_status()
