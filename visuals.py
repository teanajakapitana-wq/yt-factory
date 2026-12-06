import textwrap
from pathlib import Path
from typing import Optional, Tuple

import requests
from PIL import Image, ImageDraw, ImageFont

from config import PEXELS_API_KEY


def _load_font(size: int, bold: bool = True) -> ImageFont.FreeTypeFont:
    candidates = [
        r"C:\Windows\Fonts\segoeuib.ttf" if bold else r"C:\Windows\Fonts\segoeui.ttf",
        r"C:\Windows\Fonts\arialbd.ttf" if bold else r"C:\Windows\Fonts\arial.ttf",
    ]
    for fp in candidates:
        if Path(fp).exists():
            return ImageFont.truetype(fp, size)
    return ImageFont.load_default()


def fetch_pexels_video(query: str, out_path: Path, orientation: str = "landscape") -> Optional[Path]:
    """Download a 1080p stock video clip from Pexels if PEXELS_API_KEY is set."""
    if not PEXELS_API_KEY:
        return None
    try:
        r = requests.get(
            "https://api.pexels.com/videos/search",
            headers={"Authorization": PEXELS_API_KEY},
            params={"query": query, "per_page": 3, "orientation": orientation},
            timeout=20,
        )
        r.raise_for_status()
        videos = r.json().get("videos") or []
        for v in videos:
            files = sorted(
                v.get("video_files") or [],
                key=lambda f: abs((f.get("width") or 0) - (1920 if orientation == "landscape" else 1080)),
            )
            if files and files[0].get("link"):
                dl = requests.get(files[0]["link"], timeout=45)
                dl.raise_for_status()
                out_path.write_bytes(dl.content)
                return out_path
    except Exception:
        return None
    return None


def render_editorial_slide(
    label: str,
    callout: str,
    out_path: Path,
    size: Tuple[int, int] = (1920, 1080),
    accent_rgb: Tuple[int, int, int] = (0, 212, 255),
) -> Path:
    """Generate sleek dark documentary/finance editorial slide (16:9 or 9:16)."""
    w, h = size
    img = Image.new("RGB", (w, h), (10, 13, 20))
    draw = ImageDraw.Draw(img)

    # Subtle radial-like vignette + grid lines
    step = max(60, w // 24)
    for x in range(0, w, step):
        draw.line([(x, 0), (x, h)], fill=(20, 26, 40), width=1)
    for y in range(0, h, step):
        draw.line([(0, y), (w, y)], fill=(20, 26, 40), width=1)

    # Accent top bar
    draw.rectangle([(0, 0), (w, 10)], fill=accent_rgb)

    # Pill label
    label_font = _load_font(int(min(w, h) * 0.032), bold=True)
    main_font = _load_font(int(min(w, h) * 0.072), bold=True)

    pill_text = (label or "CASE STUDY").upper()
    tb = draw.textbbox((0, 0), pill_text, font=label_font)
    pw = (tb[2] - tb[0]) + 48
    ph = (tb[3] - tb[1]) + 24
    px = (w - pw) // 2
    py = int(h * 0.30)

    draw.rounded_rectangle([(px, py), (px + pw, py + ph)], radius=12, fill=(18, 28, 44), outline=accent_rgb, width=3)
    draw.text((px + 24, py + 10), pill_text, font=label_font, fill=accent_rgb)

    # Wrapped main callout
    wrap_chars = 22 if w >= h else 14
    wrapped = textwrap.fill((callout or "").upper(), width=wrap_chars)
    mb = draw.multiline_textbbox((0, 0), wrapped, font=main_font, align="center", spacing=16)
    mw = mb[2] - mb[0]
    mx = (w - mw) // 2
    my = py + ph + 44
    draw.multiline_text((mx, my), wrapped, font=main_font, fill=(240, 244, 252), align="center", spacing=16)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_path, "PNG")
    return out_path


def generate_thumbnail(headline: str, subtext: str, out_path: Path) -> Path:
    """Generate high-contrast 1280x720 YouTube thumbnail."""
    w, h = 1280, 720
    img = Image.new("RGB", (w, h), (12, 14, 20))
    draw = ImageDraw.Draw(img)

    # Dramatic diagonal accent stripe
    draw.polygon([(0, 0), (w, 0), (w, 160), (0, 260)], fill=(22, 28, 44))
    draw.rectangle([(0, h - 18), (w, h)], fill=(255, 59, 92))
    draw.rectangle([(48, 48), (64, h - 66)], fill=(0, 245, 160))

    big_font = _load_font(128, bold=True)
    sub_font = _load_font(68, bold=True)
    tag_font = _load_font(34, bold=True)

    draw.text((100, 70), "FINANCIAL AUTOPSY", font=tag_font, fill=(0, 245, 160))

    head_wrapped = textwrap.fill((headline or "COLLAPSE").upper(), width=12)
    # Drop shadow
    draw.multiline_text((106, 176), head_wrapped, font=big_font, fill=(0, 0, 0), spacing=12)
    draw.multiline_text((100, 170), head_wrapped, font=big_font, fill=(255, 255, 255), spacing=12)

    sub_text = (subtext or "EXPLAINED").upper()
    sb = draw.textbbox((0, 0), sub_text, font=sub_font)
    sw, sh = sb[2] - sb[0], sb[3] - sb[1]
    draw.rounded_rectangle([(100, 520), (100 + sw + 56, 520 + sh + 30)], radius=14, fill=(255, 59, 92))
    draw.text((128, 532), sub_text, font=sub_font, fill=(255, 255, 255))

    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_path, "PNG")
    return out_path
