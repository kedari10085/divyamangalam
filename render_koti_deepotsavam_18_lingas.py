#!/usr/bin/env python3
"""
render_koti_deepotsavam_18_lingas.py
====================================
Koti Deepotsavam Special (16:9 Landscape Full HD, 1920x1080 @ 30fps):
- Single continuous copyright-free Creative Commons Jyotirlinga hymn (~3m05s).
- Multi-panel animated video & photo collage opener celebrating Koti Deepotsavam.
- Complete 18 Sacred Shiva Lingas Showcase:
  * #01 - #12: All 12 Canonical Dwadasha Jyotirlingas (with clean Sanctum Abhishekam / Aarti clips + authentic temple imagery)
  * #13: Pashupatinath Maha Linga (Kathmandu, Nepal — traditional 13th Shiva complement)
  * #14 - #18: All 5 Pancha Bhoota Sthala Shiva Lingas (Tiruvannamalai, Srikalahasti, Kanchipuram, Thiruvanaikaval, Chidambaram)
- Dedicated unobstructed Broadcast Plaque per shrine (Name, Devanagari Name, Location, Significance).
- Grand Finale 6x3 animated mosaic of all 18 illuminated shrines + GPU NVENC / libx264 H.264 encode.
"""

from __future__ import annotations

import json
import math
import os
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import cv2
import imageio_ffmpeg
import numpy as np
from PIL import Image, ImageFilter

# Ensure Windows UTF-8 console output
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

# Local DivyaMangalam helpers
DIVYA_DIR = Path(r"c:\Users\kedar\Downloads\DivyaMangalam")
sys.path.insert(0, str(DIVYA_DIR))

from cinema_engine import detect_best_video_encoder  # noqa: E402
from ui_canvas_helper import render_rgba_layers       # noqa: E402

SCRATCH = Path(r"C:\Users\kedar\.gemini\antigravity\brain\16481f09-77f8-4144-b8d0-1fa201fcae79\scratch\koti_deepotsavam")
IMG_CLEAN = SCRATCH / "media_images_clean"
IMG_OLD = SCRATCH / "media_images"
VID_DIR = SCRATCH / "media_clips"

AUDIO_SONG = SCRATCH / "audio_candidates" / "fpG3HoEM3u0.mp3"
OUT_DIR = DIVYA_DIR / "output"
OUT_MP4 = OUT_DIR / "koti_deepotsavam_18_lingas_youtube.mp4"
OUT_META = OUT_DIR / "koti_deepotsavam_18_lingas_youtube_metadata.json"

W, H, FPS = 1920, 1080, 30
SONG_DURATION = 185.0  # Exact natural length of single continuous hymn (3:05)


@dataclass(frozen=True)
class ClipSource:
    tag: str
    path: Path
    start_s: float
    end_s: float
    # Normalized clean sub-crop rectangle (x0, y0, x1, y1) removing corner TV bugs / bottom bars
    crop_box: tuple[float, float, float, float] = (0.0, 0.0, 1.0, 1.0)


@dataclass(frozen=True)
class ShrineSpec:
    idx: int
    badge: str
    name_en: str
    name_dev: str
    location: str
    significance: str
    mantra: str
    hero_type: str        # "video" | "image"
    hero_key: str         # ClipSource tag or Path string
    inset_top_type: str   # "video" | "image"
    inset_top_key: str
    inset_bot_type: str   # "video" | "image"
    inset_bot_key: str
    thumb_path: str       # Representative photo for 6x3 finale grid
    motion: str = "zoom_in"


# Verified watermark-free cropped Creative Commons video streams
CLIPS: dict[str, ClipSource] = {
    "abhishek_rudra": ClipSource(
        "abhishek_rudra", VID_DIR / "abhishek_rudra_nn7yI0JkJ84.mp4", 1.0, 30.0, (0.02, 0.02, 0.98, 0.98)
    ),
    "kashi_abhishekam": ClipSource(
        "kashi_abhishekam", VID_DIR / "kashi_aarti_aTBXece6Kn0.mp4", 0.5, 22.0, (0.14, 0.08, 0.98, 0.94)
    ),
    "somnath_aarti": ClipSource(
        "somnath_aarti", VID_DIR / "somnath_aarti_yCy82HW4weQ.mp4", 2.0, 32.0, (0.16, 0.12, 0.88, 0.77)
    ),
    "ujjain_bhasma_lingam": ClipSource(
        "ujjain_bhasma_lingam", VID_DIR / "ujjain_bhasma__0F_a3BH70E.mp4", 1.0, 32.0, (0.04, 0.11, 0.85, 0.94)
    ),
    "ujjain_priests": ClipSource(
        "ujjain_priests", VID_DIR / "mahakal_stuti_QG-MubCH1Y0.mp4", 1.0, 32.0, (0.02, 0.03, 0.98, 0.78)
    ),
    "arunachala_deepam_lingam": ClipSource(
        "arunachala_deepam_lingam", VID_DIR / "arunachala_deepam_2RZ394geeG0.mp4", 0.5, 8.8, (0.04, 0.04, 0.96, 0.96)
    ),
    "rameswaram_coast": ClipSource(
        "rameswaram_coast", VID_DIR / "rameswaram_drone_C2lVSWBpvaU.mp4", 18.0, 33.5, (0.02, 0.02, 0.98, 0.96)
    ),
    "koti_diya_mandala": ClipSource(
        "koti_diya_mandala", VID_DIR / "koti_karthika_1_rXhL1eRX8fc.mp4", 1.0, 32.0, (0.02, 0.02, 0.98, 0.98)
    ),
}


def p_img(folder: Path, filename: str) -> str:
    path = folder / filename
    if not path.exists():
        raise FileNotFoundError(f"Missing verified visual asset: {path}")
    return str(path)


# Exact 18 Sacred Shiva Linga Specifications (12 Jyotirlingas + Pashupatinath + 5 Pancha Bhoota Sthalas)
SHRINES: list[ShrineSpec] = [
    ShrineSpec(
        1, "JYOTIRLINGA 01 / 12",
        "Somnath Jyotirlinga", "सोमनाथ ज्योतिर्लिंग",
        "Prabhas Patan, Gir Somnath, Gujarat",
        "First among the 12 Jyotirlingas • Eternal Sea-Facing Shrine",
        "सौराष्ट्रे सोमनाथं च — Glory to Prabhas Somnath Mahadeva",
        "video", "somnath_aarti",
        "image", p_img(IMG_OLD, "linga_01_2.jpg"),
        "image", p_img(IMG_OLD, "linga_01_1.jpg"),
        p_img(IMG_OLD, "linga_01_2.jpg"), "zoom_in",
    ),
    ShrineSpec(
        2, "JYOTIRLINGA 02 / 12",
        "Mallikarjuna Jyotirlinga", "मल्लिकार्जुन ज्योतिर्लिंग",
        "Srisailam, Nandyal, Andhra Pradesh",
        "Sacred Mountain Abode along River Krishna • Jyotirlinga & Shakti Peetha",
        "श्रीशैले मल्लिकार्जुनम् — Sacred Peak of Shiva & Bhramaramba",
        "image", p_img(IMG_CLEAN, "t02_1.jpg"),
        "video", "abhishek_rudra",
        "video", "koti_diya_mandala",
        p_img(IMG_CLEAN, "t02_1.jpg"), "pan_right",
    ),
    ShrineSpec(
        3, "JYOTIRLINGA 03 / 12",
        "Mahakaleshwar Jyotirlinga", "महाकालेश्वर ज्योतिर्लिंग",
        "Ujjain, Madhya Pradesh",
        "Swayambhu Dakshinamukhi Jyotirlinga • Renowned for Sacred Bhasma Aarti",
        "उज्जयिन्यां महाकालम् — Lord of Time & Eternal Liberation",
        "video", "ujjain_bhasma_lingam",
        "video", "ujjain_priests",
        "image", p_img(IMG_CLEAN, "t03_2.jpg"),
        p_img(IMG_CLEAN, "t03_2.jpg"), "zoom_in",
    ),
    ShrineSpec(
        4, "JYOTIRLINGA 04 / 12",
        "Omkareshwar Jyotirlinga", "ओंकारेश्वर ज्योतिर्लिंग",
        "Mandhata Island, Khandwa, Madhya Pradesh",
        "Om-Shaped Sacred Island along the Holy Narmada River",
        "ओङ्कारममलेश्वरम् — Pranava Swaroopa on Mandhata Parvat",
        "image", p_img(IMG_CLEAN, "t04_2.jpg"),
        "image", p_img(IMG_CLEAN, "t04_1.jpg"),
        "video", "abhishek_rudra",
        p_img(IMG_CLEAN, "t04_2.jpg"), "zoom_out",
    ),
    ShrineSpec(
        5, "JYOTIRLINGA 05 / 12",
        "Kedarnath Jyotirlinga", "केदारनाथ ज्योतिर्लिंग",
        "Rudraprayag, Uttarakhand (Himalayas)",
        "Highest Himalayan Jyotirlinga at 3,583m near Mandakini Peaks",
        "हिमालये तु केदारम् — Guardian of the High Snow Peaks",
        "image", p_img(IMG_OLD, "linga_05_1.jpg"),
        "image", p_img(IMG_CLEAN, "extra_kedarnath_1.jpg"),
        "video", "abhishek_rudra",
        p_img(IMG_OLD, "linga_05_1.jpg"), "pan_up_kedarnath",
    ),
    ShrineSpec(
        6, "JYOTIRLINGA 06 / 12",
        "Bhimashankar Jyotirlinga", "भीमाशंकर ज्योतिर्लिंग",
        "Sahyadri Hills, Pune, Maharashtra",
        "Ancient Hemadpanthi Stone Shrine at the Source of Bhima River",
        "डाकिन्यां भीमशङ्करम् — Destroyer of Negative Forces",
        "image", p_img(IMG_CLEAN, "t06_1.jpg"),
        "image", p_img(IMG_CLEAN, "t06_2.jpg"),
        "video", "koti_diya_mandala",
        p_img(IMG_CLEAN, "t06_1.jpg"), "zoom_in",
    ),
    ShrineSpec(
        7, "JYOTIRLINGA 07 / 12",
        "Kashi Vishwanath Jyotirlinga", "काशी विश्वनाथ ज्योतिर्लिंग",
        "Varanasi, Uttar Pradesh",
        "Heart of Kashi on Ganga Banks • Illuminated on Dev Deepawali & Koti Deepotsavam",
        "वाराणस्यां तु विश्वेशम् — Eternal Moksha Granting Lord of Kashi",
        "video", "kashi_abhishekam",
        "image", p_img(IMG_CLEAN, "extra_ganga_aarti_1.jpg"),
        "image", p_img(IMG_CLEAN, "glow_lamp_04.jpg"),
        p_img(IMG_CLEAN, "extra_ganga_aarti_1.jpg"), "zoom_in",
    ),
    ShrineSpec(
        8, "JYOTIRLINGA 08 / 12",
        "Trimbakeshwar Jyotirlinga", "त्र्यंबकेश्वर ज्योतिर्लिंग",
        "Trimbak, Nashik, Maharashtra",
        "Three-Eyed Trimurti Linga near the Origin of Sacred Godavari River",
        "त्र्यम्बकं गौतमीतटे — Unity of Brahma, Vishnu & Maheshwara",
        "image", p_img(IMG_CLEAN, "t08_1.jpg"),
        "video", "abhishek_rudra",
        "image", p_img(IMG_CLEAN, "glow_lamp_01.jpg"),
        p_img(IMG_CLEAN, "t08_1.jpg"), "pan_left",
    ),
    ShrineSpec(
        9, "JYOTIRLINGA 09 / 12",
        "Baidyanath Jyotirlinga", "वैद्यनाथ ज्योतिर्लिंग",
        "Deoghar, Jharkhand",
        "Kamana Linga • Sacred Panchashula Shikhara Revered as Supreme Healer",
        "परल्यां वैद्यनाथं च — Healer of Body, Mind & Soul",
        "image", p_img(IMG_CLEAN, "t09_1.jpg"),
        "video", "abhishek_rudra",
        "video", "koti_diya_mandala",
        p_img(IMG_CLEAN, "t09_1.jpg"), "zoom_in",
    ),
    ShrineSpec(
        10, "JYOTIRLINGA 10 / 12",
        "Nageshwar Jyotirlinga", "नागेश्वर ज्योतिर्लिंग",
        "Dwarka, Devbhoomi Dwarka, Gujarat",
        "Dwarka Coastal Shrine • Protector from All Poisons & Fear",
        "नागेशं दारुकावने — Lord of Serpents & Fearless Devotion",
        "image", p_img(IMG_CLEAN, "t10_1.jpg"),
        "image", p_img(IMG_CLEAN, "t10_2.jpg"),
        "video", "kashi_abhishekam",
        p_img(IMG_CLEAN, "t10_1.jpg"), "pan_right",
    ),
    ShrineSpec(
        11, "JYOTIRLINGA 11 / 12",
        "Ramanathaswamy Jyotirlinga", "रामनाथस्वामी ज्योतिर्लिंग",
        "Rameswaram Island, Tamil Nadu",
        "Consecrated by Sri Rama • World-Famous Pillared Temple Corridors",
        "सेतुबन्धे तु रामेशम् — Sacred Sangamam of Shaiva & Vaishnava",
        "image", p_img(IMG_CLEAN, "t11_1.jpg"),
        "image", p_img(IMG_CLEAN, "t11_2.jpg"),
        "video", "rameswaram_coast",
        p_img(IMG_CLEAN, "t11_1.jpg"), "zoom_in",
    ),
    ShrineSpec(
        12, "JYOTIRLINGA 12 / 12",
        "Grishneshwar Jyotirlinga", "घृष्णेश्वर ज्योतिर्लिंग",
        "Verul (Ellora), Chh. Sambhajinagar, Maharashtra",
        "Final Canonical Dwadasha Jyotirlinga beside the Ellora Caves",
        "घुश्मेशं च शिवालये — Twelfth Jewel of Radiant Grace",
        "image", p_img(IMG_CLEAN, "t12_1.jpg"),
        "video", "abhishek_rudra",
        "image", p_img(IMG_CLEAN, "glow_lamp_03.jpg"),
        p_img(IMG_CLEAN, "t12_1.jpg"), "zoom_out",
    ),
    ShrineSpec(
        13, "MAHA LINGA 13 / 18",
        "Pashupatinath Maha Linga", "पशुपतिनाथ महा लिंग",
        "Kathmandu, Nepal",
        "Panchamukhi Sacred Jyoti Shrine • Revered as Kedarnath's Counterpart",
        "ॐ पशुपतये नमः — Protector of All Living Beings",
        "image", p_img(IMG_CLEAN, "t13_1.jpg"),
        "image", p_img(IMG_OLD, "linga_13_1.jpg"),
        "image", p_img(IMG_CLEAN, "t13_2.jpg"),
        p_img(IMG_CLEAN, "t13_1.jpg"), "zoom_in",
    ),
    ShrineSpec(
        14, "PANCHA BHOOTA 14 / 18 • AGNI",
        "Arunachaleswarar (Agni Linga)", "अरुणाचलेश्वर (अग्नि लिंग)",
        "Tiruvannamalai, Tamil Nadu",
        "Element of Fire (Tejas) • Eternal Home of Karthigai Maha Deepam",
        "अरुणाचल शिव — Beacon of Infinite Fire During Deepotsavam",
        "video", "arunachala_deepam_lingam",
        "image", p_img(IMG_CLEAN, "t14_1.jpg"),
        "image", p_img(IMG_CLEAN, "glow_lamp_04.jpg"),
        p_img(IMG_CLEAN, "t14_1.jpg"), "zoom_in",
    ),
    ShrineSpec(
        15, "PANCHA BHOOTA 15 / 18 • VAYU",
        "Srikalahasteeswara (Vayu Linga)", "श्रीकालहस्तीश्वर (वायु लिंग)",
        "Srikalahasti, Tirupati Dist., Andhra Pradesh",
        "Element of Air (Vayu) • Ever-Flickering Sanctum Lamp Amid Stillness",
        "वायुलिङ्ग नमोऽस्तुते — Dakshina Kailasam along Swarnamukhi River",
        "image", p_img(IMG_CLEAN, "extra_kalahasti_2.jpg"),
        "image", p_img(IMG_CLEAN, "extra_kalahasti_1.jpg"),
        "video", "koti_diya_mandala",
        p_img(IMG_CLEAN, "extra_kalahasti_2.jpg"), "pan_right",
    ),
    ShrineSpec(
        16, "PANCHA BHOOTA 16 / 18 • PRITHVI",
        "Ekambareswarar (Prithvi Linga)", "एकाम्रेश्वर (पृथ्वी लिंग)",
        "Kanchipuram, Tamil Nadu",
        "Element of Earth (Prithvi) • Ancient 3,500-Yr Mango Tree Heritage",
        "पृथ्वीलिंग नमो नमः — Sacred Abode of Kanchipuram",
        "image", p_img(IMG_CLEAN, "t16_2.jpg"),
        "image", p_img(IMG_CLEAN, "t16_1.jpg"),
        "video", "abhishek_rudra",
        p_img(IMG_CLEAN, "t16_2.jpg"), "zoom_in",
    ),
    ShrineSpec(
        17, "PANCHA BHOOTA 17 / 18 • APPU",
        "Jambukeswarar (Appu Linga)", "जम्बुकेश्वर (अप्पु लिंग)",
        "Thiruvanaikaval, Tiruchirappalli, Tamil Nadu",
        "Element of Water (Appu) • Eternal Natural Spring Beneath Sanctum Lingam",
        "जम्बुकेश्वर महादेव — Flowing Grace of Akhilandeswari Sametha Shiva",
        "image", p_img(IMG_CLEAN, "t17_1.jpg"),
        "image", p_img(IMG_CLEAN, "t17_2.jpg"),
        "video", "kashi_abhishekam",
        p_img(IMG_CLEAN, "t17_1.jpg"), "zoom_in",
    ),
    ShrineSpec(
        18, "PANCHA BHOOTA 18 / 18 • AKASA",
        "Thillai Nataraja (Akasa Linga)", "चिदंबरम नटराज (आकाश लिंग)",
        "Chidambaram, Tamil Nadu",
        "Element of Space/Ether (Akasa) • Cosmic Ananda Tandava Temple",
        "ॐ नटराजाय नमः — Sacred Chidambara Rahasyam of Pure Consciousness",
        "image", p_img(IMG_CLEAN, "t18_1.jpg"),
        "image", p_img(IMG_CLEAN, "extra_ganga_aarti_1.jpg"),
        "image", p_img(IMG_CLEAN, "glow_lamp_01.jpg"),
        p_img(IMG_CLEAN, "t18_1.jpg"), "zoom_out",
    ),
]


def ease_cubic(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return 0.5 * (1.0 - math.cos(math.pi * t))


class VideoClipBank:
    """Lightweight pre-sampled frame bank for crisp watermark-free CC video clips."""

    def __init__(self, target_size: tuple[int, int] = (1200, 720)):
        self.frames: dict[str, list[np.ndarray]] = {}
        self.target_size = target_size

    def load_all(self) -> None:
        tw, th = self.target_size
        for key, src in CLIPS.items():
            cap = cv2.VideoCapture(str(src.path))
            fps = cap.get(cv2.CAP_PROP_FPS) or 25.0
            total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            s_idx = max(0, int(src.start_s * fps))
            e_idx = min(total - 1, int(src.end_s * fps))
            step = max(1, int(round(fps / 15.0)))
            x0f, y0f, x1f, y1f = src.crop_box
            collected = []
            # Fast sequential scan: seek ONCE to s_idx, then decode sequentially (30x faster!)
            if s_idx > 0:
                cap.set(cv2.CAP_PROP_POS_FRAMES, s_idx)
            cur = s_idx
            next_take = s_idx
            while cur <= e_idx and len(collected) < 150:
                ok, frame = cap.read()
                if not ok:
                    break
                if cur >= next_take:
                    fh, fw = frame.shape[:2]
                    cx0, cy0 = int(fw * x0f), int(fh * y0f)
                    cx1, cy1 = int(fw * x1f), int(fh * y1f)
                    cropped = frame[cy0:cy1, cx0:cx1]
                    ch, cw = cropped.shape[:2]
                    target_ar = tw / float(th)
                    cur_ar = cw / float(max(1, ch))
                    if cur_ar > target_ar:
                        nw = int(ch * target_ar)
                        sx = (cw - nw) // 2
                        cropped = cropped[:, sx:sx + nw]
                    else:
                        nh = int(cw / target_ar)
                        sy = (ch - nh) // 2
                        cropped = cropped[sy:sy + nh, :]
                    collected.append(cv2.resize(cropped, (tw, th), interpolation=cv2.INTER_AREA))
                    next_take += step
                cur += 1
            cap.release()
            self.frames[key] = collected
            print(f"[ClipBank] Loaded {key:25s}: {len(collected)} frames -> {tw}x{th}", flush=True)

    def sample(self, key: str, local_t: float, box_w: int, box_h: int) -> np.ndarray:
        buf = self.frames.get(key)
        if not buf:
            return np.zeros((box_h, box_w, 3), dtype=np.uint8)
        # Ping-pong smoothly across cached frames
        n = len(buf)
        raw_idx = int(local_t * 14.0) % max(1, (2 * n - 2) if n > 1 else 1)
        idx = raw_idx if raw_idx < n else (2 * n - 2 - raw_idx)
        frame = buf[max(0, min(n - 1, idx))]
        return fit_crop_bgr(frame, box_w, box_h, zoom=1.02)


class ImageBank:
    """Loads & prepares clean high-res PIL/BGR source images and warm atmospheric blurred backdrops."""

    def __init__(self) -> None:
        self.images: dict[str, np.ndarray] = {}
        self.backdrops: dict[str, np.ndarray] = {}

    def get_bgr(self, path: str) -> np.ndarray:
        if path not in self.images:
            im = Image.open(path).convert("RGB")
            arr = cv2.cvtColor(np.array(im), cv2.COLOR_RGB2BGR)
            self.images[path] = arr
        return self.images[path]

    def get_backdrop(self, path: str) -> np.ndarray:
        if path not in self.backdrops:
            im = Image.open(path).convert("RGB")
            w, h = im.size
            target_ar = W / float(H)
            if w / float(h) > target_ar:
                nw = int(h * target_ar)
                im = im.crop(((w - nw) // 2, 0, (w - nw) // 2 + nw, h))
            else:
                nh = int(w / target_ar)
                im = im.crop((0, (h - nh) // 2, w, (h - nh) // 2 + nh))
            im = im.resize((480, 270), Image.Resampling.BILINEAR).filter(ImageFilter.GaussianBlur(14))
            im = im.resize((W, H), Image.Resampling.BILINEAR)
            arr = cv2.cvtColor(np.array(im), cv2.COLOR_RGB2BGR).astype(np.float32)
            # Dark warm obsidian temple tint
            arr *= np.array([0.22, 0.24, 0.28], dtype=np.float32)  # BGR darker cool-warm amber base
            self.backdrops[path] = np.clip(arr, 0, 255).astype(np.uint8)
        return self.backdrops[path]


def fit_crop_bgr(src: np.ndarray, box_w: int, box_h: int, zoom: float = 1.0,
                 pan_x: float = 0.0, pan_y: float = 0.0, top_bias: float = 0.5) -> np.ndarray:
    """Aspect-preserving Ken Burns resize+crop filling box_w x box_h cleanly without distortion."""
    sh, sw = src.shape[:2]
    target_ar = box_w / float(box_h)
    cur_ar = sw / float(max(1, sh))
    if cur_ar > target_ar:
        crop_h = sh / zoom
        crop_w = crop_h * target_ar
    else:
        crop_w = sw / zoom
        crop_h = crop_w / target_ar
    max_dx = max(0.0, sw - crop_w)
    max_dy = max(0.0, sh - crop_h)
    cx = max(0.0, min(max_dx, (0.5 + pan_x) * max_dx))
    cy = max(0.0, min(max_dy, (top_bias + pan_y) * max_dy))
    x0, y0 = int(cx), int(cy)
    x1, y1 = max(x0 + 1, int(cx + crop_w)), max(y0 + 1, int(cy + crop_h))
    patch = src[y0:y1, x0:x1]
    return cv2.resize(patch, (box_w, box_h), interpolation=cv2.INTER_LINEAR)


def paste_framed_panel(canvas: np.ndarray, panel: np.ndarray, x: int, y: int,
                       border_bgr: tuple[int, int, int] = (72, 175, 224), border_px: int = 3) -> None:
    ph, pw = panel.shape[:2]
    # Fast half-tone drop shadow without float32 promotion
    sx0, sy0 = max(0, x + 6), max(0, y + 6)
    sx1, sy1 = min(W, x + pw + 8), min(H, y + ph + 8)
    canvas[sy0:sy1, sx0:sx1] >>= 1
    canvas[y:y + ph, x:x + pw] = panel
    cv2.rectangle(canvas, (x - border_px, y - border_px), (x + pw + border_px - 1, y + ph + border_px - 1),
                  border_bgr, border_px, lineType=cv2.LINE_AA)


_EMBER_RNG = np.random.default_rng(108)
_EMBER_COUNT = 28
_EMBER_XS = _EMBER_RNG.uniform(0.02, 0.98, _EMBER_COUNT)
_EMBER_YS = _EMBER_RNG.uniform(0.0, 1.0, _EMBER_COUNT)
_EMBER_SPEEDS = _EMBER_RNG.uniform(0.035, 0.085, _EMBER_COUNT)
_EMBER_RADII = _EMBER_RNG.integers(3, 7, _EMBER_COUNT)


def render_animated_embers(canvas: np.ndarray, global_t: float, seed_offset: int = 0) -> None:
    """Fast golden Koti Deepotsavam oil-lamp embers."""
    h, w = canvas.shape[:2]
    for i in range(_EMBER_COUNT):
        px = int(((_EMBER_XS[i] + 0.015 * math.sin(global_t * 1.1 + i + seed_offset)) % 1.0) * w)
        py = int(((_EMBER_YS[i] - global_t * _EMBER_SPEEDS[i] + 0.13 * seed_offset) % 1.0) * h)
        r = int(_EMBER_RADII[i])
        flick = 0.65 + 0.35 * math.sin(global_t * 3.2 + i * 1.7)
        c_outer = (int(35 * flick), int(155 * flick), int(245 * flick))
        c_core = (150, 235, 255)
        cv2.circle(canvas, (px, py), r, c_outer, -1, lineType=cv2.LINE_AA)
        cv2.circle(canvas, (px, py), max(1, r // 2), c_core, -1, lineType=cv2.LINE_AA)


def build_ui_overlays(tmp_dir: str) -> tuple[np.ndarray, list[np.ndarray], np.ndarray]:
    """Build crisp OpenType RGBA overlays for Opener, all 18 Shrines, and 6x3 Finale Grid."""
    layers: list[dict[str, Any]] = []

    # Layer 0: Opening Collage Banner (Zero overlap with 6 live video panels)
    layers.append({
        "rects": [
            {"x": 220, "y": 18, "w": 1480, "h": 110, "radius": 22,
             "fill": [12, 8, 5, 224], "stroke": [224, 175, 72, 230], "stroke_w": 2.4},
            {"x": 520, "y": 962, "w": 880, "h": 56, "radius": 18,
             "fill": [12, 8, 5, 218], "stroke": [224, 175, 72, 210], "stroke_w": 1.8},
        ],
        "lines": [],
        "circles": [],
        "texts": [
            {"text": "॥ ॐ नमः शिवाय • कोटि दीपोत्सवम् ॥   KOTI DEEPOTSAVAM SPECIAL", "script": "indic", "bold": True,
             "size": 31, "x": 220, "y": 28, "max_w": 1480, "align": "center", "color": [255, 224, 128, 255]},
            {"text": "ALL 18 SACRED SHIVA LINGAS • DWADASHA JYOTIRLINGAS & PANCHA BHOOTA STHALAS", "script": "ui", "bold": True,
             "size": 21, "x": 220, "y": 82, "max_w": 1480, "align": "center", "color": [255, 246, 228, 255]},
            {"text": "AUTHENTIC ABHISHEKAM • SANCTUM DARSHAN • DIVYAMANGALAM.COM", "script": "ui", "bold": True,
             "size": 21, "x": 520, "y": 976, "max_w": 880, "align": "center", "color": [255, 218, 120, 255]},
        ],
    })

    # Layers 1..18: Unobstructed Top Pills + Bottom Monumental Plaque
    for sh in SHRINES:
        layers.append({
            "rects": [
                # Top-left sacred badge pill
                {"x": 54, "y": 26, "w": 470, "h": 52, "radius": 18,
                 "fill": [16, 10, 7, 224], "stroke": [224, 175, 72, 220], "stroke_w": 2.0},
                # Top-right channel pill
                {"x": 1354, "y": 26, "w": 512, "h": 52, "radius": 18,
                 "fill": [16, 10, 7, 224], "stroke": [224, 175, 72, 200], "stroke_w": 1.8},
                # Bottom full-width unobstructed shrine plaque
                {"x": 54, "y": 822, "w": 1812, "h": 212, "radius": 22,
                 "fill": [14, 9, 6, 232], "stroke": [224, 175, 72, 225], "stroke_w": 2.4},
                # Number medal box inside plaque
                {"x": 80, "y": 850, "w": 122, "h": 122, "radius": 20,
                 "fill": [52, 30, 12, 245], "stroke": [255, 212, 102, 240], "stroke_w": 2.2},
            ],
            "lines": [
                {"x1": 226, "y1": 920, "x2": 1834, "y2": 920, "w": 1.5, "color": [224, 175, 72, 130]},
            ],
            "circles": [],
            "texts": [
                {"text": sh.badge, "script": "ui", "bold": True,
                 "size": 21, "x": 54, "y": 38, "max_w": 470, "align": "center", "color": [255, 220, 120, 255]},
                {"text": "KOTI DEEPOTSAVAM • DIVYAMANGALAM.COM", "script": "ui", "bold": True,
                 "size": 20, "x": 1354, "y": 39, "max_w": 512, "align": "center", "color": [255, 236, 185, 255]},
                {"text": f"{sh.idx:02d}", "script": "ui", "bold": True,
                 "size": 52, "x": 80, "y": 876, "max_w": 122, "align": "center", "color": [255, 224, 128, 255]},
                {"text": f"{sh.name_en}   •   {sh.name_dev}", "script": "indic", "bold": True,
                 "size": 39, "x": 230, "y": 850, "max_w": 1590, "align": "left", "color": [255, 248, 232, 255]},
                {"text": f"Location: {sh.location}   |   {sh.significance}", "script": "ui", "bold": True,
                 "size": 24, "x": 230, "y": 934, "max_w": 1590, "align": "left", "color": [125, 238, 182, 255]},
                {"text": sh.mantra, "script": "indic", "bold": False,
                 "size": 22, "x": 230, "y": 978, "max_w": 1590, "align": "left", "color": [244, 206, 136, 255]},
            ],
        })

    # Layer 19: Grand 18-Shrine Finale Footer & Header
    layers.append({
        "rects": [
            {"x": 360, "y": 24, "w": 1200, "h": 88, "radius": 22,
             "fill": [12, 8, 5, 228], "stroke": [235, 185, 78, 235], "stroke_w": 2.4},
            {"x": 260, "y": 958, "w": 1400, "h": 92, "radius": 22,
             "fill": [12, 8, 5, 228], "stroke": [235, 185, 78, 235], "stroke_w": 2.4},
        ],
        "lines": [],
        "circles": [],
        "texts": [
            {"text": "॥ हर हर महादेव • कोटि दीपोत्सवम् ॥  ALL 18 SACRED SHIVA LINGAS", "script": "indic", "bold": True,
             "size": 31, "x": 360, "y": 46, "max_w": 1200, "align": "center", "color": [255, 226, 136, 255]},
            {"text": "May Lord Shiva's Infinite Light Illuminate Your Home This Koti Deepotsavam", "script": "ui", "bold": True,
             "size": 25, "x": 260, "y": 970, "max_w": 1400, "align": "center", "color": [255, 246, 228, 255]},
            {"text": "Daily Muhurta Calendar & Sacred Timings at DIVYAMANGALAM.COM  •  Subscribe @DivyaMangalam", "script": "ui", "bold": False,
             "size": 20, "x": 260, "y": 1010, "max_w": 1400, "align": "center", "color": [125, 238, 182, 255]},
        ],
    })

    pil_layers = render_rgba_layers(layers, W, H, tmp_dir)
    # Fast tight-bounding-box overlay blend (zero full-1080p float32 allocs)
    packed_overlays = []
    for pl in pil_layers:
        arr = np.array(pl)
        bgra = arr[:, :, [2, 1, 0, 3]]
        ys_nz, xs_nz = np.where(bgra[:, :, 3] > 0)
        if len(ys_nz) == 0:
            packed_overlays.append(None)
            continue
        # Split into top band & bottom band if wide gap exists (eliminates blending middle 700px of screen!)
        regions = []
        top_mask = ys_nz < 300
        bot_mask = ys_nz >= 300
        for mask in (top_mask, bot_mask):
            if np.any(mask):
                y0, y1 = int(ys_nz[mask].min()), int(ys_nz[mask].max()) + 1
                x0, x1 = int(xs_nz[mask].min()), int(xs_nz[mask].max()) + 1
                sub = bgra[y0:y1, x0:x1]
                a = (sub[:, :, 3:4].astype(np.uint16))
                fg_pre = (sub[:, :, :3].astype(np.uint16) * a)
                inv_a = (255 - a)
                regions.append((x0, y0, x1, y1, fg_pre, inv_a, sub[:, :, :3].astype(np.uint16), a))
        packed_overlays.append(regions)
    return packed_overlays[0], packed_overlays[1:19], packed_overlays[19]


def blend_bgra(canvas: np.ndarray, regions: Any, opacity: float = 1.0) -> None:
    if not regions:
        return
    if opacity >= 0.99:
        for (x0, y0, x1, y1, fg_pre, inv_a, _, _) in regions:
            roi = canvas[y0:y1, x0:x1].astype(np.uint16)
            out = (fg_pre + roi * inv_a) // 255
            canvas[y0:y1, x0:x1] = out.astype(np.uint8)
    else:
        op_i = int(round(opacity * 255))
        for (x0, y0, x1, y1, _, _, fg, a) in regions:
            eff_a = (a * op_i) // 255
            roi = canvas[y0:y1, x0:x1].astype(np.uint16)
            out = (fg * eff_a + roi * (255 - eff_a)) // 255
            canvas[y0:y1, x0:x1] = out.astype(np.uint8)


def build_finale_mosaic_grid(img_bank: ImageBank) -> np.ndarray:
    """Create a gleaming 6x3 collage canvas showcasing all 18 Sacred Shiva Lingas with labels."""
    base = np.full((H, W, 3), (12, 8, 6), dtype=np.uint8)
    # Warm golden ambient backdrop from glow lamp
    lamp_bg = img_bank.get_backdrop(p_img(IMG_CLEAN, "glow_lamp_04.jpg"))
    base = cv2.addWeighted(base, 0.55, lamp_bg, 0.45, 0)

    cols, rows = 6, 3
    margin_x, top_y = 54, 132
    gap_x, gap_y = 18, 16
    cell_w = (W - 2 * margin_x - (cols - 1) * gap_x) // cols   # ~287px
    cell_h = 248                                               # 3*248 + 2*16 = 776 -> ends at 908!

    for idx, sh in enumerate(SHRINES):
        r, c = divmod(idx, cols)
        x = margin_x + c * (cell_w + gap_x)
        y = top_y + r * (cell_h + gap_y)
        src = img_bank.get_bgr(sh.thumb_path)
        tb = 0.16 if sh.idx == 5 else 0.38
        zm = 1.24 if sh.idx == 5 else 1.04
        thumb = fit_crop_bgr(src, cell_w, cell_h - 32, zoom=zm, top_bias=tb)
        paste_framed_panel(base, thumb, x, y, border_bgr=(72, 175, 224), border_px=2)
        # Clean dark name ribbon under each of 18 thumbnails
        cv2.rectangle(base, (x, y + cell_h - 32), (x + cell_w, y + cell_h), (24, 15, 9), -1)
        cv2.rectangle(base, (x, y + cell_h - 32), (x + cell_w, y + cell_h), (72, 175, 224), 1)
        label_word = "Chidambaram" if sh.idx == 18 else sh.name_en.split()[0]
        short_name = f"{sh.idx:02d}. {label_word}"
        cv2.putText(base, short_name, (x + 8, y + cell_h - 10),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.55, (230, 245, 255), 1, cv2.LINE_AA)
    return base


def write_metadata(chapters: list[tuple[float, ShrineSpec]]) -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    lines = [
        "॥ ॐ नमः शिवाय • कोटि दीपोत्सवम् ॥",
        "Special Koti Deepotsavam Sacred Collage celebrating all 18 Sacred Shiva Lingas across Bharat & Nepal:",
        "All 12 Canonical Dwadasha Jyotirlingas + Pashupatinath Maha Linga + All 5 Pancha Bhoota Sthala Lingas,",
        "featuring authentic Garbhagriha Abhishekam & Aarti Darshan video clips alongside real temple photographs.",
        "",
        "TIMESTAMPS / CHAPTERS:",
        "00:00 Koti Deepotsavam Live Sacred Collage Intro",
    ]
    for ts, sh in chapters:
        mm, ss = divmod(int(round(ts)), 60)
        lines.append(f"{mm:02d}:{ss:02d} {sh.idx:02d}. {sh.name_en} ({sh.location})")
    mm_end, ss_end = divmod(171, 60)
    lines.extend([
        f"{mm_end:02d}:{ss_end:02d} Grand 18-Linga Illuminated Finale Mosaic",
        "",
        "Daily Vedic Calendar, Shubh Muhurta, Rahu Kaal & Abhijit Muhurta: https://divyamangalam.com",
        "",
        "CREDITS & CREATIVE COMMONS ATTRIBUTION (CC BY):",
        "- Devotional Song: 'बारह ज्योतिर्लिंगों की स्तुति | Divine Hymn: Twelve Jyotirlingas' (YouTube ID: fpG3HoEM3u0) — Creative Commons Attribution (reuse allowed).",
        "- Sanctum Abhishekam, Aarti & Temple Footage: Creative Commons Attribution (YouTube IDs: nn7yI0JkJ84, aTBXece6Kn0, yCy82HW4weQ, _0F_a3BH70E, QG-MubCH1Y0, 2RZ394geeG0, C2lVSWBpvaU, rXhL1eRX8fc).",
        "- Temple & Dev Deepawali Photography: Wikimedia Commons contributors (CC BY / CC BY-SA / CC0).",
        "",
        "#KotiDeepotsavam #18Jyotirlingas #12Jyotirlingas #OmNamahShivaya #ShivaAbhishekam #KarthikaDeepotsavam #PanchaBhootaSthalas #DivyaMangalam",
    ])
    meta = {
        "title": "Koti Deepotsavam: All 18 Sacred Shiva Lingas Darshan Collage (12 Jyotirlingas + Pancha Bhootas)",
        "description": "\n".join(lines),
        "tags": [
            "Koti Deepotsavam", "18 Jyotirlingas", "12 Jyotirlingas", "Dwadasha Jyotirlinga",
            "Lord Shiva", "Shiva Abhishekam", "Karthika Deepotsavam", "Pancha Bhoota Sthala",
            "Somnath", "Mallikarjuna Srisailam", "Mahakaleshwar Ujjain", "Kashi Vishwanath",
            "Kedarnath", "Pashupatinath", "Tiruvannamalai Arunachala", "DivyaMangalam"
        ],
        "category": "22",  # People & Blogs / Heritage
        "privacyStatus": "public",
        "selfDeclaredMadeForKids": False,
    }
    OUT_META.write_text(json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8")
    print("Wrote YouTube metadata:", OUT_META)


def main() -> None:
    preview_only = "--preview" in sys.argv
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
    enc_flags = detect_best_video_encoder(ffmpeg_exe)
    print(f"Using encoder flags: {' '.join(enc_flags)} | preview={preview_only} | output: {OUT_MP4}", flush=True)

    clip_bank = VideoClipBank(target_size=(1160, 690))
    clip_bank.load_all()
    img_bank = ImageBank()

    with tempfile.TemporaryDirectory() as tmp_dir:
        overlay_open, overlays_shrines, overlay_finale = build_ui_overlays(tmp_dir)
    finale_grid_bg = build_finale_mosaic_grid(img_bank)

    OPEN_S = 15.0
    FINALE_S = 14.3
    SHRINE_S = (SONG_DURATION - OPEN_S - FINALE_S) / len(SHRINES)
    total_frames = int(round(SONG_DURATION * FPS))

    chapters: list[tuple[float, ShrineSpec]] = []
    for k, sh in enumerate(SHRINES):
        chapters.append((OPEN_S + k * SHRINE_S, sh))
    write_metadata(chapters)

    opener_panels = [
        ("video", "abhishek_rudra", "Rudra Abhishekam"),
        ("video", "ujjain_bhasma_lingam", "Mahakaleshwar Bhasma Aarti"),
        ("video", "kashi_abhishekam", "Kashi Vishwanath Abhishekam"),
        ("video", "somnath_aarti", "Somnath Garbhagriha Aarti"),
        ("video", "koti_diya_mandala", "Koti Deepotsavam Lamps"),
        ("video", "arunachala_deepam_lingam", "Arunachala Deepam Alankaram"),
    ]
    opener_bg = img_bank.get_backdrop(p_img(IMG_CLEAN, "glow_lamp_01.jpg"))

    prev_frame = np.zeros((H, W, 3), dtype=np.uint8)
    crossfade_frames = int(0.45 * FPS)
    shrine_frames = int(round(SHRINE_S * FPS))
    open_frames = int(round(OPEN_S * FPS))

    def render_opener_frame(f: int, g_t: float) -> np.ndarray:
        canvas = opener_bg.copy()
        pw, ph = 594, 386
        gap_x, gap_y = 18, 20
        start_x, start_y = 51, 144
        for idx, (ptype, pkey, plbl) in enumerate(opener_panels):
            r, c = divmod(idx, 3)
            px = start_x + c * (pw + gap_x)
            py = start_y + r * (ph + gap_y)
            panel = clip_bank.sample(pkey, g_t + idx * 1.1, pw, ph)
            paste_framed_panel(canvas, panel, px, py, border_bgr=(78, 185, 232), border_px=3)
            cv2.rectangle(canvas, (px, py + ph - 34), (px + pw, py + ph), (16, 10, 6), -1)
            cv2.putText(canvas, plbl, (px + 14, py + ph - 10),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.65, (140, 225, 255), 2, cv2.LINE_AA)
        render_animated_embers(canvas, g_t, seed_offset=0)
        fade_banner = 1.0 if g_t < 1.2 else (0.95 if g_t < 9.5 else 0.72)
        blend_bgra(canvas, overlay_open, opacity=fade_banner)
        if f < int(0.6 * FPS):
            a = f / float(0.6 * FPS)
            canvas = cv2.convertScaleAbs(canvas, alpha=a, beta=0)
        return canvas

    def render_shrine_frame(sh_idx: int, local_f: int, local_total: int, g_t: float) -> np.ndarray:
        sh = SHRINES[sh_idx]
        p = local_f / float(max(1, local_total - 1))
        e = ease_cubic(p)
        local_t = local_f / float(FPS)

        canvas = img_bank.get_backdrop(sh.thumb_path).copy()

        hw, hh = 1160, 690
        if sh.hero_type == "video":
            hero = clip_bank.sample(sh.hero_key, local_t, hw, hh)
        else:
            src = img_bank.get_bgr(sh.hero_key)
            if sh.motion == "zoom_in":
                hero = fit_crop_bgr(src, hw, hh, zoom=1.02 + 0.08 * e, top_bias=0.40)
            elif sh.motion == "zoom_out":
                hero = fit_crop_bgr(src, hw, hh, zoom=1.10 - 0.08 * e, top_bias=0.40)
            elif sh.motion == "pan_right":
                hero = fit_crop_bgr(src, hw, hh, zoom=1.08, pan_x=-0.35 + 0.70 * e, top_bias=0.42)
            elif sh.motion == "pan_left":
                hero = fit_crop_bgr(src, hw, hh, zoom=1.08, pan_x=0.35 - 0.70 * e, top_bias=0.42)
            elif sh.motion == "pan_up_kedarnath":
                hero = fit_crop_bgr(src, hw, hh, zoom=1.22, pan_y=-0.10, top_bias=0.18)
            else:
                hero = fit_crop_bgr(src, hw, hh, zoom=1.04 + 0.06 * e, top_bias=0.42)
        paste_framed_panel(canvas, hero, 54, 104, border_bgr=(72, 175, 224), border_px=3)

        iw, ih = 624, 334
        if sh.inset_top_type == "video":
            top_in = clip_bank.sample(sh.inset_top_key, local_t + 1.5, iw, ih)
        else:
            top_in = fit_crop_bgr(img_bank.get_bgr(sh.inset_top_key), iw, ih, zoom=1.04 + 0.05 * e, top_bias=0.38)
        paste_framed_panel(canvas, top_in, 1242, 104, border_bgr=(72, 175, 224), border_px=3)

        if sh.inset_bot_type == "video":
            bot_in = clip_bank.sample(sh.inset_bot_key, local_t + 4.0, iw, ih)
        else:
            bot_in = fit_crop_bgr(img_bank.get_bgr(sh.inset_bot_key), iw, ih, zoom=1.06 - 0.04 * e, top_bias=0.42)
        paste_framed_panel(canvas, bot_in, 1242, 460, border_bgr=(72, 175, 224), border_px=3)

        render_animated_embers(canvas, g_t, seed_offset=sh_idx + 1)
        blend_bgra(canvas, overlays_shrines[sh_idx])

        prog_w = int((sh_idx + p) / len(SHRINES) * (W - 108))
        cv2.rectangle(canvas, (54, 1044), (W - 54, 1050), (35, 22, 14), -1)
        cv2.rectangle(canvas, (54, 1044), (54 + prog_w, 1050), (76, 198, 250), -1)
        return canvas

    def render_finale_frame(rel: int, tot_fin: int, g_t: float) -> np.ndarray:
        p = rel / float(max(1, tot_fin))
        zoom = 1.0 + 0.03 * ease_cubic(p)
        cur_frame = fit_crop_bgr(finale_grid_bg, W, H, zoom=zoom, top_bias=0.5)
        render_animated_embers(cur_frame, g_t, seed_offset=99)
        blend_bgra(cur_frame, overlay_finale)
        return cur_frame

    if preview_only:
        prev_dir = SCRATCH / "render_previews"
        prev_dir.mkdir(parents=True, exist_ok=True)
        cv2.imwrite(str(prev_dir / "p0_opener.jpg"), render_opener_frame(120, 4.0))
        for s_i in [0, 2, 6, 12, 13, 16, 17]:
            cv2.imwrite(str(prev_dir / f"p_shrine_{s_i+1:02d}.jpg"), render_shrine_frame(s_i, 120, shrine_frames, 20.0 + s_i * 8.6))
        cv2.imwrite(str(prev_dir / "p9_finale.jpg"), render_finale_frame(120, 420, 175.0))
        print("Saved preview frames in:", prev_dir, flush=True)
        return

    cmd = [
        ffmpeg_exe, "-y",
        "-f", "rawvideo", "-vcodec", "rawvideo", "-pix_fmt", "bgr24",
        "-s", f"{W}x{H}", "-r", str(FPS), "-i", "pipe:0",
        "-i", str(AUDIO_SONG),
        *enc_flags, "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
        "-af", f"loudnorm=I=-14:TP=-1.5:LRA=11,afade=t=in:st=0:d=0.6,afade=t=out:st={SONG_DURATION - 2.5:.2f}:d=2.4",
        "-t", f"{SONG_DURATION:.2f}",
        "-movflags", "+faststart",
        str(OUT_MP4),
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    assert proc.stdin is not None

    try:
        for f in range(total_frames):
            g_t = f / float(FPS)

            if f < open_frames:
                cur_frame = render_opener_frame(f, g_t)
            elif f < open_frames + len(SHRINES) * shrine_frames:
                rel = f - open_frames
                sh_idx = min(len(SHRINES) - 1, rel // shrine_frames)
                local_f = rel % shrine_frames
                cur_frame = render_shrine_frame(sh_idx, local_f, shrine_frames, g_t)
                if local_f < crossfade_frames:
                    alpha = ease_cubic(local_f / float(crossfade_frames))
                    cur_frame = cv2.addWeighted(prev_frame, 1.0 - alpha, cur_frame, alpha, 0.0)
            else:
                rel = f - (open_frames + len(SHRINES) * shrine_frames)
                tot_fin = max(1, total_frames - (open_frames + len(SHRINES) * shrine_frames))
                cur_frame = render_finale_frame(rel, tot_fin, g_t)
                if rel < crossfade_frames:
                    alpha = ease_cubic(rel / float(crossfade_frames))
                    cur_frame = cv2.addWeighted(prev_frame, 1.0 - alpha, cur_frame, alpha, 0.0)
                tail_frames = int(1.8 * FPS)
                if (total_frames - f) < tail_frames:
                    fade = max(0.0, (total_frames - f) / float(tail_frames))
                    cur_frame = cv2.convertScaleAbs(cur_frame, alpha=fade, beta=0)

            prev_frame = cur_frame
            proc.stdin.write(cur_frame.tobytes())
            if f % 450 == 0:
                print(f"[Render] {f}/{total_frames} frames ({100.0 * f / total_frames:.1f}%)", flush=True)
    finally:
        proc.stdin.close()
        rc = proc.wait()
        if rc != 0:
            raise RuntimeError(f"FFmpeg encode failed with code {rc}")
        print(f"SUCCESS! Rendered {OUT_MP4} ({OUT_MP4.stat().st_size / (1024*1024):.1f} MB)")


if __name__ == "__main__":
    main()
