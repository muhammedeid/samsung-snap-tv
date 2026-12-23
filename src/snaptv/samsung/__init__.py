"""Samsung Smart TV (Tizen) control engine."""

from .client import SamsungTVClient, SamsungTVError
from .discovery import DiscoveredTV, discover_samsung_tvs, probe_samsung_rest
from .keys import SAMSUNG_APPS, extract_youtube_video_id, get_app_by_alias
from .wol import build_magic_packet, send_wol

__all__ = [
    "DiscoveredTV",
    "SAMSUNG_APPS",
    "SamsungTVClient",
    "SamsungTVError",
    "build_magic_packet",
    "discover_samsung_tvs",
    "extract_youtube_video_id",
    "get_app_by_alias",
    "probe_samsung_rest",
    "send_wol",
]
