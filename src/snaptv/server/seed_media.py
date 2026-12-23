"""Generate refined starter gallery artwork in media/photos when empty."""

from __future__ import annotations

import math
from pathlib import Path

try:
    from PIL import Image, ImageDraw, ImageFilter

    HAS_PIL = True
except ImportError:  # pragma: no cover - optional when Pillow wheel is unavailable
    Image = None  # type: ignore[assignment]
    ImageDraw = None  # type: ignore[assignment]
    ImageFilter = None  # type: ignore[assignment]
    HAS_PIL = False


def ensure_seed_photos(media_dir: Path) -> list[str]:
    """Create 3 tasteful gallery artworks if media/photos contains no images."""
    media_dir.mkdir(parents=True, exist_ok=True)
    exts = {".png", ".jpg", ".jpeg", ".webp", ".gif"}
    existing = [p.name for p in media_dir.iterdir() if p.is_file() and p.suffix.lower() in exts]
    if existing or not HAS_PIL:
        return sorted(existing)

    _make_cairo_dusk(media_dir / "01_cairo_dusk.png")
    _make_nile_horizon(media_dir / "02_nile_horizon.png")
    _make_sahara_geometry(media_dir / "03_sahara_geometry.png")
    return sorted(p.name for p in media_dir.iterdir() if p.is_file() and p.suffix.lower() in exts)


def _vertical_gradient(w: int, h: int, top: tuple[int, int, int], mid: tuple[int, int, int], bottom: tuple[int, int, int]) -> Image.Image:
    img = Image.new("RGB", (w, h))
    draw = ImageDraw.Draw(img)
    for y in range(h):
        t = y / max(1, h - 1)
        if t < 0.55:
            u = t / 0.55
            c = tuple(int(top[i] * (1 - u) + mid[i] * u) for i in range(3))
        else:
            u = (t - 0.55) / 0.45
            c = tuple(int(mid[i] * (1 - u) + bottom[i] * u) for i in range(3))
        draw.line([(0, y), (w, y)], fill=c)
    return img


def _make_cairo_dusk(path: Path) -> None:
    w, h = 1600, 900
    img = _vertical_gradient(w, h, (18, 22, 30), (68, 49, 42), (189, 130, 68))
    draw = ImageDraw.Draw(img, "RGBA")
    # Warm sun glow
    cx, cy = 1040, 470
    for r, alpha in [(290, 18), (210, 30), (140, 55), (86, 170)]:
        draw.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(246, 198, 120, alpha))
    # Minimal desert ridge + pyramids silhouette
    draw.polygon([(0, 650), (340, 610), (760, 665), (1250, 600), (1600, 645), (1600, 900), (0, 900)], fill=(28, 24, 24, 255))
    draw.polygon([(280, 660), (540, 390), (790, 660)], fill=(20, 18, 20, 255))
    draw.polygon([(540, 390), (650, 660), (790, 660)], fill=(36, 30, 28, 255))
    draw.polygon([(690, 660), (880, 455), (1065, 660)], fill=(24, 21, 22, 255))
    draw.polygon([(880, 455), (960, 660), (1065, 660)], fill=(42, 34, 30, 255))
    draw.polygon([(0, 740), (1600, 705), (1600, 900), (0, 900)], fill=(14, 13, 14, 255))
    img = img.filter(ImageFilter.SMOOTH)
    img.save(path, "PNG", optimize=True)


def _make_nile_horizon(path: Path) -> None:
    w, h = 1600, 900
    img = _vertical_gradient(w, h, (16, 34, 42), (38, 72, 78), (206, 173, 126))
    draw = ImageDraw.Draw(img, "RGBA")
    # Soft moon/light disc
    cx, cy = 480, 330
    for r, alpha in [(220, 14), (130, 26), (72, 165)]:
        draw.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(242, 232, 208, alpha))
    # Horizon band & Nile reflection
    draw.rectangle((0, 560, w, h), fill=(18, 30, 35, 255))
    for i in range(42):
        y = 580 + i * 7
        spread = int(45 + i * 5.2)
        alpha = max(12, 85 - i * 2)
        draw.line([(cx - spread, y), (cx + spread, y)], fill=(236, 204, 148, alpha), width=2)
    # Minimal felucca sail silhouette
    draw.polygon([(1050, 565), (1120, 565), (1105, 582), (1065, 582)], fill=(16, 20, 22, 255))
    draw.polygon([(1088, 560), (1094, 415), (1150, 558)], fill=(22, 26, 28, 255))
    # Distant layered hills
    draw.polygon([(0, 560), (300, 520), (680, 555), (1140, 518), (1600, 555), (1600, 575), (0, 575)], fill=(26, 36, 40, 240))
    img = img.filter(ImageFilter.SMOOTH)
    img.save(path, "PNG", optimize=True)


def _make_sahara_geometry(path: Path) -> None:
    w, h = 1600, 900
    img = _vertical_gradient(w, h, (24, 21, 18), (44, 36, 29), (26, 22, 19))
    draw = ImageDraw.Draw(img, "RGBA")
    cx, cy = w // 2, h // 2
    # Subtle brass geometric rosette inspired by Islamic brass lanterns
    for ring_r, count, alpha in [(340, 12, 70), (245, 12, 95), (155, 8, 120)]:
        pts = [
            (
                cx + ring_r * math.cos(2 * math.pi * i / count),
                cy + ring_r * math.sin(2 * math.pi * i / count),
            )
            for i in range(count)
        ]
        draw.polygon(pts, outline=(227, 168, 73, alpha), width=3)
        rot_pts = [
            (
                cx + ring_r * math.cos(2 * math.pi * i / count + math.pi / count),
                cy + ring_r * math.sin(2 * math.pi * i / count + math.pi / count),
            )
            for i in range(count)
        ]
        draw.polygon(rot_pts, outline=(243, 240, 232, max(28, alpha - 35)), width=2)
    draw.ellipse((cx - 56, cy - 56, cx + 56, cy + 56), outline=(227, 168, 73, 160), width=4)
    draw.ellipse((cx - 14, cy - 14, cx + 14, cy + 14), fill=(227, 168, 73, 180))
    img = img.filter(ImageFilter.SMOOTH)
    img.save(path, "PNG", optimize=True)
