#!/usr/bin/env python3
"""
Divya Mangalam — Dynamic Daily Vedic Calendar & Live Website Clock Engine
=========================================================================
Generates daily vertical (1080x1920, 24fps) Interactive Clock Reels where the
live 24-hour SVG dial from https://divyamangalam.com/vedic-clock.js is swept
stage-by-stage across 4 distinct voice-synced scenes:

  1. Dawn Overview   — Full 24h Website Clock, Day Theme, Deity, Tithi & Speciality
  2. Shubh Hours     — Clock spotlights Brahma / Abhijit / Vijaya / Amrit windows
  3. Ashubh Alert    — Clock spotlights Rahu Kaal / Yamagandam / Gulika + Disha Shool
  4. Wealth & Mantra — Investment verdicts, Best Window & Native Sanskrit Mantra

Per-weekday color palettes & clean OpenType WPF typography eliminate repetitive
wall-of-text frames and make daily Muhurat timing intuitive at a glance.
"""

from __future__ import annotations

import argparse
import datetime
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
from typing import Any

import imageio_ffmpeg
for _mod, _pkg in [("numpy", "numpy"), ("edge_tts", "edge-tts"), ("astral", "astral"), ("bs4", "beautifulsoup4"), ("requests", "requests")]:
    try:
        __import__(_mod)
    except ImportError:
        subprocess.run([sys.executable, "-m", "pip", "install", "-q", _pkg], check=False)
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

import extract_website_vedic_clock as _evc
import fetch_live_panchang as _flp
import ui_canvas_helper as _uch

try:
    from cinema_engine import detect_best_video_encoder
except Exception:
    def detect_best_video_encoder(ffmpeg_exe: str) -> list[str]:
        return ["-c:v", "libx264", "-preset", "medium", "-crf", "20"]


# Keyed by Python date.weekday(): 0=Mon .. 6=Sun
WEEKDAY_THEMES: dict[int, dict[str, Any]] = {
    0: {
        "day": "Monday",
        "vara": "Somavara",
        "deity_key": "shiva",
        "deity_name": "Lord Shiva (Someshwara)",
        "art_file": "shiva_kailash.jpg",
        "mantra": "॥ ॐ नमः शिवाय ॥",
        "mantra_translit": "Om Namah Shivaya",
        "remedy": "Offer bilva leaves or raw milk with calm devotion.",
        "bg_top": (10, 18, 42),
        "bg_bot": (18, 38, 72),
        "card_fill": (12, 22, 48, 226),
        "accent": (56, 189, 248, 255),
        "accent_soft": (186, 230, 253, 255),
        "halo_rgb": (56, 189, 248),
    },
    1: {
        "day": "Tuesday",
        "vara": "Mangalavara",
        "deity_key": "hanuman",
        "deity_name": "Lord Hanuman (Bajrangbali)",
        "art_file": "hanuman_ji.jpg",
        "mantra": "॥ ॐ हं हनुमते नमः ॥",
        "mantra_translit": "Om Ham Hanumate Namah",
        "remedy": "Recite Hanuman Chalisa once for fearless strength.",
        "bg_top": (32, 10, 10),
        "bg_bot": (62, 18, 12),
        "card_fill": (38, 12, 12, 226),
        "accent": (249, 115, 22, 255),
        "accent_soft": (254, 215, 170, 255),
        "halo_rgb": (249, 115, 22),
    },
    2: {
        "day": "Wednesday",
        "vara": "Budhavara",
        "deity_key": "ganesha",
        "deity_name": "Lord Ganesha (Vighnaharta)",
        "art_file": "ganesha_ji.jpg",
        "mantra": "॥ ॐ गं गणपतये नमः ॥",
        "mantra_translit": "Om Gam Ganapataye Namah",
        "remedy": "Begin new work with Sankashti Vinayaka smarana.",
        "bg_top": (8, 28, 22),
        "bg_bot": (14, 52, 38),
        "card_fill": (10, 34, 26, 226),
        "accent": (16, 185, 129, 255),
        "accent_soft": (167, 243, 208, 255),
        "halo_rgb": (16, 185, 129),
    },
    3: {
        "day": "Thursday",
        "vara": "Guruvara",
        "deity_key": "venkateswara",
        "deity_name": "Lord Venkateswara (Govinda)",
        "art_file": "venkateswara_swamy.jpg",
        "mantra": "॥ ॐ नमो वेङ्कटेशाय ॥",
        "mantra_translit": "Om Namo Venkatesaya",
        "remedy": "Seek elder & Guru blessings before major decisions.",
        "bg_top": (24, 12, 42),
        "bg_bot": (48, 22, 74),
        "card_fill": (28, 14, 48, 226),
        "accent": (251, 191, 36, 255),
        "accent_soft": (254, 240, 138, 255),
        "halo_rgb": (251, 191, 36),
    },
    4: {
        "day": "Friday",
        "vara": "Shukravara",
        "deity_key": "durga",
        "deity_name": "Maa Durga & Mahalakshmi",
        "art_file": "durga_mata.jpg",
        "mantra": "॥ ॐ श्रीं महालक्ष्म्यै नमः ॥",
        "mantra_translit": "Om Shreem Mahalakshmyai Namah",
        "remedy": "Light a pure ghee lamp at twilight for family harmony.",
        "bg_top": (36, 10, 26),
        "bg_bot": (68, 16, 46),
        "card_fill": (42, 12, 30, 226),
        "accent": (244, 114, 182, 255),
        "accent_soft": (251, 207, 232, 255),
        "halo_rgb": (236, 72, 153),
    },
    5: {
        "day": "Saturday",
        "vara": "Shanivara",
        "deity_key": "ayyappa",
        "deity_name": "Lord Ayyappa & Shani Dev",
        "art_file": "ayyappa_swamy.jpg",
        "mantra": "॥ स्वामिये शरणम्यप्पा ॥",
        "mantra_translit": "Swamiye Saranam Ayyappa",
        "remedy": "Offer sesame oil lamp & practice patience and charity.",
        "bg_top": (12, 14, 28),
        "bg_bot": (26, 30, 56),
        "card_fill": (15, 18, 36, 226),
        "accent": (245, 158, 11, 255),
        "accent_soft": (253, 230, 138, 255),
        "halo_rgb": (245, 158, 11),
    },
    6: {
        "day": "Sunday",
        "vara": "Ravivara",
        "deity_key": "surya",
        "deity_name": "Bhagavan Surya Narayana",
        "art_file": "surya_bhagavan.jpg",
        "mantra": "॥ ॐ घृणिः सूर्याय नमः ॥",
        "mantra_translit": "Om Ghrinih Suryaya Namah",
        "remedy": "Offer copper-vessel Arghya to rising Sun for vitality.",
        "bg_top": (30, 16, 6),
        "bg_bot": (62, 32, 10),
        "card_fill": (36, 19, 8, 226),
        "accent": (245, 158, 11, 255),
        "accent_soft": (254, 240, 138, 255),
        "halo_rgb": (245, 158, 11),
    },
}


def _short_time_range(val: Any, fallback: str = "See clock") -> str:
    if not val:
        return fallback
    txt = str(val).split("(")[0].strip()
    return txt or fallback


def _fmt_hour_label(dec_hour: float) -> str:
    h_tot = int(round((dec_hour % 24.0) * 60.0))
    hh = (h_tot // 60) % 24
    mm = h_tot % 60
    ampm = "AM" if hh < 12 else "PM"
    h12 = hh % 12
    if h12 == 0:
        h12 = 12
    return f"{h12}:{mm:02d} {ampm}"


def _parse_hour_token(tok: str) -> float | None:
    m = re.search(r"(\d{1,2}):(\d{2})\s*(AM|PM)?", tok.strip(), re.I)
    if not m:
        return None
    hh = int(m.group(1))
    mm = int(m.group(2))
    ap = (m.group(3) or "").upper()
    if ap == "PM" and hh < 12:
        hh += 12
    elif ap == "AM" and hh == 12:
        hh = 0
    return hh + mm / 60.0


def _segment_midpoint(pdata: dict[str, Any], seg_id: str, text_fallback_key: str, default_h: float) -> float:
    for seg in pdata.get("clock_segments", []):
        if seg.get("id") == seg_id:
            s = float(seg["start_h"])
            e = float(seg["end_h"])
            if e < s:
                e += 24.0
            return ((s + e) * 0.5) % 24.0
    txt = str(pdata.get(text_fallback_key, ""))
    parts = re.split(r"[–\-]", txt)
    if len(parts) >= 2:
        h1 = _parse_hour_token(parts[0])
        h2 = _parse_hour_token(parts[1])
        if h1 is not None and h2 is not None:
            if h2 < h1:
                h2 += 24.0
            return ((h1 + h2) * 0.5) % 24.0
    return default_h


def _segment_color(pdata: dict[str, Any], seg_id: str, fallback_rgba: tuple[int, int, int, int]) -> list[int]:
    for seg in pdata.get("clock_segments", []):
        if seg.get("id") == seg_id:
            col = str(seg.get("color", "")).lstrip("#")
            if len(col) == 6:
                return [int(col[i:i + 2], 16) for i in (0, 2, 4)] + [255]
    return list(fallback_rgba)


def get_panchang_for_date(target_date: datetime.date) -> dict[str, Any]:
    date_str = target_date.isoformat()
    theme = WEEKDAY_THEMES[target_date.weekday()]

    # Pull canonical clock + panchang directly from divyamangalam.com Node extractor
    bundle = _evc.fetch_website_clock_bundle(date_str=date_str, city="nellore")
    clock_info = bundle.get("clock", {})

    pdata: dict[str, Any] = {
        "date_str": date_str,
        "date_display": target_date.strftime("%d %b %Y"),
        "day_name": theme["day"],
        "day_en": theme["day"],
        "vara": theme["vara"],
        "day_vedic": theme["vara"],
        "theme": theme,
        "deity": {
            "key": theme["deity_key"],
            "name": theme["deity_name"],
            "deity_name": theme["deity_name"],
            "art_file": theme["art_file"],
            "mantra": theme["mantra"],
            "mantra_translit": theme["mantra_translit"],
            "remedy": theme["remedy"],
        },
        "tithi": bundle.get("tithi_live") or "Shubha Tithi",
        "nakshatra": bundle.get("nakshatra_live") or "Shubha Nakshatra",
        "yoga": bundle.get("yoga_live") or "Siddha Yoga",
        "disha_shool": clock_info.get("disha_shool") or "Avoid Rahu Kaal before travel",
        "sunrise_h": float(clock_info.get("sunrise_h", 6.25)),
        "sunset_h": float(clock_info.get("sunset_h", 17.75)),
        "clock_segments": clock_info.get("segments", []),
        "clock_origin": clock_info.get("origin", "divyamangalam.com"),
    }

    for k in [
        "city", "brahma_muhurta", "abhijit", "amrit_kaal", "vijaya_muhurta",
        "godhuli_muhurta", "rahu_kaal", "yamagandam", "gulika", "sunrise",
        "sunset", "moon_rashi", "moon_rashi_idx", "karana", "choghadiya_good",
        "festivals", "speciality", "investment", "actions", "overall_score",
    ]:
        if bundle.get(k) is not None:
            pdata[k] = bundle[k]

    # Enrich via fallback chain if any field was missing
    pdata = _flp.enrich_panchang(pdata)

    # Extract full live Disha Shool from actions['travel'] if present
    travel_action = next((a for a in (pdata.get("actions") or []) if isinstance(a, dict) and a.get("id") == "travel"), None)
    if travel_action and travel_action.get("note"):
        pdata["disha_shool"] = travel_action["note"]
    elif clock_info.get("disha_shool"):
        pdata["disha_shool"] = clock_info["disha_shool"]

    # Guarantee readable defaults
    pdata.setdefault("city", "Nellore")
    pdata.setdefault("sunrise", _fmt_hour_label(pdata["sunrise_h"]))
    pdata.setdefault("sunset", _fmt_hour_label(pdata["sunset_h"]))
    pdata.setdefault("brahma_muhurta", "04:42 AM – 05:30 AM")
    pdata.setdefault("abhijit", "11:36 AM – 12:21 PM")
    pdata.setdefault("vijaya_muhurta", "01:52 PM – 02:37 PM")
    pdata.setdefault("godhuli_muhurta", "05:19 PM – 06:07 PM")
    pdata.setdefault("amrit_kaal", "See clock")
    pdata.setdefault("rahu_kaal", "See clock")
    pdata.setdefault("yamagandam", "See clock")
    pdata.setdefault("gulika", "See clock")
    pdata.setdefault("moon_rashi", "Check live transit")
    pdata.setdefault("karana", "Shubha")
    pdata.setdefault("overall_score", 70)
    pdata.setdefault("actions", [])
    pdata.setdefault("speciality", {"title": f"{theme['vara']} Sacred Devotional Day", "detail": theme["remedy"]})
    pdata.setdefault("investment", {"verdict": "Favorable during Shubh Windows", "best_window": pdata["abhijit"], "gold_rating": "Good", "property_rating": "Moderate", "business_rating": "Good"})
    return pdata


def _probe_duration(ffmpeg_exe: str, audio_path: str, fallback: float = 12.0) -> float:
    res = subprocess.run([ffmpeg_exe, "-i", audio_path], stderr=subprocess.PIPE, text=True)
    for line in res.stderr.splitlines():
        if "Duration:" in line:
            parts = line.split("Duration:")[1].split(",")[0].strip().split(":")
            try:
                return float(parts[0]) * 3600 + float(parts[1]) * 60 + float(parts[2])
            except Exception:
                pass
    return fallback


def synthesize_voice_segments(pdata: dict[str, Any], out_audio: str, tmp_dir: str) -> tuple[str, list[float]]:
    """
    Generate 4 scene-aligned Edge-TTS narration segments so the visual website
    clock transitions in exact lockstep with what viewers hear.
    """
    ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
    inv = pdata.get("investment", {})
    spec = pdata.get("speciality", {})
    tithi_spoken = str(pdata.get("tithi", "")).strip()
    nak_spoken = str(pdata.get("nakshatra", "")).strip()
    karana_spoken = str(pdata.get("karana", "")).strip()
    rashi_spoken = str(pdata.get("moon_rashi", "")).split("(")[0].strip()
    spec_spoken = str(spec.get("title", pdata["deity"]["name"])).split("(")[0].strip()
    chog_list = pdata.get("choghadiya_good") or []
    chog_spoken = ", ".join(f"{c.get('label')} {_short_time_range(c.get('range', ''))}" for c in chog_list[:2])
    acts = {a.get("id"): a for a in (pdata.get("actions") or []) if isinstance(a, dict)}
    vivah_st = "auspicious" if acts.get("vivah", {}).get("status") == "shubh" else "use caution"
    griha_st = "auspicious" if acts.get("griha", {}).get("status") == "shubh" else "use caution"

    scripts = [
        (
            f"Namaste! Divya Mangalam live calendar for {pdata['day_name']}, {pdata['date_display']}. "
            f"Tithi {tithi_spoken}, Nakshatra {nak_spoken}, Moon in {rashi_spoken}, Karana {karana_spoken}, "
            f"Rise {pdata['sunrise']}, Set {pdata['sunset']}, celebrating {spec_spoken}."
        ),
        (
            f"Shubh hours on your clock: Brahma {_short_time_range(pdata['brahma_muhurta'])}, "
            f"Abhijit {_short_time_range(pdata['abhijit'])}, Vijaya {_short_time_range(pdata['vijaya_muhurta'])}, "
            f"Godhuli {_short_time_range(pdata.get('godhuli_muhurta', ''))}."
            + (f" Good Choghadiya: {chog_spoken}." if chog_spoken else "")
        ),
        (
            f"Warning slices: Avoid Rahu Kaal {_short_time_range(pdata['rahu_kaal'])}, "
            f"Yamagandam {_short_time_range(pdata['yamagandam'])}, "
            f"Gulika {_short_time_range(pdata['gulika'])}. "
            f"{str(pdata.get('disha_shool', '')).split('(')[0].strip()}."
        ),
        (
            f"Suitability: Vivah {vivah_st}, Griha Pravesh {griha_st}, Wealth {str(inv.get('verdict', 'use Abhijit')).split('(')[0].strip()}. "
            f"Chant {pdata['deity']['mantra_translit']}, and visit DivyaMangalam dot com."
        ),
    ]

    seg_files: list[str] = []
    seg_durs: list[float] = []
    os.makedirs(tmp_dir, exist_ok=True)
    concat_list = os.path.join(tmp_dir, "tts_concat.txt")
    silence_gap = os.path.join(tmp_dir, "gap.mp3")

    subprocess.run(
        [
            ffmpeg_exe, "-y", "-f", "lavfi", "-i", "anullsrc=r=44100:cl=mono",
            "-t", "0.35", "-c:a", "libmp3lame", "-b:a", "128k", silence_gap,
        ],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False,
    )

    try:
        for i, txt in enumerate(scripts):
            seg_mp3 = os.path.join(tmp_dir, f"voice_seg_{i}.mp3")
            txt_file = os.path.join(tmp_dir, f"voice_seg_{i}.txt")
            with open(txt_file, "w", encoding="utf-8") as f:
                f.write(txt)
            subprocess.run(
                [
                    sys.executable, "-m", "edge_tts",
                    "--voice", "en-IN-PrabhatNeural",
                    "--rate=+4%",
                    "-f", txt_file,
                    "--write-media", seg_mp3,
                ],
                check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            )
            dur = _probe_duration(ffmpeg_exe, seg_mp3, 12.0) + 0.35
            seg_files.append(seg_mp3)
            seg_durs.append(dur)

        cmd = [ffmpeg_exe, "-y"]
        for sf in seg_files:
            cmd.extend(["-i", sf])
        fc_parts = []
        lbls = []
        for idx in range(len(seg_files)):
            pad = ",apad=pad_dur=0.35" if idx < len(seg_files) - 1 else ""
            fc_parts.append(f"[{idx}:a]aresample=44100,aformat=sample_fmts=fltp:channel_layouts=stereo{pad}[a{idx}]")
            lbls.append(f"[a{idx}]")
        fc_parts.append(f"{''.join(lbls)}concat=n={len(seg_files)}:v=0:a=1[cat]")
        fc_parts.append("[cat]loudnorm=I=-14:TP=-1.5:LRA=9[out]")
        cmd.extend([
            "-filter_complex", ";".join(fc_parts),
            "-map", "[out]",
            "-c:a", "libmp3lame", "-b:a", "160k", "-ar", "44100", "-ac", "2",
            out_audio,
        ])
        subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        print(f"[VOICE ENGINE] Synthesized 4 clocked segments: {[round(d, 1) for d in seg_durs]}s")
        return out_audio, seg_durs
    except Exception as e:
        print(f"[VOICE ENGINE] Edge-TTS fallback notice: {e}")
        fallback_audio = os.path.join(BASE_DIR, "audio", "panchang_voice_today.mp3")
        if os.path.exists(fallback_audio):
            shutil.copyfile(fallback_audio, out_audio)
            tot = _probe_duration(ffmpeg_exe, out_audio, 48.0)
        else:
            tot = 48.0
            subprocess.run(
                [ffmpeg_exe, "-y", "-f", "lavfi", "-i", f"sine=frequency=432:duration={tot}",
                 "-af", "afade=t=in:ss=0:d=1.5,afade=t=out:st=46:d=2.0,volume=0.22", out_audio],
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            )
        return out_audio, [tot * 0.25, tot * 0.27, tot * 0.26, tot * 0.22]


def _build_weekday_backdrop(W: int, H: int, theme: dict[str, Any], art_path: str) -> tuple[Image.Image, Image.Image]:
    """Create a rich diagonal cosmic backdrop unique to each day + circular deity emblem."""
    y = np.linspace(0.0, 1.0, H, dtype=np.float32)[:, None]
    x = np.linspace(0.0, 1.0, W, dtype=np.float32)[None, :]
    t = np.clip(0.78 * y + 0.22 * (1.0 - x), 0.0, 1.0)

    r0, g0, b0 = theme["bg_top"]
    r1, g1, b1 = theme["bg_bot"]
    arr = np.zeros((H, W, 3), dtype=np.uint8)
    arr[:, :, 0] = np.clip(r0 + (r1 - r0) * t, 0, 255).astype(np.uint8)
    arr[:, :, 1] = np.clip(g0 + (g1 - g0) * t, 0, 255).astype(np.uint8)
    arr[:, :, 2] = np.clip(b0 + (b1 - b0) * t, 0, 255).astype(np.uint8)

    bg = Image.fromarray(arr).convert("RGBA")

    # Subtle ambient blurred temple glow behind top/center-bottom zones
    halo = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    hd = ImageDraw.Draw(halo, "RGBA")
    hr, hg, hb = theme["halo_rgb"]
    hd.ellipse([90, 160, 990, 960], fill=(hr, hg, hb, 36))
    hd.ellipse([-120, 1220, 1200, 1980], fill=(hr, hg, hb, 28))
    halo = halo.filter(ImageFilter.GaussianBlur(85))
    bg = Image.alpha_composite(bg, halo)

    # Crisp circular Deity thumbnail (top right header slot)
    badge = Image.new("RGBA", (104, 104), (0, 0, 0, 0))
    if os.path.exists(art_path):
        im = Image.open(art_path).convert("RGB")
        sz = min(im.size)
        im = im.crop(((im.width - sz) // 2, 0, (im.width + sz) // 2, sz)).resize((94, 94), Image.Resampling.LANCZOS)
        mask = Image.new("L", (94, 94), 0)
        ImageDraw.Draw(mask).ellipse([0, 0, 94, 94], fill=255)
        badge_rgb = im.convert("RGBA")
        badge_rgb.putalpha(mask)
        bd = ImageDraw.Draw(badge, "RGBA")
        bd.ellipse([1, 1, 102, 102], outline=theme["accent"], width=4)
        badge.alpha_composite(badge_rgb, (5, 5))

    return bg, badge


def _build_scene_overlays(pdata: dict[str, Any], W: int, H: int, tmp_dir: str) -> list[Image.Image]:
    """
    Pre-render the 4 clean progressive scene cards + top chrome via OpenType WPF/Pillow.
    Each card keeps generous whitespace and ties colors directly to the clock segments.
    """
    th = pdata["theme"]
    card_fill = list(th["card_fill"])
    acc = list(th["accent"])
    acc_soft = list(th["accent_soft"])
    white = [245, 247, 255, 255]
    muted = [188, 200, 224, 255]
    emerald = _segment_color(pdata, "abhijit", (16, 185, 129, 255))
    indigo = _segment_color(pdata, "brahma", (99, 102, 241, 255))
    cyan = _segment_color(pdata, "vijaya", (6, 182, 212, 255))
    amber = _segment_color(pdata, "amrit", (245, 158, 11, 255))
    red = _segment_color(pdata, "rahu", (239, 68, 68, 255))
    orange = _segment_color(pdata, "yama", (249, 115, 22, 255))
    gold_g = _segment_color(pdata, "gulika", (234, 179, 8, 255))

    spec = pdata.get("speciality", {})
    inv = pdata.get("investment", {})
    tithi_full = str(pdata.get("tithi", "")).strip() or "Shubha Tithi"
    nak_full = str(pdata.get("nakshatra", "")).strip() or "Auspicious Nakshatra"
    karana_str = str(pdata.get("karana", "Bava")).strip()
    moon_rashi_str = str(pdata.get("moon_rashi", "Vedic Transit")).strip()
    day_score = pdata.get("overall_score", 70)
    chog_list = pdata.get("choghadiya_good") or []
    chog_str = " | ".join(
        f"{c.get('label', '')}: {_short_time_range(c.get('range', ''))}".replace(" AM", "").replace(" PM", "")
        for c in chog_list[:2]
    ) or _short_time_range(pdata.get("amrit_kaal", ""))
    acts_by_id = {a.get("id"): a for a in (pdata.get("actions") or []) if isinstance(a, dict)}

    def _act_badge(aid: str, label: str, fallback: str) -> str:
        item = acts_by_id.get(aid)
        if not item:
            return f"{label}: {fallback}"
        st = "Auspicious" if item.get("status") == "shubh" else "Caution"
        win = _short_time_range(item.get("bestTime", ""))
        return f"{label}: {st} ({win})" if win else f"{label}: {st}"

    def _base_chrome(step_idx: int, subtitle_pill: str, pill_fill: list[int], pill_stroke: list[int]) -> dict[str, Any]:
        dots: list[dict[str, Any]] = []
        for k in range(4):
            dots.append({
                "cx": 768 + k * 24,
                "cy": 100,
                "rx": 7.5 if k == step_idx else 4.5,
                "ry": 7.5 if k == step_idx else 4.5,
                "fill": acc if k == step_idx else [130, 145, 175, 165],
            })
        return {
            "rects": [
                {"x": 44, "y": 48, "w": 844, "h": 102, "radius": 24, "fill": [10, 14, 30, 195], "stroke": acc, "stroke_w": 1.8},
                {"x": 310, "y": 930, "w": 460, "h": 46, "radius": 23, "fill": pill_fill, "stroke": pill_stroke, "stroke_w": 1.8},
                {"x": 44, "y": 995, "w": 992, "h": 765, "radius": 34, "fill": card_fill, "stroke": pill_stroke, "stroke_w": 2.4},
                {"x": 58, "y": 1009, "w": 964, "h": 737, "radius": 26, "fill": None, "stroke": [255, 255, 255, 42], "stroke_w": 1.0},
                {"x": 44, "y": 1785, "w": 992, "h": 78, "radius": 22, "fill": [10, 14, 30, 215], "stroke": acc, "stroke_w": 1.8},
            ],
            "circles": dots,
            "lines": [],
            "texts": [
                {"text": "DIVYAMANGALAM.COM  •  LIVE VEDIC CLOCK", "script": "ui", "bold": True, "size": 21, "color": acc_soft, "x": 72, "y": 64, "align": "left"},
                {"text": f"{pdata['day_name'].upper()}  •  {pdata['vara'].upper()}  •  {pdata['date_display'].upper()}", "script": "ui", "bold": True, "size": 24, "color": white, "x": 72, "y": 100, "align": "left"},
                {"text": subtitle_pill, "script": "ui", "bold": True, "size": 22, "color": white, "x": 310, "y": 953, "max_w": 460, "align": "center", "valign": "middle"},
                {"text": "FULL 10-YEAR CLOCK & PANCHANG  →  DIVYAMANGALAM.COM", "script": "ui", "bold": True, "size": 23, "color": acc_soft, "x": 44, "y": 1824, "max_w": 992, "align": "center", "valign": "middle"},
            ],
        }

    # SCENE 1: Complete Daily Panchang Overview & Speciality
    s1 = _base_chrome(0, "STEP 1 / 4  •  FULL PANCHANG", [30, 48, 92, 230], acc)
    s1["rects"].extend([
        {"x": 88, "y": 1172, "w": 438, "h": 196, "radius": 22, "fill": [255, 255, 255, 16], "stroke": [255, 255, 255, 55], "stroke_w": 1.2},
        {"x": 554, "y": 1172, "w": 438, "h": 196, "radius": 22, "fill": [255, 255, 255, 16], "stroke": [255, 255, 255, 55], "stroke_w": 1.2},
        {"x": 88, "y": 1390, "w": 904, "h": 340, "radius": 24, "fill": [255, 255, 255, 14], "stroke": acc, "stroke_w": 1.5},
    ])
    city_lbl = str(pdata.get("city", "Nellore")).strip().title()
    s1["texts"].extend([
        {"text": f"{th['deity_name']}   •   SCORE {day_score}/100", "script": "ui", "bold": True, "size": 36, "color": acc_soft, "x": 84, "y": 1038, "max_w": 912, "align": "center"},
        {"text": f"Rise {pdata['sunrise']}  •  Set {pdata['sunset']}  •  Moon: {moon_rashi_str}  •  {city_lbl}", "script": "ui", "bold": False, "size": 22, "color": muted, "x": 84, "y": 1102, "max_w": 912, "align": "center"},
        {"text": "TITHI & KARANA", "script": "ui", "bold": True, "size": 19, "color": acc, "x": 88, "y": 1192, "max_w": 438, "align": "center"},
        {"text": f"{tithi_full}\nKarana: {karana_str}", "script": "ui", "bold": True, "size": 24, "color": white, "x": 104, "y": 1236, "max_w": 406, "align": "center"},
        {"text": "NAKSHATRA & YOGA", "script": "ui", "bold": True, "size": 19, "color": acc, "x": 554, "y": 1192, "max_w": 438, "align": "center"},
        {"text": f"{nak_full}\nYoga: {pdata.get('yoga', '')}", "script": "ui", "bold": True, "size": 24, "color": white, "x": 570, "y": 1236, "max_w": 406, "align": "center"},
        {"text": "TODAY'S SPECIALITY & SACRED GUIDANCE", "script": "ui", "bold": True, "size": 21, "color": acc, "x": 112, "y": 1418, "max_w": 856, "align": "center"},
        {"text": str(spec.get("title", th["vara"])), "script": "ui", "bold": True, "size": 32, "color": white, "x": 112, "y": 1472, "max_w": 856, "align": "center"},
        {"text": f"{spec.get('detail', th['remedy'])}\n{th['remedy']}", "script": "ui", "bold": False, "size": 22, "color": muted, "x": 116, "y": 1554, "max_w": 848, "align": "center"},
    ])

    # SCENE 2: All 5 Shubh Windows + Good Choghadiya Matching Clock Colors
    s2 = _base_chrome(1, "STEP 2 / 4  •  SHUBH & CHOGHADIYA", [6, 78, 59, 235], emerald)
    s2["texts"].append({"text": "AUSPICIOUS WINDOWS  (SHUBH MUHURAT)", "script": "ui", "bold": True, "size": 34, "color": [167, 243, 208, 255], "x": 84, "y": 1034, "max_w": 912, "align": "center"})
    s2["texts"].append({"text": "Match each green, indigo, cyan & amber slice on the 24-hour clock above:", "script": "ui", "bold": False, "size": 22, "color": muted, "x": 84, "y": 1086, "max_w": 912, "align": "center"})

    shubh_rows = [
        ("Brahma Muhurta", "Dawn Meditation & Study", _short_time_range(pdata["brahma_muhurta"]), indigo),
        ("Abhijit Muhurta", "Supreme Midday All-Success", _short_time_range(pdata["abhijit"]), emerald),
        ("Vijaya Muhurta", "Contracts, Victory & Launches", _short_time_range(pdata["vijaya_muhurta"]), cyan),
        ("Godhuli Muhurta", "Evening Lamp & Twilight Grace", _short_time_range(pdata.get("godhuli_muhurta", "")), amber),
        ("Good Choghadiya", "Amrit / Shubh / Labh Spans", chog_str, emerald),
    ]
    ry = 1136
    for title_r, note_r, time_r, dot_c in shubh_rows:
        s2["rects"].append({"x": 88, "y": ry, "w": 904, "h": 106, "radius": 20, "fill": [255, 255, 255, 16], "stroke": dot_c, "stroke_w": 2.0})
        s2["circles"].append({"cx": 138, "cy": ry + 53, "rx": 15, "ry": 15, "fill": dot_c, "stroke": white, "stroke_w": 1.8})
        s2["texts"].append({"text": title_r, "script": "ui", "bold": True, "size": 27, "color": white, "x": 176, "y": ry + 18, "align": "left"})
        s2["texts"].append({"text": note_r, "script": "ui", "bold": False, "size": 19, "color": muted, "x": 176, "y": ry + 60, "align": "left"})
        s2["texts"].append({"text": time_r, "script": "ui", "bold": True, "size": 24, "color": [220, 252, 231, 255], "x": 962, "y": ry + 53, "align": "right", "valign": "middle"})
        ry += 120

    # SCENE 3: Ashubh Alert & Disha Shool
    s3 = _base_chrome(2, "STEP 3 / 4  •  ASHUBH WARNING ZONE", [127, 29, 29, 235], red)
    s3["texts"].append({"text": "INAUSPICIOUS WINDOWS  (AVOID)", "script": "ui", "bold": True, "size": 38, "color": [254, 202, 202, 255], "x": 84, "y": 1038, "max_w": 912, "align": "center"})
    s3["texts"].append({"text": "Pause new launches, signing deals, or travel during these red & amber slices:", "script": "ui", "bold": False, "size": 23, "color": muted, "x": 84, "y": 1094, "max_w": 912, "align": "center"})

    ashubh_rows = [
        ("Rahu Kaal", "Strictly Avoid New Starts", _short_time_range(pdata["rahu_kaal"]), red),
        ("Yamagandam", "Avoid Major Risk & Travel", _short_time_range(pdata["yamagandam"]), orange),
        ("Gulika Kalam", "Routine Work Only", _short_time_range(pdata["gulika"]), gold_g),
    ]
    ry = 1154
    for title_r, note_r, time_r, dot_c in ashubh_rows:
        s3["rects"].append({"x": 88, "y": ry, "w": 904, "h": 134, "radius": 22, "fill": [255, 255, 255, 16], "stroke": dot_c, "stroke_w": 2.2})
        s3["circles"].append({"cx": 144, "cy": ry + 67, "rx": 18, "ry": 18, "fill": dot_c, "stroke": white, "stroke_w": 2.0})
        s3["texts"].append({"text": title_r, "script": "ui", "bold": True, "size": 32, "color": white, "x": 186, "y": ry + 26, "align": "left"})
        s3["texts"].append({"text": note_r, "script": "ui", "bold": False, "size": 22, "color": muted, "x": 186, "y": ry + 74, "align": "left"})
        s3["texts"].append({"text": time_r, "script": "ui", "bold": True, "size": 30, "color": [254, 226, 226, 255], "x": 962, "y": ry + 67, "align": "right", "valign": "middle"})
        ry += 154

    s3["rects"].append({"x": 88, "y": 1618, "w": 904, "h": 112, "radius": 22, "fill": [127, 29, 29, 95], "stroke": [252, 165, 165, 200], "stroke_w": 1.6})
    s3["texts"].append({"text": f"DISHA SHOOL & TRAVEL:  {pdata.get('disha_shool', 'Check direction before travel')}", "script": "ui", "bold": True, "size": 24, "color": [254, 226, 226, 255], "x": 112, "y": 1674, "max_w": 856, "align": "center", "valign": "middle"})

    # SCENE 4: Full Action Suitability Matrix, Investment & Sacred Mantra
    s4 = _base_chrome(3, "STEP 4 / 4  •  ACTIONS & MANTRA", [92, 54, 12, 235], acc)
    s4["rects"].extend([
        {"x": 88, "y": 1136, "w": 286, "h": 116, "radius": 18, "fill": [255, 255, 255, 18], "stroke": emerald, "stroke_w": 1.8},
        {"x": 397, "y": 1136, "w": 286, "h": 116, "radius": 18, "fill": [255, 255, 255, 18], "stroke": cyan, "stroke_w": 1.8},
        {"x": 706, "y": 1136, "w": 286, "h": 116, "radius": 18, "fill": [255, 255, 255, 18], "stroke": acc, "stroke_w": 1.8},
        {"x": 88, "y": 1270, "w": 904, "h": 102, "radius": 20, "fill": [255, 255, 255, 16], "stroke": emerald, "stroke_w": 1.8},
        {"x": 88, "y": 1390, "w": 904, "h": 170, "radius": 22, "fill": [255, 255, 255, 14], "stroke": cyan, "stroke_w": 1.6},
        {"x": 88, "y": 1578, "w": 904, "h": 158, "radius": 22, "fill": [255, 255, 255, 14], "stroke": acc, "stroke_w": 2.0},
    ])
    verdict_short = str(inv.get("verdict", "Use Shubh Windows")).split("(")[0].strip().upper()
    best_win = f"{chog_str}   •   Abhijit {_short_time_range(pdata['abhijit'])}" if chog_str else str(inv.get("best_window", pdata["abhijit"])).strip()
    vivah_line = _act_badge("vivah", "Vivah", _short_time_range(pdata["abhijit"]))
    griha_line = _act_badge("griha", "Griha Pravesh", _short_time_range(pdata["abhijit"]))
    veh_line = _act_badge("vehicle", "Vehicle & Gold", _short_time_range(pdata["abhijit"]))
    biz_line = _act_badge("business", "Deals & Travel", _short_time_range(pdata["vijaya_muhurta"]))
    s4["texts"].extend([
        {"text": f"ACTIONS & WEALTH  •  {verdict_short}", "script": "ui", "bold": True, "size": 30, "color": acc_soft, "x": 84, "y": 1034, "max_w": 912, "align": "center"},
        {"text": "Live Suitability & Choghadiya Ratings from DivyaMangalam.com:", "script": "ui", "bold": False, "size": 22, "color": muted, "x": 84, "y": 1086, "max_w": 912, "align": "center"},
        {"text": "GOLD / BULLION", "script": "ui", "bold": True, "size": 18, "color": acc_soft, "x": 88, "y": 1152, "max_w": 286, "align": "center"},
        {"text": str(inv.get("gold_rating", "Auspicious")), "script": "ui", "bold": True, "size": 23, "color": white, "x": 100, "y": 1188, "max_w": 262, "align": "center"},
        {"text": "PROPERTY", "script": "ui", "bold": True, "size": 18, "color": [165, 243, 252, 255], "x": 397, "y": 1152, "max_w": 286, "align": "center"},
        {"text": str(inv.get("property_rating", "Shubh Span")), "script": "ui", "bold": True, "size": 23, "color": white, "x": 409, "y": 1188, "max_w": 262, "align": "center"},
        {"text": "BUSINESS DEALS", "script": "ui", "bold": True, "size": 18, "color": acc_soft, "x": 706, "y": 1152, "max_w": 286, "align": "center"},
        {"text": str(inv.get("business_rating", "Favorable")), "script": "ui", "bold": True, "size": 23, "color": white, "x": 718, "y": 1188, "max_w": 262, "align": "center"},
        {"text": "BEST INVEST & ACTION WINDOW", "script": "ui", "bold": True, "size": 18, "color": [167, 243, 208, 255], "x": 88, "y": 1284, "max_w": 904, "align": "center"},
        {"text": best_win, "script": "ui", "bold": True, "size": 23, "color": white, "x": 104, "y": 1316, "max_w": 872, "align": "center"},
        {"text": "LIFE ACTION SUITABILITY MATRIX", "script": "ui", "bold": True, "size": 19, "color": [165, 243, 252, 255], "x": 88, "y": 1398, "max_w": 904, "align": "center"},
        {"text": f"{vivah_line}   •   {griha_line}", "script": "ui", "bold": True, "size": 20, "color": white, "x": 106, "y": 1444, "max_w": 868, "align": "center"},
        {"text": f"{veh_line}   •   {biz_line}", "script": "ui", "bold": True, "size": 20, "color": muted, "x": 106, "y": 1492, "max_w": 868, "align": "center"},
        {"text": th["mantra"], "script": "indic", "bold": True, "size": 38, "color": acc_soft, "x": 104, "y": 1598, "max_w": 872, "align": "center"},
        {"text": th["mantra_translit"], "script": "ui", "bold": True, "size": 24, "color": white, "x": 104, "y": 1662, "max_w": 872, "align": "center"},
    ])

    return _uch.render_rgba_layers([s1, s2, s3, s4], W, H, os.path.join(tmp_dir, "wpf_cards"))


def render_dynamic_calendar_reel(pdata: dict[str, Any], voice_path: str, seg_durs: list[float], out_mp4: str) -> None:
    ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
    total_dur = max(sum(seg_durs), _probe_duration(ffmpeg_exe, voice_path, 48.0))
    W, H, FPS = 1080, 1920, 24
    TOTAL_FRAMES = int(FPS * total_dur)

    bold_font = next((p for p in [r"C:\Windows\Fonts\segoeuib.ttf", r"C:\Windows\Fonts\arialbd.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"] if os.path.exists(p)), "segoeuib.ttf")
    reg_font = next((p for p in [r"C:\Windows\Fonts\segoeui.ttf", r"C:\Windows\Fonts\arial.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"] if os.path.exists(p)), "segoeui.ttf")

    with tempfile.TemporaryDirectory() as tmp_dir:
        dial_size = 730
        dial_cx, dial_cy = 540, 540
        dial_x0, dial_y0 = dial_cx - dial_size // 2, dial_cy - dial_size // 2
        _, dials = _evc.extract_clock_dials_for_date(
            date_str=pdata["date_str"],
            city=str(pdata.get("city", "nellore")).lower(),
            out_dir=os.path.join(tmp_dir, "dials"),
            dial_size=dial_size,
        )

        art_path = os.path.join(BASE_DIR, "images", pdata["deity"]["art_file"])
        base_bg, deity_badge = _build_weekday_backdrop(W, H, pdata["theme"], art_path)
        base_bg.alpha_composite(deity_badge, (922, 47))

        scene_cards = _build_scene_overlays(pdata, W, H, tmp_dir)

        sr_h = float(pdata["sunrise_h"])
        abhijit_mid = _segment_midpoint(pdata, "abhijit", "abhijit", 12.0)
        rahu_mid = _segment_midpoint(pdata, "rahu", "rahu_kaal", 15.0)
        vijaya_mid = _segment_midpoint(pdata, "vijaya", "vijaya_muhurta", 14.2)
        sun_lbl = f"Rise {pdata['sunrise']}  •  Set {pdata['sunset']}"

        # Precompute scene boundaries in seconds
        b0 = seg_durs[0]
        b1 = b0 + seg_durs[1]
        b2 = b1 + seg_durs[2]

        # Ambient particles
        rng = np.random.default_rng(abs(hash(pdata["date_str"])) % 99999)
        pts_x = rng.uniform(40, W - 40, 26)
        pts_y = rng.uniform(140, H - 120, 26)
        pts_spd = rng.uniform(12.0, 28.0, 26)
        pts_r = rng.uniform(2.0, 4.5, 26)

        temp_video = os.path.join(tmp_dir, "video_only.mp4")
        v_enc = detect_best_video_encoder(ffmpeg_exe)
        ff_cmd = [
            ffmpeg_exe, "-y",
            "-f", "rawvideo", "-vcodec", "rawvideo",
            "-s", f"{W}x{H}", "-pix_fmt", "rgb24", "-r", str(FPS),
            "-i", "-", "-an", *v_enc, "-pix_fmt", "yuv420p", "-movflags", "+faststart", temp_video,
        ]
        print(f"[RENDER ENGINE] Rendering {TOTAL_FRAMES} frames ({total_dur:.1f}s) | Live Website Clock ({pdata['clock_origin']})...")
        proc = subprocess.Popen(ff_cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)

        for idx in range(TOTAL_FRAMES):
            t = idx / float(FPS)

            if t < b0:
                sc = 0
                local_t = min(1.0, max(0.0, t / max(seg_durs[0], 0.1)))
                ease = 0.5 - 0.5 * math.cos(math.pi * local_t)
                ptr_h = sr_h + ((12.0 - sr_h) % 24.0) * ease
                dial_img = dials["all"]
                hub_time = _fmt_hour_label(ptr_h)
                hub_status = "TODAY OVERVIEW"
                badge_bg, badge_fg = (254, 243, 199, 240), (180, 83, 9, 255)
            elif t < b1:
                sc = 1
                local_t = min(1.0, max(0.0, (t - b0) / max(seg_durs[1], 0.1)))
                ease = min(1.0, local_t / 0.35)
                ease = 0.5 - 0.5 * math.cos(math.pi * ease)
                ptr_h = 12.0 + (abhijit_mid - 12.0) * ease
                dial_img = dials["shubh"]
                hub_time = _fmt_hour_label(abhijit_mid)
                hub_status = "ABHIJIT SHUBH"
                badge_bg, badge_fg = (209, 250, 229, 240), (6, 95, 70, 255)
            elif t < b2:
                sc = 2
                local_t = min(1.0, max(0.0, (t - b1) / max(seg_durs[2], 0.1)))
                ease = min(1.0, local_t / 0.35)
                ease = 0.5 - 0.5 * math.cos(math.pi * ease)
                ptr_h = abhijit_mid + ((rahu_mid - abhijit_mid) % 24.0) * ease
                dial_img = dials["ashubh"]
                hub_time = _fmt_hour_label(rahu_mid)
                hub_status = "RAHU KAAL AVOID"
                badge_bg, badge_fg = (254, 226, 226, 240), (185, 28, 28, 255)
            else:
                sc = 3
                local_t = min(1.0, max(0.0, (t - b2) / max(seg_durs[3], 0.1)))
                ease = min(1.0, local_t / 0.4)
                ease = 0.5 - 0.5 * math.cos(math.pi * ease)
                delta = ((vijaya_mid - rahu_mid + 12.0) % 24.0) - 12.0
                ptr_h = (rahu_mid + delta * ease) % 24.0
                dial_img = dials["all"]
                hub_time = _fmt_hour_label(ptr_h)
                hub_status = "BEST ACTION TIME"
                badge_bg, badge_fg = (254, 243, 199, 240), (180, 83, 9, 255)

            frame = base_bg.copy()
            # Twinkling subtle amber stardust
            fd = ImageDraw.Draw(frame, "RGBA")
            for p_i in range(26):
                py = (pts_y[p_i] - t * pts_spd[p_i]) % (H - 180) + 120
                px = pts_x[p_i] + math.sin(t * 1.4 + p_i) * 8.0
                al = int(70 + 60 * math.sin(t * 2.5 + p_i))
                rr = pts_r[p_i]
                fd.ellipse([px - rr, py - rr, px + rr, py + rr], fill=(255, 225, 130, max(20, al)))

            frame.alpha_composite(dial_img, (dial_x0, dial_y0))
            _evc.draw_live_needle_and_hub(
                frame, dial_cx, dial_cy, dial_size, ptr_h,
                hub_time, hub_status, badge_bg, badge_fg,
                sun_lbl, bold_font, reg_font,
            )
            frame.alpha_composite(scene_cards[sc], (0, 0))
            proc.stdin.write(frame.convert("RGB").tobytes())

        proc.stdin.close()
        stderr_out = proc.stderr.read().decode("utf-8", errors="ignore")
        if proc.wait() != 0:
            raise RuntimeError(f"FFmpeg encode failed:\n{stderr_out[-800:]}")

        print("[MUXING] Combining Website Clock visuals with 4-part Voiceover...")
        subprocess.run(
            [
                ffmpeg_exe, "-y",
                "-i", temp_video, "-i", voice_path,
                "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest",
                "-movflags", "+faststart", out_mp4,
            ],
            check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
    print(f"[SUCCESS] Website Clock Calendar Reel ready: {out_mp4} ({os.path.getsize(out_mp4)/1e6:.2f} MB)")


def generate_daily_panchang_reel(target_date_str: str | None = None) -> tuple[str, dict[str, Any]]:
    if not target_date_str:
        ist_now = datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=5, minutes=30)
        target_date = ist_now.date()
    else:
        target_date = datetime.date.fromisoformat(target_date_str)

    pdata = get_panchang_for_date(target_date)

    audio_dir = os.path.join(BASE_DIR, "audio")
    images_dir = os.path.join(BASE_DIR, "images")
    os.makedirs(audio_dir, exist_ok=True)
    os.makedirs(images_dir, exist_ok=True)

    voice_path = os.path.join(audio_dir, f"panchang_voice_{pdata['date_str']}.mp3")
    voice_today = os.path.join(audio_dir, "panchang_voice_today.mp3")
    with tempfile.TemporaryDirectory() as tts_tmp:
        _, seg_durs = synthesize_voice_segments(pdata, voice_path, tts_tmp)
        try:
            shutil.copyfile(voice_path, voice_today)
        except Exception:
            pass

    out_mp4_date = os.path.join(images_dir, f"panchang_reel_{pdata['date_str']}.mp4")
    out_mp4_today = os.path.join(images_dir, "daily_calendar_reel_today.mp4")

    render_dynamic_calendar_reel(pdata, voice_path, seg_durs, out_mp4_date)
    shutil.copyfile(out_mp4_date, out_mp4_today)

    meta_out = {k: v for k, v in pdata.items() if k != "theme"}
    meta_out["deity_name"] = pdata["deity"]["name"]
    meta_out["mantra"] = pdata["deity"]["mantra"]
    with open(os.path.join(images_dir, "panchang_today.json"), "w", encoding="utf-8") as f:
        json.dump(meta_out, f, indent=2, ensure_ascii=False)
    with open(os.path.join(images_dir, f"panchang_{pdata['date_str']}.json"), "w", encoding="utf-8") as f:
        json.dump(meta_out, f, indent=2, ensure_ascii=False)

    return out_mp4_today, pdata


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Divya Mangalam Live Website Clock Calendar Reel Generator")
    parser.add_argument("--date", type=str, default=None, help="Target date YYYY-MM-DD (defaults to today IST)")
    args = parser.parse_args()
    generate_daily_panchang_reel(args.date)
