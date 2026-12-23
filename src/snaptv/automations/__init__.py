"""Smart TV automations: Bedtime Fade, Screen-Time, Prayer Times, Meeting Guard, and Scenes."""

from .bedtime import BedtimeFadeManager
from .meeting import MeetingGuardService, MicUsageProbe, WindowsRegistryMicProbe
from .prayer import PrayerTimesService, compute_cairo_prayer_times
from .scenes import SCENES, SceneRunner
from .screentime import ScreenTimeTracker

__all__ = [
    "BedtimeFadeManager",
    "MeetingGuardService",
    "MicUsageProbe",
    "PrayerTimesService",
    "SCENES",
    "SceneRunner",
    "ScreenTimeTracker",
    "WindowsRegistryMicProbe",
    "compute_cairo_prayer_times",
]
