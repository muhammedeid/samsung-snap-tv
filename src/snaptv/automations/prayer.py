"""Cairo prayer times (offline Egyptian Authority math + optional AlAdhan sync) & Azan auto-mute."""

from __future__ import annotations

import asyncio
import datetime as dt
import json
import math
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Awaitable, Callable
from pathlib import Path
from typing import Any

from snaptv.config import DATA_DIR, PrayerConfig
from snaptv.samsung.client import SamsungTVClient, SamsungTVError

PRAYER_NAMES_AR: dict[str, str] = {
    "Fajr": "الفجر",
    "Sunrise": "الشروق",
    "Dhuhr": "الظهر",
    "Asr": "العصر",
    "Maghrib": "المغرب",
    "Isha": "العشاء",
}

PRAYER_ORDER = ("Fajr", "Sunrise", "Dhuhr", "Asr", "Maghrib", "Isha")


def _d2r(deg: float) -> float:
    return math.radians(deg)


def _r2d(rad: float) -> float:
    return math.degrees(rad)


def _fix_angle(a: float) -> float:
    return a - 360.0 * math.floor(a / 360.0)


def _fix_hour(h: float) -> float:
    return h - 24.0 * math.floor(h / 24.0)


def _julian_date(year: int, month: int, day: int) -> float:
    if month <= 2:
        year -= 1
        month += 12
    a = math.floor(year / 100)
    b = 2 - a + math.floor(a / 4)
    return math.floor(365.25 * (year + 4716)) + math.floor(30.6001 * (month + 1)) + day + b - 1524.5


def _egypt_tz_offset_hours(date: dt.date) -> float:
    """Egypt standard time (UTC+2) with DST (UTC+3) last Friday of Apr -> last Thursday of Oct."""
    year = date.year
    # Last Friday of April
    apr30 = dt.date(year, 4, 30)
    dst_start = apr30 - dt.timedelta(days=(apr30.weekday() - 4) % 7)
    # Last Thursday of October
    oct31 = dt.date(year, 10, 31)
    dst_end = oct31 - dt.timedelta(days=(oct31.weekday() - 3) % 7)
    if dst_start <= date < dst_end:
        return 3.0
    return 2.0


def _sun_position(jd: float) -> tuple[float, float]:
    """Return (declination_deg, equation_of_time_hours)."""
    d = jd - 2451545.0
    g = _fix_angle(357.529 + 0.98560028 * d)
    q = _fix_angle(280.459 + 0.98564736 * d)
    l_sun = _fix_angle(q + 1.915 * math.sin(_d2r(g)) + 0.020 * math.sin(_d2r(2 * g)))
    e = 23.439 - 0.00000036 * d
    ra = _r2d(math.atan2(math.cos(_d2r(e)) * math.sin(_d2r(l_sun)), math.cos(_d2r(l_sun)))) / 15.0
    eqt = q / 15.0 - _fix_hour(ra)
    decl = _r2d(math.asin(math.sin(_d2r(e)) * math.sin(_d2r(l_sun))))
    return decl, eqt


def _format_hour(hours: float) -> str:
    h = _fix_hour(hours + 0.5 / 60.0)
    hh = int(math.floor(h))
    mm = int(math.floor((h - hh) * 60.0))
    return f"{hh:02d}:{mm:02d}"


def compute_cairo_prayer_times(
    date: dt.date | None = None,
    latitude: float = 30.0444,
    longitude: float = 31.2357,
    tz_offset_hours: float | None = None,
    fajr_angle: float = 19.5,
    isha_angle: float = 17.5,
) -> dict[str, str]:
    """Offline astronomical calculation using Egyptian General Authority of Survey angles."""
    target = date or dt.date.today()
    tz = tz_offset_hours if tz_offset_hours is not None else _egypt_tz_offset_hours(target)
    jd = _julian_date(target.year, target.month, target.day) - longitude / (15.0 * 24.0)

    def _hour_angle(angle_deg: float, fraction: float) -> float:
        decl, _ = _sun_position(jd + fraction)
        lat_r = _d2r(latitude)
        dec_r = _d2r(decl)
        cos_val = (-math.sin(_d2r(angle_deg)) - math.sin(lat_r) * math.sin(dec_r)) / (
            math.cos(lat_r) * math.cos(dec_r)
        )
        cos_val = max(-1.0, min(1.0, cos_val))
        return _r2d(math.acos(cos_val)) / 15.0

    def _midday(fraction: float) -> float:
        _, eqt = _sun_position(jd + fraction)
        return _fix_hour(12.0 - eqt)

    def _asr_time(fraction: float, factor: float = 1.0) -> float:
        decl, _ = _sun_position(jd + fraction)
        angle = -_r2d(math.atan(1.0 / (factor + math.tan(abs(_d2r(latitude - decl))))))
        return _midday(fraction) + _hour_angle(angle, fraction)

    # Convert solar times to local clock hours
    shift = tz - longitude / 15.0
    dhuhr_solar = _midday(12.0 / 24.0)
    fajr = dhuhr_solar - _hour_angle(fajr_angle, 5.0 / 24.0) + shift
    sunrise = dhuhr_solar - _hour_angle(0.833, 6.0 / 24.0) + shift
    dhuhr = dhuhr_solar + shift
    asr = _asr_time(13.0 / 24.0, 1.0) + shift
    maghrib = dhuhr_solar + _hour_angle(0.833, 18.0 / 24.0) + shift
    isha = dhuhr_solar + _hour_angle(isha_angle, 18.0 / 24.0) + shift

    return {
        "Fajr": _format_hour(fajr),
        "Sunrise": _format_hour(sunrise),
        "Dhuhr": _format_hour(dhuhr),
        "Asr": _format_hour(asr),
        "Maghrib": _format_hour(maghrib),
        "Isha": _format_hour(isha),
    }


def _parse_hhmm_today(hhmm: str, base_date: dt.date) -> dt.datetime:
    parts = hhmm.strip().split(":")
    return dt.datetime(base_date.year, base_date.month, base_date.day, int(parts[0]), int(parts[1]))


class PrayerTimesService:
    """Provides Cairo prayer timings (offline + AlAdhan sync) and Azan auto-mute/pause."""

    def __init__(
        self,
        config: PrayerConfig,
        tv: SamsungTVClient,
        cache_path: Path | None = None,
        on_event: Callable[[str, dict[str, Any]], Awaitable[None]] | None = None,
        on_config_update: Callable[[PrayerConfig], None] | None = None,
    ) -> None:
        self.config = config
        self.tv = tv
        self.cache_path = cache_path or (DATA_DIR / "prayer_cache.json")
        self._on_event = on_event
        self._on_config_update = on_config_update
        self._task: asyncio.Task[None] | None = None
        self._restore_task: asyncio.Task[None] | None = None
        self._triggered_today: set[str] = set()
        self._last_date = ""
        self._stopping = False
        self._cached_date = ""
        self._cached_timings: dict[str, str] = {}
        self._cached_source = "offline"
        self._load_cache()

    def _load_cache(self) -> None:
        if not self.cache_path.exists():
            return
        try:
            data = json.loads(self.cache_path.read_text(encoding="utf-8"))
            if isinstance(data, dict) and isinstance(data.get("timings"), dict):
                self._cached_date = str(data.get("date") or "")
                self._cached_timings = {
                    k: str(v)[:5] for k, v in data["timings"].items() if k in PRAYER_ORDER
                }
                self._cached_source = str(data.get("source") or "aladhan")
        except (OSError, ValueError):
            pass

    def _save_cache(self, date_str: str, timings: dict[str, str], source: str) -> None:
        self.cache_path.parent.mkdir(parents=True, exist_ok=True)
        self._cached_date = date_str
        self._cached_timings = timings
        self._cached_source = source
        self.cache_path.write_text(
            json.dumps({"date": date_str, "timings": timings, "source": source}, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

    def get_timings_for_date(self, date: dt.date | None = None) -> tuple[dict[str, str], str]:
        target = date or dt.date.today()
        d_str = target.isoformat()
        if self._cached_date == d_str and all(k in self._cached_timings for k in PRAYER_ORDER):
            return dict(self._cached_timings), self._cached_source
        timings = compute_cairo_prayer_times(
            target,
            latitude=self.config.latitude,
            longitude=self.config.longitude,
        )
        return timings, "offline_egypt_authority"

    async def refresh_from_aladhan(self) -> dict[str, Any]:
        """Attempt live sync from api.aladhan.com; falls back gracefully to offline math."""
        today_str = dt.date.today().isoformat()
        query = urllib.parse.urlencode(
            {
                "city": self.config.city,
                "country": self.config.country,
                "method": self.config.method,
            }
        )
        url = f"https://api.aladhan.com/v1/timingsByCity?{query}"

        def _fetch() -> dict[str, str] | None:
            req = urllib.request.Request(url, headers={"Accept": "application/json"})
            try:
                with urllib.request.urlopen(req, timeout=4.0) as resp:
                    payload = json.loads(resp.read().decode("utf-8", errors="replace"))
                raw_t = payload.get("data", {}).get("timings", {})
                if isinstance(raw_t, dict) and all(k in raw_t for k in PRAYER_ORDER):
                    return {k: str(raw_t[k]).split(" ")[0][:5] for k in PRAYER_ORDER}
            except (urllib.error.URLError, TimeoutError, OSError, ValueError):
                return None
            return None

        live = await asyncio.to_thread(_fetch)
        if live is not None:
            self._save_cache(today_str, live, "aladhan_live")
        return self.get_today_schedule()

    def get_today_schedule(self, now: dt.datetime | None = None) -> dict[str, Any]:
        cur = now or dt.datetime.now()
        today = cur.date()
        timings, source = self.get_timings_for_date(today)

        next_prayer = "Fajr"
        next_dt = _parse_hhmm_today(timings["Fajr"], today + dt.timedelta(days=1))
        for name in ("Fajr", "Dhuhr", "Asr", "Maghrib", "Isha"):
            cand = _parse_hhmm_today(timings[name], today)
            if cand > cur:
                next_prayer = name
                next_dt = cand
                break

        maghrib_dt = _parse_hhmm_today(timings["Maghrib"], today)
        if maghrib_dt <= cur:
            tomorrow_timings, _ = self.get_timings_for_date(today + dt.timedelta(days=1))
            maghrib_dt = _parse_hhmm_today(tomorrow_timings["Maghrib"], today + dt.timedelta(days=1))

        return {
            **self.config.model_dump(mode="json"),
            "date": today.isoformat(),
            "source": source,
            "timings": timings,
            "timings_ar": {k: {"name_ar": PRAYER_NAMES_AR[k], "time": v} for k, v in timings.items()},
            "next_prayer": {
                "name": next_prayer,
                "name_ar": PRAYER_NAMES_AR[next_prayer],
                "time": next_dt.strftime("%H:%M"),
                "seconds_until": max(0, int((next_dt - cur).total_seconds())),
            },
            "iftar": {
                "time": timings["Maghrib"],
                "seconds_until": max(0, int((maghrib_dt - cur).total_seconds())),
            },
        }

    def update_config(self, config: PrayerConfig) -> dict[str, Any]:
        self.config = config
        if self._on_config_update is not None:
            self._on_config_update(self.config)
        return self.get_today_schedule()

    async def _emit(self, event_type: str, data: dict[str, Any]) -> None:
        if self._on_event is not None:
            try:
                await self._on_event(event_type, data)
            except Exception:
                pass

    async def check_now(self, now: dt.datetime | None = None, restore_delay_override: float | None = None) -> str | None:
        """Evaluate whether an enabled prayer time matches `now` and run mute/pause."""
        if not self.config.enabled or not self.config.auto_mute_on_azan:
            return None
        cur = now or dt.datetime.now()
        today_str = cur.date().isoformat()
        if self._last_date != today_str:
            self._last_date = today_str
            self._triggered_today.clear()

        timings, _ = self.get_timings_for_date(cur.date())
        hhmm = cur.strftime("%H:%M")
        for prayer_name in self.config.prayers_to_mute:
            if prayer_name in timings and timings[prayer_name] == hhmm and prayer_name not in self._triggered_today:
                self._triggered_today.add(prayer_name)
                await self._trigger_azan_action(prayer_name, restore_delay_override)
                return prayer_name
        return None

    async def _trigger_azan_action(self, prayer_name: str, restore_delay_override: float | None = None) -> None:
        action = self.config.action
        was_muted = self.tv.is_muted
        was_paused = self.tv.is_paused
        acted = False
        try:
            if action == "mute" and not was_muted:
                await self.tv.volume_action("mute")
                acted = True
            elif action == "pause" and not was_paused:
                await self.tv.pause()
                acted = True
        except SamsungTVError:
            pass

        ar_name = PRAYER_NAMES_AR.get(prayer_name, prayer_name)
        await self._emit(
            "notification",
            {
                "level": "info",
                "code": "azan_triggered",
                "prayer": prayer_name,
                "message_ar": f"حان الآن موعد أذان {ar_name} — تم {'كتم الصوت' if action == 'mute' else 'إيقاف العرض مؤقتاً'}.",
                "message_en": f"Time for {prayer_name} Azan — TV {action}d.",
            },
        )

        delay = (
            restore_delay_override
            if restore_delay_override is not None
            else max(0, self.config.restore_after_minutes) * 60
        )
        if acted and delay > 0:
            if self._restore_task is not None and not self._restore_task.done():
                self._restore_task.cancel()
            self._restore_task = asyncio.create_task(self._restore_after(delay, action))

    async def _restore_after(self, delay_seconds: float, action: str) -> None:
        try:
            await asyncio.sleep(delay_seconds)
            if action == "mute" and self.tv.is_muted:
                await self.tv.volume_action("mute")
            elif action == "pause" and self.tv.is_paused:
                await self.tv.play()
        except (asyncio.CancelledError, SamsungTVError):
            pass

    async def start(self) -> None:
        self._stopping = False
        if self._task is None or self._task.done():
            self._task = asyncio.create_task(self._loop())

    async def stop(self) -> None:
        self._stopping = True
        if self._restore_task is not None:
            self._restore_task.cancel()
            try:
                await self._restore_task
            except (asyncio.CancelledError, Exception):
                pass
            self._restore_task = None
        if self._task is not None:
            self._task.cancel()
            try:
                await self._task
            except (asyncio.CancelledError, Exception):
                pass
            self._task = None

    async def _loop(self) -> None:
        while not self._stopping:
            await asyncio.sleep(20)
            try:
                await self.check_now()
            except Exception:
                continue
