"""Tests for Bedtime Fade, Screen-Time SQLite, Cairo Prayer Times, and Meeting Guard."""

from __future__ import annotations

import asyncio
import datetime as dt

from snaptv.automations.bedtime import BedtimeFadeManager
from snaptv.automations.meeting import MeetingGuardService
from snaptv.automations.prayer import PrayerTimesService, compute_cairo_prayer_times
from snaptv.automations.screentime import ScreenTimeTracker
from snaptv.config import BedtimeConfig, MeetingConfig, PrayerConfig, ScreenTimeConfig, TVConfig
from snaptv.samsung.client import SamsungTVClient


def _make_demo_tv() -> SamsungTVClient:
    return SamsungTVClient(TVConfig(demo_mode=True))


def test_bedtime_fade_and_cancel() -> None:
    async def _run() -> None:
        tv = _make_demo_tv()
        start_vol = tv._demo.volume
        mgr = BedtimeFadeManager(
            BedtimeConfig(steps=3, interval_seconds=0.05, power_off_after=True), tv
        )
        await mgr.start_fade(steps=3, interval_seconds=0.05, power_off_after=True)
        await asyncio.sleep(0.35)
        assert tv._demo.volume == start_vol - 3
        assert tv._demo.power_on is False

        # Cancellation test
        await tv.power_on()
        await mgr.start_fade(steps=10, interval_seconds=0.2, power_off_after=True)
        await asyncio.sleep(0.05)
        st = await mgr.cancel_fade()
        assert st["active"] is False
        assert tv._demo.power_on is True

    asyncio.run(_run())


def test_screentime_sqlite_limit_and_extend(tmp_path) -> None:
    async def _run() -> None:
        tv = _make_demo_tv()
        tracker = ScreenTimeTracker(
            ScreenTimeConfig(enabled=True, daily_limit_minutes=2, warn_before_minutes=1, auto_power_off=True),
            tv,
            db_path=tmp_path / "st.db",
        )
        await tracker.check_once(elapsed_seconds=60)
        assert tv._demo.power_on is True
        st = tracker.get_status()
        assert st["used_seconds"] == 60
        assert len(st["history"]) == 7

        await tracker.check_once(elapsed_seconds=70)
        assert tv._demo.power_on is False
        assert tracker.get_status()["limit_triggered"] is True

        # Extending clears trigger
        st2 = tracker.extend_today(30)
        assert st2["effective_limit_minutes"] == 32
        assert st2["limit_triggered"] is False

    asyncio.run(_run())


def test_cairo_prayer_times_order_and_azan_mute() -> None:
    timings = compute_cairo_prayer_times(dt.date(2026, 3, 15))
    order = ["Fajr", "Sunrise", "Dhuhr", "Asr", "Maghrib", "Isha"]
    mins = [int(timings[k].split(":")[0]) * 60 + int(timings[k].split(":")[1]) for k in order]
    assert mins == sorted(mins)
    assert 4 <= int(timings["Fajr"][:2]) <= 5
    assert 17 <= int(timings["Maghrib"][:2]) <= 18

    async def _run() -> None:
        tv = _make_demo_tv()
        svc = PrayerTimesService(
            PrayerConfig(enabled=True, auto_mute_on_azan=True, action="mute", restore_after_minutes=1),
            tv,
        )
        t_maghrib = timings["Maghrib"]
        hh, mm = map(int, t_maghrib.split(":"))
        now = dt.datetime(2026, 3, 15, hh, mm)
        fired = await svc.check_now(now=now, restore_delay_override=0.15)
        assert fired == "Maghrib"
        assert tv.is_muted is True
        # Duplicate check in same minute does not re-toggle
        assert await svc.check_now(now=now) is None
        await asyncio.sleep(0.25)
        assert tv.is_muted is False

    asyncio.run(_run())


def test_meeting_guard_filters_and_restores() -> None:
    class FakeProbe:
        def __init__(self) -> None:
            self.apps: list[str] = []

        def active_apps(self, ignored: list[str]) -> list[str]:
            return list(self.apps)

    async def _run() -> None:
        tv = _make_demo_tv()
        probe = FakeProbe()
        mg = MeetingGuardService(
            MeetingConfig(enabled=True, action="mute", auto_restore=True),
            tv,
            probe=probe,
        )
        # Ignored process (our own python app) should NOT trigger meeting mode
        probe.apps = ["python.exe"]
        await mg.check_once()
        assert tv.is_muted is False

        # Zoom active -> auto mute
        probe.apps = ["Zoom.exe"]
        await mg.check_once()
        assert mg.get_status()["in_meeting"] is True
        assert tv.is_muted is True

        # Zoom closed -> auto restore
        probe.apps = []
        await mg.check_once()
        assert mg.get_status()["in_meeting"] is False
        assert tv.is_muted is False

    asyncio.run(_run())
