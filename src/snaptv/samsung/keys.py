"""Samsung Tizen remote key constants, app catalog, and YouTube URL parser."""

from __future__ import annotations

import re
from dataclasses import dataclass
from urllib.parse import parse_qs, urlparse

# Media & Playback keys (explicit Play/Pause avoids YouTube's OK overlay!)
KEY_PLAY = "KEY_PLAY"
KEY_PAUSE = "KEY_PAUSE"
KEY_PLAY_BACK = "KEY_PLAY_BACK"
KEY_STOP = "KEY_STOP"
KEY_REWIND = "KEY_REWIND"
KEY_FF = "KEY_FF"

# Power & Volume
KEY_POWER = "KEY_POWER"
KEY_VOLUP = "KEY_VOLUP"
KEY_VOLDOWN = "KEY_VOLDOWN"
KEY_MUTE = "KEY_MUTE"

# Navigation
KEY_UP = "KEY_UP"
KEY_DOWN = "KEY_DOWN"
KEY_LEFT = "KEY_LEFT"
KEY_RIGHT = "KEY_RIGHT"
KEY_ENTER = "KEY_ENTER"
KEY_RETURN = "KEY_RETURN"
KEY_HOME = "KEY_HOME"
KEY_SOURCE = "KEY_SOURCE"
KEY_HDMI = "KEY_HDMI"

# Channels & System
KEY_CHUP = "KEY_CHUP"
KEY_CHDOWN = "KEY_CHDOWN"
KEY_INFO = "KEY_INFO"
KEY_TOOLS = "KEY_TOOLS"
KEY_MENU = "KEY_MENU"

# Colors & Numbers
KEY_RED = "KEY_RED"
KEY_GREEN = "KEY_GREEN"
KEY_YELLOW = "KEY_YELLOW"
KEY_BLUE = "KEY_BLUE"
KEY_0 = "KEY_0"
KEY_1 = "KEY_1"
KEY_2 = "KEY_2"
KEY_3 = "KEY_3"
KEY_4 = "KEY_4"
KEY_5 = "KEY_5"
KEY_6 = "KEY_6"
KEY_7 = "KEY_7"
KEY_8 = "KEY_8"
KEY_9 = "KEY_9"

VALID_KEYS: frozenset[str] = frozenset(
    {
        KEY_PLAY,
        KEY_PAUSE,
        KEY_PLAY_BACK,
        KEY_STOP,
        KEY_REWIND,
        KEY_FF,
        KEY_POWER,
        KEY_VOLUP,
        KEY_VOLDOWN,
        KEY_MUTE,
        KEY_UP,
        KEY_DOWN,
        KEY_LEFT,
        KEY_RIGHT,
        KEY_ENTER,
        KEY_RETURN,
        KEY_HOME,
        KEY_SOURCE,
        KEY_HDMI,
        KEY_CHUP,
        KEY_CHDOWN,
        KEY_INFO,
        KEY_TOOLS,
        KEY_MENU,
        KEY_RED,
        KEY_GREEN,
        KEY_YELLOW,
        KEY_BLUE,
        KEY_0,
        KEY_1,
        KEY_2,
        KEY_3,
        KEY_4,
        KEY_5,
        KEY_6,
        KEY_7,
        KEY_8,
        KEY_9,
    }
)


@dataclass(frozen=True)
class SamsungApp:
    """Catalog entry for a Samsung Tizen app."""

    id: str
    slug: str
    name: str
    name_ar: str
    category: str
    aliases: tuple[str, ...] = ()
    action_type: str = "DEEP_LINK"

    def to_dict(self) -> dict[str, str]:
        return {
            "id": self.id,
            "slug": self.slug,
            "name": self.name,
            "name_ar": self.name_ar,
            "category": self.category,
            "action_type": self.action_type,
        }


SAMSUNG_APPS: tuple[SamsungApp, ...] = (
    SamsungApp("111299001912", "youtube", "YouTube", "يوتيوب", "video", ("yt", "يوتيوب")),
    SamsungApp("3201907018807", "netflix", "Netflix", "نتفليكس", "video", ("نتفلكس", "نتفليكس")),
    SamsungApp("3201704012147", "shahid", "Shahid", "شاهد", "video", ("mbc shahid", "شاهد")),
    SamsungApp("3201910019365", "prime", "Prime Video", "برايم فيديو", "video", ("amazon", "prime video")),
    SamsungApp("3201606009684", "spotify", "Spotify", "سبوتيفاي", "music", ("سبوتيفاي",)),
    SamsungApp("3201901017640", "disney", "Disney+", "ديزني+", "video", ("disney+", "disney plus")),
    SamsungApp("3201807016597", "appletv", "Apple TV", "أبل تي في", "video", ("apple tv",)),
    SamsungApp("3202006020964", "watchit", "Watch It", "واتش إت", "video", ("watchit", "watch it", "واتش ات")),
    SamsungApp(
        "org.tizen.browser",
        "browser",
        "Samsung Internet",
        "متصفح الشاشة",
        "utility",
        ("internet", "browser", "web", "متصفح"),
        action_type="NATIVE_LAUNCH",
    ),
)

_YT_ID_RE = re.compile(r"^[A-Za-z0-9_-]{11}$")


def get_app_by_alias(name_or_id: str) -> SamsungApp | None:
    """Resolve an app by Tizen ID, slug, English/Arabic name, or alias."""
    query = name_or_id.strip().lower()
    if not query:
        return None
    for app in SAMSUNG_APPS:
        if app.id.lower() == query or app.slug == query:
            return app
        if app.name.lower() == query or app.name_ar.lower() == query:
            return app
        if any(alias.lower() == query for alias in app.aliases):
            return app
    return None


def extract_youtube_video_id(url: str) -> str | None:
    """Extract an 11-character YouTube video ID from common URL formats."""
    raw = url.strip()
    if not raw:
        return None
    if _YT_ID_RE.match(raw):
        return raw
    if "://" not in raw:
        raw = "https://" + raw
    parsed = urlparse(raw)
    host = (parsed.hostname or "").lower()
    if host.startswith("www."):
        host = host[4:]
    if host.startswith("m."):
        host = host[2:]

    video_id: str | None = None
    if host == "youtu.be":
        part = parsed.path.strip("/").split("/")[0]
        video_id = part or None
    elif host in {"youtube.com", "youtube-nocookie.com"}:
        if parsed.path == "/watch":
            video_id = parse_qs(parsed.query).get("v", [None])[0]
        elif parsed.path.startswith(("/shorts/", "/embed/", "/live/", "/v/")):
            parts = [p for p in parsed.path.split("/") if p]
            if len(parts) >= 2:
                video_id = parts[1]

    if video_id and _YT_ID_RE.match(video_id):
        return video_id
    return None
