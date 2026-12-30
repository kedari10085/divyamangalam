#!/usr/bin/env python3
"""
Divya Mangalam — Sabarimala Temple Reopening (Dec 30, 2026) Malayalam Reel & Thumbnail Renderer

Creates:
  1. Vertical 9:16 Thumbnail (1080x1920):
     images/sabarimala_reopening_ayyappa_2026-12-30_thumbnail.jpg
  2. Landscape 16:9 Thumbnail (1280x720) for YouTube:
     images/sabarimala_reopening_ayyappa_2026-12-30_yt_thumb.jpg
  3. Vertical 9:16 Reel / YouTube Short (1080x1920, 30 fps, 36s, H.264 + AAC):
     images/sabarimala_reopening_ayyappa_2026-12-30_reel.mp4
     Featuring Swamiye Saranam Ayyappa background song, smooth Ken Burns motion,
     crossfade transitions, subtle floating golden divine particles, and crisp
     HarfBuzz-shaped Malayalam typography via Pillow (raqm).
"""

import math
import os
import random
import subprocess
import sys
import tempfile

from PIL import Image, ImageDraw, ImageFilter, ImageFont

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SCENES_DIR = os.path.join(BASE_DIR, "images", "sabarimala_reopening_2026_12_30_scenes")
AUDIO_FILE = os.path.join(BASE_DIR, "audio", "swamiye_saranam_ayyappa_5min.mp3")

OUT_THUMB_VERTICAL = os.path.join(BASE_DIR, "images", "sabarimala_reopening_ayyappa_2026-12-30_thumbnail.jpg")
OUT_THUMB_YT = os.path.join(BASE_DIR, "images", "sabarimala_reopening_ayyappa_2026-12-30_yt_thumb.jpg")
OUT_VIDEO = os.path.join(BASE_DIR, "images", "sabarimala_reopening_ayyappa_2026-12-30_reel.mp4")

# Fonts (installed via fonts-noto-core)
FONT_ML_SERIF_BOLD = "/usr/share/fonts/truetype/noto/NotoSerifMalayalam-Bold.ttf"
FONT_ML_SANS_BOLD = "/usr/share/fonts/truetype/noto/NotoSansMalayalam-Bold.ttf"
FONT_ML_SANS_REG = "/usr/share/fonts/truetype/noto/NotoSansMalayalam-Regular.ttf"
FONT_LATIN_BOLD = "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf"
FONT_LATIN_SERIF_BOLD = "/usr/share/fonts/truetype/noto/NotoSerif-Bold.ttf"

W, H = 1080, 1920
FPS = 30
AUDIO_START_SEC = 10.5
TOTAL_DURATION = 36.0
XFADE = 1.0  # Crossfade overlap in seconds

# Color palette — Sacred Gold, Saffron, Deep Twilight Indigo
GOLD_BRIGHT = (255, 224, 118, 255)
GOLD_RICH = (245, 189, 65, 255)
CREAM = (255, 248, 225, 255)
SAFFRON = (255, 148, 42, 255)
DEEP_MAROON = (52, 12, 16, 220)
DARK_BG = (12, 8, 20, 210)
SHADOW_COLOR = (0, 0, 0, 220)


def load_font(path, size):
    return ImageFont.truetype(path, size, layout_engine=ImageFont.Layout.RAQM)


def cover_crop(img: Image.Image, target_w: int, target_h: int, anchor_y: float = 0.5) -> Image.Image:
    src_w, src_h = img.size
    scale = max(target_w / src_w, target_h / src_h)
    new_w, new_h = int(round(src_w * scale)), int(round(src_h * scale))
    resized = img.resize((new_w, new_h), Image.Resampling.LANCZOS)
    left = (new_w - target_w) // 2
    top = int((new_h - target_h) * anchor_y)
    top = max(0, min(top, new_h - target_h))
    return resized.crop((left, top, left + target_w, top + target_h))


def draw_vertical_gradient(overlay: Image.Image, y_start: int, y_end: int, alpha_start: int, alpha_end: int, rgb=(10, 6, 18)):
    grad = Image.new("RGBA", overlay.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(grad)
    span = max(1, y_end - y_start)
    for y in range(y_start, y_end):
        t = (y - y_start) / span
        a = int(alpha_start + (alpha_end - alpha_start) * (t ** 1.25))
        draw.line([(0, y), (overlay.width, y)], fill=(rgb[0], rgb[1], rgb[2], max(0, min(255, a))))
    overlay.alpha_composite(grad)


def split_script_runs(text: str):
    """Split text into contiguous runs of (is_malayalam, substring)."""
    runs = []
    if not text:
        return runs
    def is_ml(ch):
        cp = ord(ch)
        return 0x0D00 <= cp <= 0x0D7F or ch == "\u200c" or ch == "\u200d"
    cur_ml = is_ml(text[0])
    buf = [text[0]]
    for ch in text[1:]:
        ml = is_ml(ch)
        # Keep spaces attached to the current run for clean kerning
        if ch == " " or ml == cur_ml:
            buf.append(ch)
        else:
            runs.append((cur_ml, "".join(buf)))
            cur_ml = ml
            buf = [ch]
    runs.append((cur_ml, "".join(buf)))
    return runs


def measure_mixed_text(draw, text: str, font_ml, font_latin):
    total_w = 0
    max_above = 0
    max_below = 0
    for is_ml, seg in split_script_runs(text):
        f = font_ml if is_ml else font_latin
        bb = draw.textbbox((0, 0), seg, font=f)
        # Use advance width via textlength for seamless run joining
        total_w += draw.textlength(seg, font=f)
        max_above = max(max_above, -bb[1])
        max_below = max(max_below, bb[3])
    # Fallback height if text is empty
    return total_w, max_above + max_below, max_above


def _render_mixed_runs(draw, x, y, text, font_ml, font_latin, fill):
    cx = x
    for is_ml, seg in split_script_runs(text):
        f = font_ml if is_ml else font_latin
        draw.text((cx, y), seg, font=f, fill=fill)
        cx += draw.textlength(seg, font=f)


def draw_centered_text(draw_target: Image.Image, y: int, text: str, font, fill=CREAM, shadow_offset=4, glow=False, glow_color=(255, 175, 45, 150), font_latin=None, max_width: int = W - 128):
    if font_latin is None:
        font_latin = load_font(FONT_LATIN_BOLD, max(16, int(font.size * 0.96)))

    tmp_draw = ImageDraw.Draw(draw_target)
    tw, th, _ = measure_mixed_text(tmp_draw, text, font, font_latin)

    # Auto-shrink slightly if wider than safe frame margin
    if tw > max_width:
        scale = max_width / tw
        font = load_font(font.path, max(18, int(font.size * scale)))
        font_latin = load_font(font_latin.path, max(16, int(font_latin.size * scale)))
        tw, th, _ = measure_mixed_text(tmp_draw, text, font, font_latin)

    x = (draw_target.width - tw) / 2.0

    if glow:
        glow_layer = Image.new("RGBA", draw_target.size, (0, 0, 0, 0))
        _render_mixed_runs(ImageDraw.Draw(glow_layer), x, y, text, font, font_latin, glow_color)
        glow_layer = glow_layer.filter(ImageFilter.GaussianBlur(radius=12))
        draw_target.alpha_composite(glow_layer)

    shadow_layer = Image.new("RGBA", draw_target.size, (0, 0, 0, 0))
    _render_mixed_runs(ImageDraw.Draw(shadow_layer), x + shadow_offset, y + shadow_offset, text, font, font_latin, (0, 0, 0, 230))
    shadow_layer = shadow_layer.filter(ImageFilter.GaussianBlur(radius=4))
    draw_target.alpha_composite(shadow_layer)

    _render_mixed_runs(ImageDraw.Draw(draw_target), x, y, text, font, font_latin, fill)
    return int(y + th)


def draw_pill_badge(overlay: Image.Image, y: int, text: str, font, text_color=GOLD_BRIGHT, bg_color=(32, 12, 14, 215), border_color=GOLD_RICH, pad_x=34, pad_y=14, font_latin=None, max_width: int = W - 110):
    if font_latin is None:
        font_latin = load_font(FONT_LATIN_BOLD, max(16, int(font.size * 0.94)))
    d = ImageDraw.Draw(overlay)
    tw, th, _ = measure_mixed_text(d, text, font, font_latin)
    if tw + pad_x * 2 > max_width:
        scale = (max_width - pad_x * 2) / tw
        font = load_font(font.path, max(18, int(font.size * scale)))
        font_latin = load_font(font_latin.path, max(16, int(font_latin.size * scale)))
        tw, th, _ = measure_mixed_text(d, text, font, font_latin)
    box_w = tw + pad_x * 2
    box_h = th + pad_y * 2 + 8
    x0 = (overlay.width - box_w) / 2.0
    y0 = y
    d.rounded_rectangle([x0, y0, x0 + box_w, y0 + box_h], radius=box_h // 2, fill=bg_color, outline=border_color, width=3)
    # Compute visual vertical center using reference bounding box across runs
    tx = x0 + pad_x
    ty = y0 + pad_y - 2
    _render_mixed_runs(d, tx, ty, text, font, font_latin, text_color)
    return int(y0 + box_h)


def draw_ornamental_divider(overlay: Image.Image, y: int, half_width: int = 230, color=GOLD_RICH):
    d = ImageDraw.Draw(overlay)
    cx = overlay.width // 2
    # Center diamond
    r = 9
    d.polygon([(cx, y - r), (cx + r + 3, y), (cx, y + r), (cx - r - 3, y)], fill=GOLD_BRIGHT)
    # Tapered lines left and right
    d.line([(cx - half_width, y), (cx - 24, y)], fill=color, width=3)
    d.line([(cx + 24, y), (cx + half_width, y)], fill=color, width=3)
    # Small side dots
    d.ellipse([cx - half_width - 5, y - 4, cx - half_width + 3, y + 4], fill=GOLD_BRIGHT)
    d.ellipse([cx + half_width - 3, y - 4, cx + half_width + 5, y + 4], fill=GOLD_BRIGHT)


def draw_frame_border(overlay: Image.Image, margin: int = 28):
    d = ImageDraw.Draw(overlay)
    d.rounded_rectangle(
        [margin, margin, overlay.width - margin, overlay.height - margin],
        radius=26,
        outline=(245, 189, 65, 145),
        width=3,
    )
    # Subtle inner hairline
    d.rounded_rectangle(
        [margin + 10, margin + 10, overlay.width - margin - 10, overlay.height - margin - 10],
        radius=20,
        outline=(255, 224, 118, 70),
        width=1,
    )


def build_brand_header(overlay: Image.Image, top_y: int = 58):
    f_brand = load_font(FONT_LATIN_BOLD, 25)
    draw_pill_badge(
        overlay,
        y=top_y,
        text="DIVYA MANGALAM  •  DIVYAMANGALAM.COM",
        font=f_brand,
        text_color=GOLD_BRIGHT,
        bg_color=(20, 10, 18, 200),
        border_color=(245, 189, 65, 190),
        pad_x=30,
        pad_y=12,
    )


def build_watermark_footer(overlay: Image.Image, bottom_y: int = 1835):
    f_wm = load_font(FONT_LATIN_BOLD, 24)
    draw_centered_text(
        overlay,
        bottom_y,
        "YouTube: @divyamangalaminfo   •   Instagram: @divyamangalam.info",
        font=f_wm,
        fill=(255, 232, 165, 215),
        shadow_offset=2,
    )


def build_overlay_scene_1() -> Image.Image:
    """Sabarimala Temple Reopening — Opening Scene (0s – 12s)"""
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw_vertical_gradient(ov, 0, 560, 225, 0, rgb=(10, 10, 24))
    draw_vertical_gradient(ov, 1340, H, 0, 240, rgb=(14, 7, 12))
    draw_frame_border(ov)
    build_brand_header(ov, 64)

    f_title = load_font(FONT_ML_SERIF_BOLD, 74)
    f_sub = load_font(FONT_ML_SANS_BOLD, 48)
    f_date = load_font(FONT_ML_SANS_BOLD, 34)
    f_eng = load_font(FONT_LATIN_BOLD, 28)

    y = draw_centered_text(ov, 152, "സ്വാമിയേ ശരണമയ്യപ്പാ", f_title, fill=GOLD_BRIGHT, glow=True)
    draw_ornamental_divider(ov, y + 34, half_width=240)
    y = draw_centered_text(ov, y + 66, "ശബരിമല തിരുനട തുറക്കുന്നു", f_sub, fill=CREAM, shadow_offset=4)
    draw_centered_text(ov, y + 32, "ഡിസംബർ 30, 2026  •  വൈകിട്ട് 5:00 PM IST", f_date, fill=GOLD_RICH, shadow_offset=3)

    # Bottom banner
    draw_pill_badge(
        ov,
        y=1620,
        text="മകരവിളക്ക് മഹോത്സവം 2026 – 2027",
        font=load_font(FONT_ML_SANS_BOLD, 38),
        text_color=GOLD_BRIGHT,
        bg_color=(56, 14, 14, 225),
        border_color=GOLD_RICH,
        pad_x=38,
        pad_y=18,
    )
    draw_centered_text(ov, 1742, "SABARIMALA TEMPLE REOPENS FOR MAKARAVILAKKU", f_eng, fill=CREAM, shadow_offset=3)
    build_watermark_footer(ov, 1836)
    return ov


def build_overlay_scene_2() -> Image.Image:
    """Lord Ayyappa Blessing Devotees Watching This Reel (11s – 25.5s)"""
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw_vertical_gradient(ov, 0, 390, 215, 0, rgb=(22, 10, 10))
    draw_vertical_gradient(ov, 1360, H, 0, 245, rgb=(22, 8, 10))
    draw_frame_border(ov)
    build_brand_header(ov, 64)

    f_top = load_font(FONT_ML_SERIF_BOLD, 56)
    f_bless_1 = load_font(FONT_ML_SANS_BOLD, 38)
    f_bless_2 = load_font(FONT_ML_SERIF_BOLD, 42)
    f_eng = load_font(FONT_LATIN_BOLD, 25)

    y = draw_centered_text(ov, 152, "ശ്രീ അയ്യപ്പസ്വാമിയുടെ അനുഗ്രഹം", f_top, fill=GOLD_BRIGHT, glow=True)
    draw_ornamental_divider(ov, y + 26, half_width=220)

    # Bottom translucent blessing card (keeps Lord Ayyappa's face, Chin-Mudra & lotus unobstructed)
    card_top = 1520
    card_bottom = 1796
    card = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    cd = ImageDraw.Draw(card)
    cd.rounded_rectangle([58, card_top, W - 58, card_bottom], radius=26, fill=(28, 10, 12, 212), outline=GOLD_RICH, width=3)
    ov.alpha_composite(card)

    by = draw_centered_text(ov, card_top + 28, "ഈ റീൽ ദർശിക്കുന്ന ഏവർക്കും", f_bless_1, fill=CREAM, shadow_offset=3)
    by = draw_centered_text(ov, by + 20, "സ്വാമി അയ്യപ്പന്റെ പൂർണ്ണ അനുഗ്രഹവും", f_bless_2, fill=GOLD_BRIGHT, glow=True)
    by = draw_centered_text(ov, by + 20, "ഐശ്വര്യവും ആരോഗ്യവും ഉണ്ടാകട്ടെ!", f_bless_2, fill=GOLD_BRIGHT, shadow_offset=3)
    draw_centered_text(ov, by + 22, "MAY LORD AYYAPPA BLESS ALL WHO WATCH THIS REEL", f_eng, fill=(255, 232, 180, 230), shadow_offset=2)

    build_watermark_footer(ov, 1836)
    return ov


def build_overlay_scene_3() -> Image.Image:
    """Makara Jyothi & Virtual-Q Info / Call to Action (24.5s – 36s)"""
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw_vertical_gradient(ov, 0, 520, 230, 0, rgb=(10, 12, 28))
    draw_vertical_gradient(ov, 1340, H, 0, 240, rgb=(12, 8, 20))
    draw_frame_border(ov)
    build_brand_header(ov, 64)

    f_title = load_font(FONT_ML_SERIF_BOLD, 68)
    f_sub = load_font(FONT_ML_SANS_BOLD, 42)
    f_info = load_font(FONT_ML_SANS_BOLD, 30)
    f_cta = load_font(FONT_ML_SANS_BOLD, 36)
    f_eng = load_font(FONT_LATIN_BOLD, 25)

    y = draw_centered_text(ov, 152, "മകരജ്യോതി  •  ജനുവരി 14, 2027", f_title, fill=GOLD_BRIGHT, glow=True, max_width=W - 140)
    draw_ornamental_divider(ov, y + 32, half_width=240)
    y = draw_centered_text(ov, y + 62, "സ്വാമി ശരണം! അയ്യപ്പ ശരണം!", f_sub, fill=CREAM, shadow_offset=3)
    draw_centered_text(ov, y + 26, "MAKARA JYOTHI  •  THIRUVABHARANAM JAN 12", f_eng, fill=GOLD_RICH, shadow_offset=2)

    # Bottom info card + comment CTA
    draw_pill_badge(
        ov,
        y=1560,
        text="കമന്റ് ചെയ്യൂ:  സ്വാമിയേ ശരണമയ്യപ്പാ!",
        font=f_cta,
        text_color=GOLD_BRIGHT,
        bg_color=(56, 16, 12, 228),
        border_color=GOLD_BRIGHT,
        pad_x=38,
        pad_y=18,
    )
    draw_centered_text(ov, 1682, "വെർച്വൽ ക്യൂ നിർബന്ധം: sabarimalaonline.org", f_info, fill=CREAM, shadow_offset=3)
    draw_centered_text(ov, 1744, "Follow & Subscribe for Daily Sanctum Darshan", f_eng, fill=(255, 226, 150, 235), shadow_offset=2)
    build_watermark_footer(ov, 1836)
    return ov


def render_vertical_thumbnail():
    base = Image.open(os.path.join(SCENES_DIR, "scene_1_temple_reopening.jpg")).convert("RGBA")
    img = cover_crop(base, W, H, anchor_y=0.45)

    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw_vertical_gradient(ov, 0, 620, 235, 0, rgb=(10, 10, 24))
    draw_vertical_gradient(ov, 1300, H, 0, 245, rgb=(18, 7, 10))
    draw_frame_border(ov)
    build_brand_header(ov, 64)

    f_title = load_font(FONT_ML_SERIF_BOLD, 80)
    f_sub = load_font(FONT_ML_SANS_BOLD, 54)
    f_pill = load_font(FONT_ML_SANS_BOLD, 38)
    f_eng = load_font(FONT_LATIN_BOLD, 30)

    y = draw_centered_text(ov, 156, "സ്വാമിയേ ശരണമയ്യപ്പാ", f_title, fill=GOLD_BRIGHT, glow=True)
    draw_ornamental_divider(ov, y + 36, half_width=260)
    y = draw_centered_text(ov, y + 72, "ശബരിമല തിരുനട തുറക്കുന്നു", f_sub, fill=CREAM, shadow_offset=5)
    y = draw_pill_badge(
        ov,
        y=y + 42,
        text="ഡിസംബർ 30, 2026  •  5:00 PM IST",
        font=f_pill,
        text_color=GOLD_BRIGHT,
        bg_color=(56, 14, 14, 228),
        border_color=GOLD_BRIGHT,
        pad_x=38,
        pad_y=16,
    )

    draw_centered_text(ov, 1568, "മകരവിളക്ക് മഹോത്സവം 2026 – 2027", load_font(FONT_ML_SERIF_BOLD, 48), fill=GOLD_BRIGHT, glow=True, max_width=W - 140)
    draw_centered_text(ov, 1656, "ഈ റീൽ ദർശിക്കുന്ന ഏവർക്കും സ്വാമിയുടെ അനുഗ്രഹം!", load_font(FONT_ML_SANS_BOLD, 33), fill=CREAM, shadow_offset=3, max_width=W - 140)
    draw_centered_text(ov, 1738, "SABARIMALA REOPENING  •  SPECIAL DARSHAN", f_eng, fill=GOLD_RICH, shadow_offset=2)
    build_watermark_footer(ov, 1836)

    img.alpha_composite(ov)
    img.convert("RGB").save(OUT_THUMB_VERTICAL, quality=94, optimize=True)
    print(f"Saved vertical thumbnail: {OUT_THUMB_VERTICAL}")


def render_youtube_landscape_thumbnail():
    """1280x720 split composition: glowing Sabarimala temple (left) + blessing Lord Ayyappa (right)."""
    tw, th = 1280, 720
    canvas = Image.new("RGBA", (tw, th), (12, 8, 18, 255))

    temple = Image.open(os.path.join(SCENES_DIR, "scene_1_temple_reopening.jpg")).convert("RGBA")
    ayyappa = Image.open(os.path.join(SCENES_DIR, "scene_2_ayyappa_blessing.jpg")).convert("RGBA")

    left_w = 720
    right_w = tw - left_w + 80
    left_img = cover_crop(temple, left_w, th, anchor_y=0.52)
    right_img = cover_crop(ayyappa, right_w, th, anchor_y=0.35)

    canvas.paste(left_img, (0, 0))

    # Feather blend edge on right_img
    mask = Image.new("L", (right_w, th), 255)
    md = ImageDraw.Draw(mask)
    blend_w = 140
    for x in range(blend_w):
        md.line([(x, 0), (x, th)], fill=int(255 * (x / blend_w)))
    canvas.paste(right_img, (tw - right_w, 0), mask)

    # Dark left/bottom gradient for legible Malayalam title
    ov = Image.new("RGBA", (tw, th), (0, 0, 0, 0))
    grad = Image.new("RGBA", (tw, th), (0, 0, 0, 0))
    gd = ImageDraw.Draw(grad)
    for x in range(0, 760):
        a = int(205 * (1 - x / 760) ** 1.35)
        gd.line([(x, 0), (x, th)], fill=(12, 6, 16, a))
    ov.alpha_composite(grad)
    draw_vertical_gradient(ov, 500, th, 0, 215, rgb=(12, 6, 14))

    d = ImageDraw.Draw(ov)
    d.rounded_rectangle([16, 16, tw - 16, th - 16], radius=18, outline=(245, 189, 65, 180), width=3)

    f_badge = load_font(FONT_LATIN_BOLD, 22)
    f_ml_big = load_font(FONT_ML_SERIF_BOLD, 62)
    f_ml_mid = load_font(FONT_ML_SANS_BOLD, 44)
    f_ml_date = load_font(FONT_ML_SANS_BOLD, 32)
    f_lat_date = load_font(FONT_LATIN_BOLD, 30)
    f_eng = load_font(FONT_LATIN_BOLD, 24)

    # Top-left pill
    d.rounded_rectangle([42, 42, 490, 92], radius=25, fill=(46, 14, 14, 225), outline=GOLD_RICH, width=2)
    d.text((68, 53), "DIVYA MANGALAM  •  DEC 30, 2026", font=f_badge, fill=GOLD_BRIGHT)

    # Left-aligned mixed-script title stack with crisp shadows
    def txt(x, y, s, f_ml, c, f_lat=None):
        if f_lat is None:
            f_lat = load_font(FONT_LATIN_BOLD, max(16, int(f_ml.size * 0.94)))
        sl = Image.new("RGBA", (tw, th), (0, 0, 0, 0))
        _render_mixed_runs(ImageDraw.Draw(sl), x + 3, y + 4, s, f_ml, f_lat, (0, 0, 0, 235))
        sl = sl.filter(ImageFilter.GaussianBlur(radius=4))
        ov.alpha_composite(sl)
        _render_mixed_runs(ImageDraw.Draw(ov), x, y, s, f_ml, f_lat, c)

    txt(46, 155, "ശബരിമല", f_ml_big, GOLD_BRIGHT)
    txt(46, 240, "തിരുനട തുറക്കുന്നു", f_ml_mid, CREAM)
    txt(46, 330, "സ്വാമിയേ ശരണമയ്യപ്പാ", f_ml_mid, GOLD_RICH)
    txt(46, 425, "മകരവിളക്ക് മഹോത്സവം 2026–27", f_ml_date, CREAM, f_lat=f_lat_date)
    txt(46, 480, "വൈകിട്ട് 5:00 PM IST", f_ml_date, GOLD_BRIGHT, f_lat=f_lat_date)
    txt(46, 635, "divyamangalam.com  •  Swamiye Saranam Ayyappa", f_eng, (255, 232, 165, 240), f_lat=f_eng)

    canvas.alpha_composite(ov)
    canvas.convert("RGB").save(OUT_THUMB_YT, quality=94, optimize=True)
    print(f"Saved landscape YouTube thumbnail: {OUT_THUMB_YT}")


def generate_golden_particles_video(out_path: str, duration: float = TOTAL_DURATION):
    """Generates a 30fps black-background golden ember/bokeh video for screen blending."""
    rng = random.Random(108)
    num_particles = 58
    particles = []
    for _ in range(num_particles):
        particles.append({
            "x": rng.uniform(0, W),
            "y": rng.uniform(0, H),
            "r": rng.uniform(2.5, 8.5),
            "vy": rng.uniform(26, 78),
            "amp": rng.uniform(10, 32),
            "freq": rng.uniform(0.4, 1.3),
            "phase": rng.uniform(0, math.tau),
            "alpha": rng.uniform(95, 210),
        })

    total_frames = int(duration * FPS)
    # Render at half resolution (540x960) and upscale in ffmpeg for silky bokeh + speed
    pw, ph = W // 2, H // 2
    cmd = [
        "ffmpeg", "-y", "-v", "error",
        "-f", "rawvideo", "-vcodec", "rawvideo",
        "-s", f"{pw}x{ph}", "-pix_fmt", "rgb24", "-r", str(FPS),
        "-i", "-",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p",
        out_path,
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for fi in range(total_frames):
        t = fi / FPS
        frame = Image.new("RGB", (pw, ph), (0, 0, 0))
        d = ImageDraw.Draw(frame)
        for p in particles:
            px = (p["x"] + math.sin(t * p["freq"] + p["phase"]) * p["amp"]) % W
            py = (p["y"] - t * p["vy"]) % H
            pulse = 0.55 + 0.45 * math.sin(t * 2.2 + p["phase"])
            intensity = (p["alpha"] / 255.0) * pulse
            cx, cy = px / 2.0, py / 2.0
            r = p["r"] / 2.0
            # Soft outer halo
            hr = r * 2.6
            c_outer = (int(220 * intensity * 0.45), int(145 * intensity * 0.45), int(35 * intensity * 0.45))
            d.ellipse([cx - hr, cy - hr, cx + hr, cy + hr], fill=c_outer)
            # Warm glowing core
            c_core = (int(255 * intensity), int(218 * intensity), int(112 * intensity))
            d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=c_core)
        proc.stdin.write(frame.tobytes())
    proc.stdin.close()
    proc.wait()
    if proc.returncode != 0:
        raise RuntimeError("Failed to generate particle overlay video")
    print(f"Generated golden particles overlay: {out_path}")


def render_preview_frames(tmpdir: str, overlays: dict):
    """Save composite preview JPEGs of all 3 scenes for visual verification."""
    mapping = [
        ("scene_1_temple_reopening.jpg", overlays["s1"], "preview_scene_1.jpg", 0.5),
        ("scene_2_ayyappa_blessing.jpg", overlays["s2"], "preview_scene_2.jpg", 0.45),
        ("scene_3_makara_jyothi.jpg", overlays["s3"], "preview_scene_3.jpg", 0.5),
    ]
    for src_name, ov, out_name, ay in mapping:
        bg = cover_crop(Image.open(os.path.join(SCENES_DIR, src_name)).convert("RGBA"), W, H, anchor_y=ay)
        bg.alpha_composite(ov)
        out_p = os.path.join(tmpdir, out_name)
        bg.convert("RGB").save(out_p, quality=92)
    print(f"Saved preview frames to {tmpdir}")


def render_reel(preview_only: bool = False):
    os.makedirs(os.path.dirname(OUT_VIDEO), exist_ok=True)
    render_vertical_thumbnail()
    render_youtube_landscape_thumbnail()

    overlays = {
        "s1": build_overlay_scene_1(),
        "s2": build_overlay_scene_2(),
        "s3": build_overlay_scene_3(),
    }

    if preview_only:
        preview_dir = os.path.join(BASE_DIR, "images", "_preview_sabarimala")
        os.makedirs(preview_dir, exist_ok=True)
        render_preview_frames(preview_dir, overlays)
        return

    with tempfile.TemporaryDirectory() as tmpdir:
        # Prepare clean 1080x1920 base frames (upscaled slightly for smooth zoompan without jitter)
        src_specs = [
            ("s1", "scene_1_temple_reopening.jpg", 0.48, 12.0),   # 0 -> 12 (xfade at 11)
            ("s2", "scene_2_ayyappa_blessing.jpg", 0.42, 14.5),   # 11 -> 25.5 (xfade at 24.5)
            ("s3", "scene_3_makara_jyothi.jpg", 0.50, 11.5),      # 24.5 -> 36.0
        ]
        # Total = 12 + 14.5 + 11.5 - 2*1.0 = 36.0s

        clip_paths = []
        for key, filename, ay, dur in src_specs:
            # Upscale to 1440x2560 so zoompan is ultra-smooth
            bg = cover_crop(Image.open(os.path.join(SCENES_DIR, filename)).convert("RGB"), 1440, 2560, anchor_y=ay)
            bg_path = os.path.join(tmpdir, f"{key}_bg.jpg")
            bg.save(bg_path, quality=96)

            ov_path = os.path.join(tmpdir, f"{key}_ov.png")
            overlays[key].save(ov_path)

            clip_path = os.path.join(tmpdir, f"{key}_clip.mp4")
            frames = int(round(dur * FPS))

            if key == "s1":
                # Gentle push-in toward the illuminated temple & 18 golden steps
                z_expr = f"1.0+0.085*(on/{frames})"
                x_expr = "iw/2-(iw/zoom/2)"
                y_expr = f"ih*0.50-(ih/zoom/2)"
            elif key == "s2":
                # Slow reverent zoom-in focusing on Lord Ayyappa's blessing face & Chin-Mudra
                z_expr = f"1.0+0.09*(on/{frames})"
                x_expr = "iw/2-(iw/zoom/2)"
                y_expr = f"ih*(0.47-0.03*(on/{frames}))-(ih/zoom/2)"
            else:
                # Subtle pull-out revealing the pilgrims, temple & Makara Jyothi star
                z_expr = f"1.085-0.08*(on/{frames})"
                x_expr = "iw/2-(iw/zoom/2)"
                y_expr = f"ih*0.48-(ih/zoom/2)"

            vf = (
                f"[0:v]zoompan=z='{z_expr}':x='{x_expr}':y='{y_expr}':d={frames}:s={W}x{H}:fps={FPS},"
                f"eq=contrast=1.03:saturation=1.06[bg];"
                f"[1:v]format=rgba[ov];"
                f"[bg][ov]overlay=0:0:format=auto[v]"
            )
            cmd = [
                "ffmpeg", "-y", "-v", "error",
                "-i", bg_path,
                "-i", ov_path,
                "-filter_complex", vf,
                "-map", "[v]",
                "-t", f"{dur:.3f}",
                "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
                "-r", str(FPS),
                clip_path,
            ]
            print(f"Rendering {key} ({dur:.1f}s)...")
            subprocess.run(cmd, check=True)
            clip_paths.append((clip_path, dur))

        # Generate floating golden divine light particles
        particles_path = os.path.join(tmpdir, "particles.mp4")
        generate_golden_particles_video(particles_path, duration=TOTAL_DURATION)

        # Crossfade the 3 clips, screen-blend golden particles, fade in/out, mix Swamiye Saranam Ayyappa audio
        d1 = clip_paths[0][1]
        d2 = clip_paths[1][1]
        off1 = d1 - XFADE          # 11.0
        off2 = off1 + d2 - XFADE   # 24.5

        filter_complex = (
            f"[0:v][1:v]xfade=transition=fade:duration={XFADE}:offset={off1:.3f}[v01];"
            f"[v01][2:v]xfade=transition=fade:duration={XFADE}:offset={off2:.3f}[vbase];"
            f"[3:v]scale={W}:{H},format=gbrp[pg];"
            f"[vbase]format=gbrp[vg];"
            f"[vg][pg]blend=all_mode=screen:all_opacity=0.62,format=yuv420p,"
            f"fade=t=in:st=0:d=0.6,fade=t=out:st={TOTAL_DURATION - 1.2:.3f}:d=1.2[vout];"
            f"[4:a]volume=+3.0dB,alimiter=limit=0.95,"
            f"afade=t=in:st=0:d=0.8,afade=t=out:st={TOTAL_DURATION - 2.6:.3f}:d=2.6[aout]"
        )

        final_cmd = [
            "ffmpeg", "-y", "-v", "warning",
            "-i", clip_paths[0][0],
            "-i", clip_paths[1][0],
            "-i", clip_paths[2][0],
            "-i", particles_path,
            "-ss", f"{AUDIO_START_SEC}", "-t", f"{TOTAL_DURATION}", "-i", AUDIO_FILE,
            "-filter_complex", filter_complex,
            "-map", "[vout]", "-map", "[aout]",
            "-t", f"{TOTAL_DURATION}",
            "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
            "-movflags", "+faststart",
            OUT_VIDEO,
        ]
        print("Compositing final 36s Malayalam Reel with audio & golden particles...")
        subprocess.run(final_cmd, check=True)
        size_mb = os.path.getsize(OUT_VIDEO) / (1024 * 1024)
        print(f"SUCCESS! Rendered {OUT_VIDEO} ({size_mb:.2f} MB)")


if __name__ == "__main__":
    render_reel(preview_only="--preview" in sys.argv)
