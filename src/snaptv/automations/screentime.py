"""SQLite daily screen-time tracker with warnings, extensions, and auto power-off."""

from __future__ import annotations

import asyncio
import datetime as dt
import sqlite3
import threading
from collections.abc import Awaitable, Callable
from pathlib import Path
from typing import Any

from snaptv.config import DATA_DIR, ScreenTimeConfig
from snaptv.samsung.client import SamsungTVClient, SamsungTVError


class ScreenTimeTracker:
    """Tracks daily TV ON time in SQLite and enforces customizable daily budgets."""

    def __init__(
        self,
        config: ScreenTimeConfig,
        tv: SamsungTVClient,
        db_path: Path | None = None,
        poll_interval_seconds: float = 30.0,
        on_event: Callable[[str, dict[str, Any]], Awaitable[None]] | None = None,
        on_config_update: Callable[[ScreenTimeConfig], None] | None = None,
    ) -> None:
        self.config = config
        self.tv = tv
        self.db_path = db_path or (DATA_DIR / "screentime.db")
        self.poll_interval_seconds = max(0.05, float(poll_interval_seconds))
        self._on_event = on_event
        self._on_config_update = on_config_update
        self._lock = threading.RLock()
        self._task: asyncio.Task[None] | None = None
        self._stopping = False
        self._warned_date = ""
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(str(self.db_path))
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self) -> None:
        with self._lock:
            with self._connect() as conn:
                conn.execute(
                    """
                    CREATE TABLE IF NOT EXISTS daily_usage (
                        date TEXT PRIMARY KEY,
                        seconds INTEGER NOT NULL DEFAULT 0,
                        extra_minutes INTEGER NOT NULL DEFAULT 0,
                        limit_triggered INTEGER NOT NULL DEFAULT 0
                    )
                    """
                )
                conn.commit()

    def _today(self) -> str:
        return dt.date.today().isoformat()

    def _get_row(self, date_str: str) -> tuple[int, int, int]:
        with self._lock:
            with self._connect() as conn:
                row = conn.execute(
                    "SELECT seconds, extra_minutes, limit_triggered FROM daily_usage WHERE date = ?",
                    (date_str,),
                ).fetchone()
                if row is None:
                    return 0, 0, 0
                return int(row["seconds"]), int(row["extra_minutes"]), int(row["limit_triggered"])

    def add_seconds(self, seconds: int, date_str: str | None = None) -> int:
        target = date_str or self._today()
        inc = max(0, int(seconds))
        with self._lock:
            with self._connect() as conn:
                conn.execute(
                    """
                    INSERT INTO daily_usage (date, seconds, extra_minutes, limit_triggered)
                    VALUES (?, ?, 0, 0)
                    ON CONFLICT(date) DO UPDATE SET seconds = seconds + excluded.seconds
                    """,
                    (target, inc),
                )
                conn.commit()
                row = conn.execute(
                    "SELECT seconds FROM daily_usage WHERE date = ?", (target,)
                ).fetchone()
                return int(row["seconds"]) if row else 0

    def _mark_triggered(self, date_str: str) -> None:
        with self._lock:
            with self._connect() as conn:
                conn.execute(
                    """
                    INSERT INTO daily_usage (date, seconds, extra_minutes, limit_triggered)
                    VALUES (?, 0, 0, 1)
                    ON CONFLICT(date) DO UPDATE SET limit_triggered = 1
                    """,
                    (date_str,),
                )
                conn.commit()

    def extend_today(self, minutes: int) -> dict[str, Any]:
        target = self._today()
        inc = max(1, min(240, int(minutes)))
        with self._lock:
            with self._connect() as conn:
                conn.execute(
                    """
                    INSERT INTO daily_usage (date, seconds, extra_minutes, limit_triggered)
                    VALUES (?, 0, ?, 0)
                    ON CONFLICT(date) DO UPDATE
                    SET extra_minutes = extra_minutes + excluded.extra_minutes,
                        limit_triggered = 0
                    """,
                    (target, inc),
                )
                conn.commit()
        self._warned_date = ""
        return self.get_status()

    def reset_today(self) -> dict[str, Any]:
        target = self._today()
        with self._lock:
            with self._connect() as conn:
                conn.execute(
                    """
                    INSERT INTO daily_usage (date, seconds, extra_minutes, limit_triggered)
                    VALUES (?, 0, 0, 0)
                    ON CONFLICT(date) DO UPDATE
                    SET seconds = 0, extra_minutes = 0, limit_triggered = 0
                    """,
                    (target,),
                )
                conn.commit()
        self._warned_date = ""
        return self.get_status()

    def get_history(self, days: int = 7) -> list[dict[str, Any]]:
        today = dt.date.today()
        dates = [(today - dt.timedelta(days=i)).isoformat() for i in range(days - 1, -1, -1)]
        rows_map: dict[str, int] = {}
        with self._lock:
            with self._connect() as conn:
                for row in conn.execute(
                    "SELECT date, seconds FROM daily_usage WHERE date >= ?", (dates[0],)
                ).fetchall():
                    rows_map[str(row["date"])] = int(row["seconds"])
        return [
            {
                "date": d,
                "seconds": rows_map.get(d, 0),
                "minutes": round(rows_map.get(d, 0) / 60.0, 1),
            }
            for d in dates
        ]

    def get_status(self) -> dict[str, Any]:
        today = self._today()
        used_sec, extra_min, triggered = self._get_row(today)
        effective_limit_min = self.config.daily_limit_minutes + extra_min
        limit_sec = effective_limit_min * 60
        remaining_sec = max(0, limit_sec - used_sec)
        pct = min(100.0, round((used_sec / limit_sec) * 100.0, 1)) if limit_sec > 0 else 0.0
        return {
            **self.config.model_dump(mode="json"),
            "date": today,
            "used_seconds": used_sec,
            "used_minutes": round(used_sec / 60.0, 1),
            "extra_minutes": extra_min,
            "effective_limit_minutes": effective_limit_min,
            "remaining_minutes": round(remaining_sec / 60.0, 1),
            "percent_used": pct,
            "limit_triggered": bool(triggered),
            "history": self.get_history(7),
        }

    def update_config(self, config: ScreenTimeConfig) -> dict[str, Any]:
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

    async def check_once(self, elapsed_seconds: int = 30) -> dict[str, Any]:
        """Single poll cycle (also handy for deterministic unit testing)."""
        tv_on = await self.tv.is_power_on()
        today = self._today()
        if not tv_on:
            return self.get_status()

        used_sec = self.add_seconds(elapsed_seconds, today)
        _, extra_min, triggered = self._get_row(today)
        limit_sec = (self.config.daily_limit_minutes + extra_min) * 60
        warn_sec = max(0, limit_sec - (self.config.warn_before_minutes * 60))

        if self.config.enabled and limit_sec > 0:
            if used_sec >= warn_sec and used_sec < limit_sec and self._warned_date != today:
                self._warned_date = today
                await self._emit(
                    "notification",
                    {
                        "level": "warning",
                        "code": "screentime_warning",
                        "message_ar": f"تنبيه: متبقي أقل من {self.config.warn_before_minutes} دقائق من حد المشاهدة اليومي.",
                        "message_en": f"Screen-time warning: less than {self.config.warn_before_minutes} minutes remaining today.",
                    },
                )
            elif used_sec >= limit_sec and not triggered:
                self._mark_triggered(today)
                if self.config.auto_power_off:
                    try:
                        await self.tv.power_off()
                    except SamsungTVError:
                        pass
                await self._emit(
                    "notification",
                    {
                        "level": "warning",
                        "code": "screentime_limit_reached",
                        "message_ar": "انتهى حد المشاهدة اليومي للشاشة.",
                        "message_en": "Daily TV screen-time limit reached.",
                    },
                )

        status = self.get_status()
        await self._emit("screentime_status", status)
        return status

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
            await asyncio.sleep(self.poll_interval_seconds)
            try:
                await self.check_once(int(round(self.poll_interval_seconds)))
            except Exception:
                continue
