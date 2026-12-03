"""
extract_website_vedic_clock.py
==============================
Extracts the live 24-Hour Vedic Muhurat Clock SVG and timing windows directly
from divyamangalam.com (via scripts/fetch_divyamangalam_panchang.js) and renders
transparent multi-mode clock dial overlays (all, shubh_focus, ashubh_focus)
plus live rotating pointer needle & frosted center hub for daily Reels.
"""

from __future__ import annotations

import datetime
import json
import math
import os
import re
import shutil
import subprocess
import tempfile
from typing import Any

from PIL import Image, ImageDraw, ImageFont

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

SHUBH_IDS = {"brahma", "abhijit", "vijaya", "amrit", "godhuli", "nishita"}
ASHUBH_IDS = {"rahu", "yama", "gulika"}


def fetch_website_clock_bundle(date_str: str | None = None, city: str = "nellore") -> dict[str, Any]:
    """Run live website clock extractor via Node.js (live divyamangalam.com with local fallback)."""
    if not date_str:
        ist_now = datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=5, minutes=30)
        date_str = ist_now.strftime("%Y-%m-%d")

    js_script = os.path.join(BASE_DIR, "scripts", "fetch_divyamangalam_panchang.js")
    if not os.path.exists(js_script):
        raise FileNotFoundError(f"Missing live extractor: {js_script}")

    out = subprocess.check_output(
        ["node", js_script, date_str, city],
        cwd=BASE_DIR,
        text=True,
        encoding="utf-8",
        timeout=30,
    )
    return json.loads(out)


def _style_website_svg_for_mode(raw_svg: str, mode: str = "all") -> str:
    """
    Tune extracted divyamangalam.com SVG viewBox so outer hour text ('06:00', '18:00')
    never clips, and apply crisp visual spotlighting for 'all', 'shubh', or 'ashubh' modes.
    """
    # Expand viewBox cleanly around 500x500 -> exact square -46 -46 592 592 so center (250,250) stays exact 50%/50%
    svg = raw_svg.replace('viewBox="0 0 500 500"', 'viewBox="-46 -46 592 592"')
    if 'viewBox="-46 -46' not in svg:
        svg = re.sub(r'viewBox="[^"]+"', 'viewBox="-46 -46 592 592"', svg, count=1)

    # Brighten outer hour numerals against dark Reels canvas & clear cardinal ticks completely
    svg = (
        svg.replace('fill="#4338CA"', 'fill="#C7D2FE"')
           .replace('fill="#E65100"', 'fill="#FDBA74"')
           .replace('x="494.0" y="250.0"', 'x="506.0" y="250.0"')
           .replace('x="6.0" y="250.0"', 'x="-6.0" y="250.0"')
           .replace('x="250.0" y="6.0"', 'x="250.0" y="-4.0"')
           .replace('x="250.0" y="494.0"', 'x="250.0" y="504.0"')
    )
    inline_style = (
        '<style>'
        '.vc-hour-text { font-family: "Segoe UI", "Noto Sans", Arial, sans-serif; font-size: 12.5px; font-weight: 800; text-anchor: middle; dominant-baseline: central; }'
        '</style>'
    )
    svg = svg.replace("<defs>", inline_style + "<defs>", 1)

    if mode == "all":
        return svg

    def _restyle_path(match: re.Match[str]) -> str:
        tag = match.group(0)
        id_m = re.search(r'data-id="([^"]+)"', tag)
        if not id_m:
            return tag
        seg_id = id_m.group(1)
        is_target = (seg_id in SHUBH_IDS) if mode == "shubh" else (seg_id in ASHUBH_IDS)
        if is_target:
            tag = re.sub(r'fill-opacity="[^"]*"', 'fill-opacity="0.96"', tag)
            tag = re.sub(r'stroke-width="[^"]*"', 'stroke-width="2.6"', tag)
            tag = re.sub(r'stroke="[^"]*"', 'stroke="#FFFFFF"', tag)
        else:
            tag = re.sub(r'fill-opacity="[^"]*"', 'fill-opacity="0.16"', tag)
            tag = re.sub(r'stroke-width="[^"]*"', 'stroke-width="0.6"', tag)
        return tag

    return re.sub(r'<path\b[^>]*class="vc-arc-segment[^"]*"[^>]*>', _restyle_path, svg)


def _find_headless_browser() -> str | None:
    candidates = [
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
        shutil.which("google-chrome") or "",
        shutil.which("chromium") or "",
        shutil.which("chromium-browser") or "",
        shutil.which("microsoft-edge") or "",
    ]
    for c in candidates:
        if c and os.path.exists(c):
            return c
    return None


def _render_svg_to_png(svg_markup: str, out_png: str, size: int = 860) -> bool:
    """Rasterize extracted SVG markup cleanly with transparent outside corners."""
    with tempfile.TemporaryDirectory() as td:
        svg_path = os.path.join(td, "clock.svg")
        with open(svg_path, "w", encoding="utf-8") as f:
            f.write(svg_markup)

        # 1. Fast SVG rasterizer on Linux / CI if librsvg2-bin is installed
        rsvg = shutil.which("rsvg-convert")
        if rsvg:
            try:
                subprocess.run(
                    [rsvg, "-w", str(size), "-h", str(size), "-o", out_png, svg_path],
                    check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=15
                )
                if os.path.exists(out_png):
                    return True
            except Exception:
                pass

        # 2. Headless Chrome / Edge HTML screenshot with transparent background
        browser = _find_headless_browser()
        if browser:
            html_path = os.path.join(td, "clock.html")
            html = (
                "<!doctype html><html><head><meta charset='utf-8'><style>"
                f"html,body{{margin:0;padding:0;width:{size}px;height:{size}px;background:transparent;"
                "display:flex;align-items:center;justify-content:center;overflow:hidden;}}"
                f"svg{{width:{size}px;height:{size}px;overflow:visible;}}"
                "</style></head><body>" + svg_markup + "</body></html>"
            )
            with open(html_path, "w", encoding="utf-8") as f:
                f.write(html)
            try:
                subprocess.run(
                    [
                        browser,
                        "--headless=new",
                        "--disable-gpu",
                        "--hide-scrollbars",
                        "--default-background-color=00000000",
                        f"--window-size={size},{size}",
                        f"--screenshot={out_png}",
                        f"file:///{html_path.replace(os.sep, '/')}",
                    ],
                    check=True,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    timeout=20,
                )
                if os.path.exists(out_png):
                    return True
            except Exception:
                pass
    return False


def _render_pillow_fallback_dial(clock_info: dict[str, Any], out_png: str, size: int = 860, mode: str = "all") -> None:
    """Pure Pillow 2x supersampled replica matching vedic-clock.js ivory/gold styling."""
    S = 2
    W = size * S
    img = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img, "RGBA")
    cx = cy = W // 2
    scale = W / 592.0
    r_outer = 230.0 * scale
    r_out = 215.0 * scale
    r_in = 145.0 * scale

    draw.ellipse([cx - r_outer, cy - r_outer, cx + r_outer, cy + r_outer], fill=(250, 246, 238, 255), outline=(212, 160, 23, 180), width=4 * S)

    sr_deg = (clock_info["sunrise_h"] % 24.0) * 15.0 - 90.0
    ss_deg = (clock_info["sunset_h"] % 24.0) * 15.0 - 90.0
    if ss_deg < sr_deg:
        ss_deg += 360.0
    draw.pieslice([cx - r_out, cy - r_out, cx + r_out, cy + r_out], start=0, end=360, fill=(30, 27, 75, 22))
    draw.pieslice([cx - r_out, cy - r_out, cx + r_out, cy + r_out], start=sr_deg, end=ss_deg, fill=(254, 243, 199, 120))

    for seg in clock_info.get("segments", []):
        is_target = mode == "all" or ((seg["id"] in SHUBH_IDS) if mode == "shubh" else (seg["id"] in ASHUBH_IDS))
        alpha = 235 if is_target else 42
        a1 = (seg["start_h"] % 24.0) * 15.0 - 90.0
        a2 = (seg["end_h"] % 24.0) * 15.0 - 90.0
        if a2 < a1:
            a2 += 360.0
        col = seg["color"].lstrip("#")
        rgb = tuple(int(col[i:i+2], 16) for i in (0, 2, 4))
        draw.pieslice([cx - r_out, cy - r_out, cx + r_out, cy + r_out], start=a1, end=a2, fill=(*rgb, alpha), outline=(255, 255, 255, 220 if is_target else 70), width=2 * S)

    draw.ellipse([cx - r_in, cy - r_in, cx + r_in, cy + r_in], fill=(250, 246, 238, 255), outline=(212, 160, 23, 160), width=2 * S)
    for hr, lbl, col in [(0, "00:00", (199, 210, 254, 255)), (3, "3AM", (199, 210, 254, 255)), (6, "06:00", (253, 186, 116, 255)), (9, "9AM", (253, 186, 116, 255)), (12, "12PM", (253, 186, 116, 255)), (15, "3PM", (253, 186, 116, 255)), (18, "18:00", (253, 186, 116, 255)), (21, "9PM", (199, 210, 254, 255))]:
        ang = math.radians(hr * 15.0)
        lx = cx + 258.0 * scale * math.sin(ang)
        ly = cy - 258.0 * scale * math.cos(ang)
        draw.text((lx, ly), lbl, fill=col, anchor="mm")
    img.resize((size, size), Image.Resampling.LANCZOS).save(out_png)


def extract_clock_dials_for_date(date_str: str | None = None, city: str = "nellore", out_dir: str | None = None, dial_size: int = 760) -> tuple[dict[str, Any], dict[str, Image.Image]]:
    """
    Extract canonical Panchang + 3 transparent RGBA website clock dials ('all', 'shubh', 'ashubh')
    from divyamangalam.com. Returns (full_bundle_dict, {'all': Image, 'shubh': Image, 'ashubh': Image}).
    """
    bundle = fetch_website_clock_bundle(date_str=date_str, city=city)
    clock_info = bundle["clock"]
    raw_svg = clock_info["svg"]

    tmp_ctx = tempfile.TemporaryDirectory() if out_dir is None else None
    target_dir = out_dir if out_dir is not None else tmp_ctx.name
    os.makedirs(target_dir, exist_ok=True)

    dials: dict[str, Image.Image] = {}
    try:
        for mode in ("all", "shubh", "ashubh"):
            out_png = os.path.join(target_dir, f"website_clock_{date_str}_{mode}.png")
            styled_svg = _style_website_svg_for_mode(raw_svg, mode=mode)
            if not _render_svg_to_png(styled_svg, out_png, size=dial_size):
                _render_pillow_fallback_dial(clock_info, out_png, size=dial_size, mode=mode)
            dials[mode] = Image.open(out_png).convert("RGBA")
    finally:
        if tmp_ctx is not None:
            tmp_ctx.cleanup()

    return bundle, dials


def draw_live_needle_and_hub(
    canvas: Image.Image,
    dial_cx: int,
    dial_cy: int,
    dial_size: int,
    pointer_hour_dec: float,
    hub_time_label: str,
    hub_status_label: str,
    badge_bg: tuple[int, int, int, int],
    badge_fg: tuple[int, int, int, int],
    sun_label: str,
    font_bold_path: str,
    font_reg_path: str,
) -> None:
    """
    Draw the sweeping orange-white Divya Mangalam clock pointer needle and frosted
    white center medallion directly over the extracted website clock dial.
    """
    draw = ImageDraw.Draw(canvas, "RGBA")
    scale = dial_size / 592.0
    needle_len = 208.0 * scale
    ang = math.radians((pointer_hour_dec % 24.0) * 15.0)
    nx = dial_cx + needle_len * math.sin(ang)
    ny = dial_cy - needle_len * math.cos(ang)

    # Outer orange glow needle + crisp white core + tip circle (mirrors vedic-clock.js lines 566-575)
    draw.line([(dial_cx, dial_cy), (nx, ny)], fill=(255, 122, 41, 210), width=max(4, int(6 * scale)))
    draw.line([(dial_cx, dial_cy), (nx, ny)], fill=(255, 255, 255, 245), width=max(2, int(2.6 * scale)))
    tip_r = max(5, int(7.5 * scale))
    draw.ellipse([nx - tip_r, ny - tip_r, nx + tip_r, ny + tip_r], fill=(230, 81, 0, 255), outline=(255, 255, 255, 255), width=2)

    # Frosted ivory/white center hub matching .vc-center-hub (vedic-clock.css lines 269-333)
    hub_r = int(124.0 * scale)
    draw.ellipse(
        [dial_cx - hub_r, dial_cy - hub_r, dial_cx + hub_r, dial_cy + hub_r],
        fill=(255, 255, 255, 242),
        outline=(212, 160, 23, 215),
        width=max(2, int(3.0 * scale)),
    )

    try:
        f_time = ImageFont.truetype(font_bold_path, max(18, int(30 * scale)))
        f_badge = ImageFont.truetype(font_bold_path, max(12, int(15 * scale)))
        f_sun = ImageFont.truetype(font_reg_path, max(11, int(14 * scale)))
    except Exception:
        f_time = f_badge = f_sun = ImageFont.load_default()

    draw.text((dial_cx, dial_cy - int(28 * scale)), hub_time_label, fill=(24, 24, 27, 255), font=f_time, anchor="mm")

    bw = max(int(165 * scale), int(f_badge.getlength(hub_status_label) + 28))
    bh = int(30 * scale)
    by0 = dial_cy + int(4 * scale)
    draw.rounded_rectangle(
        [dial_cx - bw // 2, by0, dial_cx + bw // 2, by0 + bh],
        radius=bh // 2,
        fill=badge_bg,
        outline=badge_fg,
        width=2,
    )
    draw.text((dial_cx, by0 + bh // 2), hub_status_label, fill=badge_fg, font=f_badge, anchor="mm")
    draw.text((dial_cx, dial_cy + int(52 * scale)), sun_label, fill=(92, 84, 104, 255), font=f_sun, anchor="mm")


if __name__ == "__main__":
    import sys
    dt = sys.argv[1] if len(sys.argv) > 1 else None
    b, d = extract_clock_dials_for_date(dt)
    print(f"Extracted {b['date']} website clock ({b['clock']['origin']}): {len(b['clock']['segments'])} segments | dial size: {d['all'].size}")
