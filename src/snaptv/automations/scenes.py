"""One-click Smart TV Scenes combining apps, TV browser displays, and automations."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from snaptv.config import get_lan_ip
from snaptv.samsung.client import SamsungTVClient

from .bedtime import BedtimeFadeManager
from .screentime import ScreenTimeTracker


@dataclass(frozen=True)
class SceneDefinition:
    """Metadata for a user-triggerable scene."""

    id: str
    name_ar: str
    name_en: str
    description_ar: str
    description_en: str
    icon: str

    def to_dict(self) -> dict[str, str]:
        return {
            "id": self.id,
            "name_ar": self.name_ar,
            "name_en": self.name_en,
            "description_ar": self.description_ar,
            "description_en": self.description_en,
            "icon": self.icon,
        }


SCENES: tuple[SceneDefinition, ...] = (
    SceneDefinition(
        "movie_night",
        "سهرة فيلم",
        "Movie Night",
        "فتح نتفليكس وضبط الشاشة للعرض المسائي.",
        "Launch Netflix and prep the TV for movie night.",
        "film",
    ),
    SceneDefinition(
        "youtube_chill",
        "جلسة يوتيوب",
        "YouTube Chill",
        "تشغيل يوتيوب مباشرة على شاشة سامسونج.",
        "Open YouTube directly on your Samsung TV.",
        "play",
    ),
    SceneDefinition(
        "bedtime",
        "وضع النوم",
        "Bedtime Fade",
        "خفض الصوت تدريجياً ثم إغلاق الشاشة تلقائياً.",
        "Fade volume down step-by-step and power off.",
        "moon",
    ),
    SceneDefinition(
        "prayer_screen",
        "شاشة الأذان والإفطار",
        "Prayer & Iftar TV",
        "عرض عدّاد مواقيت الصلاة والمغرب بملء الشاشة على التلفزيون.",
        "Open full-screen Cairo prayer & Iftar countdown on TV browser.",
        "clock",
    ),
    SceneDefinition(
        "family_slideshow",
        "ألبوم صور العائلة",
        "Family Slideshow",
        "تشغيل عرض صور متحرك سينمائي على الشاشة.",
        "Launch animated Ken Burns family slideshow on TV browser.",
        "image",
    ),
    SceneDefinition(
        "ambient_frame",
        "لوحة سامسونج الفنية",
        "Ambient Frame",
        "ساعة هادئة وتاريخ ومواقيت الصلاة بخلفية فنية راقية.",
        "Serene Samsung Frame-style clock & prayer dashboard.",
        "frame",
    ),
    SceneDefinition(
        "kids_mode",
        "وضع الأطفال (60 دقيقة)",
        "Kids Mode (60m)",
        "تفعيل حد المشاهدة ساعة يومياً وفتح يوتيوب.",
        "Enable 60-minute daily limit and launch YouTube.",
        "shield",
    ),
    SceneDefinition(
        "goodnight",
        "تصبح على خير",
        "Goodnight",
        "إلغاء أي مؤقتات نشطة وإغلاق الشاشة فوراً.",
        "Cancel active fade timers and power off the TV.",
        "power",
    ),
)


class SceneRunner:
    """Executes curated scenes across Samsung TV, automations, and local TV browser screens."""

    def __init__(
        self,
        tv: SamsungTVClient,
        bedtime: BedtimeFadeManager,
        screentime: ScreenTimeTracker,
        server_port: int = 8765,
    ) -> None:
        self.tv = tv
        self.bedtime = bedtime
        self.screentime = screentime
        self.server_port = server_port

    def list_scenes(self) -> list[dict[str, str]]:
        return [s.to_dict() for s in SCENES]

    def _tv_page_url(self, path: str) -> str:
        ip = get_lan_ip()
        return f"http://{ip}:{self.server_port}{path}"

    async def run(self, scene_id: str) -> dict[str, Any]:
        sid = scene_id.strip().lower()
        if sid == "movie_night":
            res = await self.tv.launch_app("netflix")
            return {"ok": True, "scene": sid, "detail": res}
        if sid == "youtube_chill":
            res = await self.tv.launch_app("youtube")
            return {"ok": True, "scene": sid, "detail": res}
        if sid == "bedtime":
            res = await self.bedtime.start_fade()
            return {"ok": True, "scene": sid, "detail": res}
        if sid == "prayer_screen":
            url = self._tv_page_url("/tv/prayer")
            res = await self.tv.open_url(url)
            return {"ok": True, "scene": sid, "url": url, "detail": res}
        if sid == "family_slideshow":
            url = self._tv_page_url("/tv/slideshow")
            res = await self.tv.open_url(url)
            return {"ok": True, "scene": sid, "url": url, "detail": res}
        if sid == "ambient_frame":
            url = self._tv_page_url("/tv/ambient")
            res = await self.tv.open_url(url)
            return {"ok": True, "scene": sid, "url": url, "detail": res}
        if sid == "kids_mode":
            cfg = self.screentime.config.model_copy(
                update={"enabled": True, "daily_limit_minutes": 60, "auto_power_off": True}
            )
            self.screentime.update_config(cfg)
            res = await self.tv.launch_app("youtube")
            return {"ok": True, "scene": sid, "detail": res, "limit_minutes": 60}
        if sid == "goodnight":
            await self.bedtime.cancel_fade()
            res = await self.tv.power_off()
            return {"ok": True, "scene": sid, "detail": res}
        raise ValueError(f"Unknown scene: {scene_id}")
