"""
build_brahmamokkate_annamayya_movie.py
====================================
Full HD 16:9 (1920x1080 @ 30fps) devotional storytelling short movie:
Tallapaka Annamacharya's "Brahmamokkate Parabrahmamokkate" (11 Scenes).

Reuses CinemaEngine helpers from cinema_engine.py with per-scene speech-locked
variable pacing, Windows DirectWrite Telugu typography (Nirmala UI), minimalist
lower-third lyric cards (respecting top space & user request for minimal info),
optical diya glow, bokeh particles, and CC-BY Saraswati Veena + Charon voice mix.
"""

from __future__ import annotations

import json
import math
import os
import shutil
import subprocess
import sys
import tempfile
import time
from dataclasses import dataclass

import cv2
import imageio_ffmpeg
import numpy as np

from cinema_engine import (
    BokehParticleSystem,
    CinemaEngine,
    _load_png_bgr_alpha,
    build_vignette_u16,
    compute_camera_transform,
    detect_best_video_encoder,
    ease_in_out_cubic,
    prepare_oversampled_canvas,
)

ARTIFACTS_DIR = r"C:\Users\kedar\.gemini\antigravity\brain\16481f09-77f8-4144-b8d0-1fa201fcae79"
SCRATCH_DIR = os.path.join(ARTIFACTS_DIR, "scratch")
TIMELINE_JSON = os.path.join(SCRATCH_DIR, "brahmamokkate_timeline.json")
MASTER_AUDIO_WAV = os.path.join(SCRATCH_DIR, "brahmamokkate_master_audio.wav")

DIVYA_OUT_MP4 = r"c:\Users\kedar\Downloads\DivyaMangalam\images\brahmamokkate_annamayya_movie.mp4"
DIVYA_META_JSON = r"c:\Users\kedar\Downloads\DivyaMangalam\images\brahmamokkate_annamayya_movie_youtube_metadata.json"
WORKSPACE_OUT_MP4 = r"c:\Users\kedar\Downloads\Prediction\brahmamokkate_annamayya_movie.mp4"

WIDTH = 1920
HEIGHT = 1080
FPS = 30
OVERSAMPLE = 1.2
TRANSITION_S = 1.0


@dataclass(frozen=True)
class SceneSpec:
    id: int
    image_path: str
    telugu_l1: str
    telugu_l2: str
    english_essence: str
    motion_style: str
    particle_theme: str
    bloom_strength: float
    flicker_amp: float
    warmth_boost: float
    chapter_label: str


SCENES: list[SceneSpec] = [
    SceneSpec(
        id=1,
        image_path=os.path.join(SCRATCH_DIR, "prepared", "scene_01.jpg"),
        # Scene 1 artwork already displays the full Pallavi in golden dawn sky.
        telugu_l1="",
        telugu_l2="పల్లవి  •  బ్రహ్మమొక్కటే పరబ్రహ్మమొక్కటే",
        english_essence="One Supreme Reality (Para-Brahman) dwells equally within all creation.",
        motion_style="top_safe_zoom",
        particle_theme="gold_motes",
        bloom_strength=0.20,
        flicker_amp=0.05,
        warmth_boost=1.02,
        chapter_label="Pallavi — The Supreme Oneness",
    ),
    SceneSpec(
        id=2,
        image_path=os.path.join(ARTIFACTS_DIR, "scene2_equality_before_god_1796110647379.jpg"),
        telugu_l1="కందువగు హీనాధికము లిందు లేవు",
        telugu_l2="అందరికి శ్రీహరే అంతరాత్మ",
        english_essence="Neither high nor low exists here — Lord Sri Hari shines within every heart.",
        motion_style="pan_right",
        particle_theme="gold_motes",
        bloom_strength=0.22,
        flicker_amp=0.05,
        warmth_boost=1.03,
        chapter_label="Charanam 1A — No High or Low",
    ),
    SceneSpec(
        id=3,
        image_path=os.path.join(ARTIFACTS_DIR, "scene3_all_creatures_one_soul_1796110790386.jpg"),
        telugu_l1="ఇందులో జంతుకులమంతా నొక్కటే",
        telugu_l2="అందరికి శ్రీహరే అంతరాత్మ",
        english_essence="Every living creature breathes through the very same indwelling Lord.",
        motion_style="zoom_in",
        particle_theme="petals",
        bloom_strength=0.20,
        flicker_amp=0.04,
        warmth_boost=1.02,
        chapter_label="Charanam 1B — All Creatures Share One Soul",
    ),
    SceneSpec(
        id=4,
        image_path=os.path.join(SCRATCH_DIR, "prepared", "scene_04.jpg"),
        telugu_l1="నిండార రాజు నిద్రించు నిద్రయు నొకటే",
        telugu_l2="అంటనే బంటు నిద్ర అదియు నొకటే",
        english_essence="The deep sleep of a silk-clad king and a humble watchman is one and the same.",
        motion_style="zoom_in",
        particle_theme="embers",
        bloom_strength=0.25,
        flicker_amp=0.08,
        warmth_boost=1.04,
        chapter_label="Charanam 2A — Equal Sleep of King & Guard",
    ),
    SceneSpec(
        id=5,
        image_path=os.path.join(ARTIFACTS_DIR, "scene_5_same_earth_footprints_v3_1796110847820.jpg"),
        telugu_l1="మెండైన బ్రాహ్మణుడు మెట్టు భూమి యొకటే",
        telugu_l2="చండాలుడుండేటి సరిభూమి యొకటే",
        english_essence="Scholar and labourer walk barefoot leaving identical footprints on the same earth.",
        motion_style="pan_left",
        particle_theme="gold_motes",
        bloom_strength=0.20,
        flicker_amp=0.04,
        warmth_boost=1.03,
        chapter_label="Charanam 2B — The Same Earth Beneath All Feet",
    ),
    SceneSpec(
        id=6,
        image_path=os.path.join(ARTIFACTS_DIR, "scene_6_celestials_nature_v2_1796110821472.jpg"),
        telugu_l1="అనుగు దేవతలకును అల కామ సుఖమొకటే",
        telugu_l2="ఘనకీట పశువులకు కామ సుఖము ఒకటే",
        english_essence="Celestials above and tiny creatures below share the same tender joy of life.",
        motion_style="zoom_in",
        particle_theme="petals",
        bloom_strength=0.22,
        flicker_amp=0.05,
        warmth_boost=1.02,
        chapter_label="Charanam 3A — Same Joy in Celestials & Nature",
    ),
    SceneSpec(
        id=7,
        image_path=os.path.join(ARTIFACTS_DIR, "scene7_day_and_night_equal_1796110803313.jpg"),
        telugu_l1="దినమహోరాత్రములు తెగి ధనాఢ్యునకొకటే",
        telugu_l2="వొనర నిరుపేదకును ఒక్కటే అవియు",
        english_essence="Sunrise and starry night pass alike over grand mansions and modest huts.",
        motion_style="pan_right",
        particle_theme="embers",
        bloom_strength=0.24,
        flicker_amp=0.06,
        warmth_boost=1.03,
        chapter_label="Charanam 3B — Day & Night Are Equal",
    ),
    SceneSpec(
        id=8,
        image_path=os.path.join(ARTIFACTS_DIR, "scene_8_hunger_satisfied_v2_1796110863193.jpg"),
        telugu_l1="కొరలు శిష్టాన్నములు గొను నాకలొకటే",
        telugu_l2="తిరుగు దుష్టాన్నములు దిను నాకలొకటే",
        english_essence="Once hunger is satisfied, royal feast and simple grain bring equal peace.",
        motion_style="zoom_out",
        particle_theme="embers",
        bloom_strength=0.22,
        flicker_amp=0.06,
        warmth_boost=1.03,
        chapter_label="Charanam 4A — Peace Beyond Royal & Simple Food",
    ),
    SceneSpec(
        id=9,
        image_path=os.path.join(ARTIFACTS_DIR, "scene_9_breeze_filth_fragrance_1796110837485.jpg"),
        telugu_l1="పరగ దుర్గంధములపై వాయువునొకటే",
        telugu_l2="వరుస పరిమళముపై వాయువునొకటే",
        english_essence="The sweeping breeze blows impartially across murky water and fragrant jasmine.",
        motion_style="pan_left",
        particle_theme="petals",
        bloom_strength=0.18,
        flicker_amp=0.04,
        warmth_boost=1.01,
        chapter_label="Charanam 4B — One Breeze Over All",
    ),
    SceneSpec(
        id=10,
        image_path=os.path.join(ARTIFACTS_DIR, "scene_10_same_sun_elephant_dog_1796110842935.jpg"),
        telugu_l1="కడగి ఏనుగు మీద కాయు ఎండొకటే",
        telugu_l2="పుడమి శునకము మీద బొలయు నెండొకటే",
        english_essence="Warm sunlight rests with equal grace upon temple elephant and village dog.",
        motion_style="zoom_out",
        particle_theme="gold_motes",
        bloom_strength=0.21,
        flicker_amp=0.05,
        warmth_boost=1.03,
        chapter_label="Charanam 5A — Same Sun on Elephant & Dog",
    ),
    SceneSpec(
        id=11,
        image_path=os.path.join(ARTIFACTS_DIR, "scene_11_finale_venkateswara_1796110849086.jpg"),
        telugu_l1="కడుపుణ్యులను పాపకర్ములను సరిగావ",
        telugu_l2="జడియు శ్రీ వేంకటేశ్వరుని నామమొకటే",
        english_essence="Saint and seeker alike find equal refuge in the name of Lord Sri Venkateswara.",
        motion_style="top_safe_zoom",
        particle_theme="harathi_sparks",
        bloom_strength=0.28,
        flicker_amp=0.08,
        warmth_boost=1.05,
        chapter_label="Charanam 5B — The One Refuge of Sri Venkateswara",
    ),
]


_WPF_LOWER_THIRD_PS1 = r'''
param([string]$ManifestJson)
Add-Type -AssemblyName PresentationCore
Add-Type -AssemblyName PresentationFramework
Add-Type -AssemblyName WindowsBase

$spec = Get-Content -Raw -Encoding UTF8 $ManifestJson | ConvertFrom-Json

function New-Brush($r, $g, $b, $a) {
    $br = New-Object System.Windows.Media.SolidColorBrush ([System.Windows.Media.Color]::FromArgb([byte]$a, [byte]$r, [byte]$g, [byte]$b))
    $br.Freeze()
    return $br
}

$darkFill   = New-Brush 10 8 15 178
$goldBorder = New-Brush 235 182 65 190
$innerGold  = New-Brush 255 225 140 60
$goldBright = New-Brush 255 232 145 255
$whiteText  = New-Brush 246 244 238 242
$dotActive  = New-Brush 255 215 75 245
$dotIdle    = New-Brush 160 150 130 120
$wmBrush    = New-Brush 255 236 185 118

$goldPen = New-Object System.Windows.Media.Pen($goldBorder, 1.5); $goldPen.Freeze()
$innerPen = New-Object System.Windows.Media.Pen($innerGold, 1.0); $innerPen.Freeze()

$tfTelBold = New-Object System.Windows.Media.Typeface(
    (New-Object System.Windows.Media.FontFamily("Nirmala UI")),
    [System.Windows.FontStyles]::Normal,
    [System.Windows.FontWeights]::Bold,
    [System.Windows.FontStretches]::Normal
)
$tfLatSemi = New-Object System.Windows.Media.Typeface(
    (New-Object System.Windows.Media.FontFamily("Segoe UI")),
    [System.Windows.FontStyles]::Normal,
    [System.Windows.FontWeights]::SemiBold,
    [System.Windows.FontStretches]::Normal
)

function New-Text($txt, $tf, $sz, $brush) {
    return New-Object System.Windows.Media.FormattedText(
        [string]$txt,
        [System.Globalization.CultureInfo]::InvariantCulture,
        [System.Windows.FlowDirection]::LeftToRight,
        $tf, [double]$sz, $brush, 1.0
    )
}

function Save-Visual($dv, $w, $h, $outPath) {
    $rtb = New-Object System.Windows.Media.Imaging.RenderTargetBitmap([int]$w, [int]$h, 96, 96, [System.Windows.Media.PixelFormats]::Pbgra32)
    $rtb.Render($dv)
    $enc = New-Object System.Windows.Media.Imaging.PngBitmapEncoder
    $enc.Frames.Add([System.Windows.Media.Imaging.BitmapFrame]::Create($rtb))
    $fs = [System.IO.File]::Open($outPath, [System.IO.FileMode]::Create)
    $enc.Save($fs)
    $fs.Close()
}

$W = [double]$spec.width
$H = [double]$spec.height
$nScenes = [int]$spec.scenes.Count

foreach ($sc in $spec.scenes) {
    $dv = New-Object System.Windows.Media.DrawingVisual
    $dc = $dv.RenderOpen()

    $hasTwoTel = -not [string]::IsNullOrWhiteSpace($sc.telugu_l1)
    $cw = if ($hasTwoTel) { 1380.0 } else { 1040.0 }
    $ch = if ($hasTwoTel) { 142.0 } else { 100.0 }
    $cx0 = ($W - $cw) / 2.0
    $cy0 = $H - $ch - 28.0

    $dc.DrawRoundedRectangle($darkFill, $goldPen, (New-Object System.Windows.Rect($cx0, $cy0, $cw, $ch)), 16, 16)
    $dc.DrawRoundedRectangle($null, $innerPen, (New-Object System.Windows.Rect(($cx0 + 5), ($cy0 + 5), ($cw - 10), ($ch - 10))), 12, 12)

    # Discreet 11-dot progress indicator along top edge of card
    $dotsW = ($nScenes - 1) * 22.0
    $dotX0 = ($W - $dotsW) / 2.0
    for ($i = 0; $i -lt $nScenes; $i++) {
        $dx = $dotX0 + $i * 22.0
        $dy = $cy0 + 15.0
        $r = if (($i + 1) -eq [int]$sc.id) { 4.2 } else { 2.6 }
        $col = if (($i + 1) -eq [int]$sc.id) { $dotActive } else { $dotIdle }
        $dc.DrawEllipse($col, $null, (New-Object System.Windows.Point($dx, $dy)), $r, $r)
    }

    if ($hasTwoTel) {
        $t1 = New-Text $sc.telugu_l1 $tfTelBold 29 $goldBright
        $t2 = New-Text $sc.telugu_l2 $tfTelBold 29 $goldBright
        $te = New-Text $sc.english_essence $tfLatSemi 20 $whiteText
        $dc.DrawText($t1, (New-Object System.Windows.Point((($W - $t1.Width) / 2.0), ($cy0 + 24))))
        $dc.DrawText($t2, (New-Object System.Windows.Point((($W - $t2.Width) / 2.0), ($cy0 + 62))))
        $dc.DrawText($te, (New-Object System.Windows.Point((($W - $te.Width) / 2.0), ($cy0 + 104))))
    } else {
        $t2 = New-Text $sc.telugu_l2 $tfTelBold 26 $goldBright
        $te = New-Text $sc.english_essence $tfLatSemi 20 $whiteText
        $dc.DrawText($t2, (New-Object System.Windows.Point((($W - $t2.Width) / 2.0), ($cy0 + 25))))
        $dc.DrawText($te, (New-Object System.Windows.Point((($W - $te.Width) / 2.0), ($cy0 + 62))))
    }

    $dc.Close()
    Save-Visual $dv $W $H $sc.out_png
}

# Subtle corner signature only (no cluttered top badges)
$dvW = New-Object System.Windows.Media.DrawingVisual
$dcW = $dvW.RenderOpen()
$tSig = New-Text "divyamangalam.com" $tfLatSemi 16 $wmBrush
$dcW.DrawText($tSig, (New-Object System.Windows.Point(($W - $tSig.Width - 28), ($H - $tSig.Height - 10))))
$dcW.Close()
Save-Visual $dvW $W $H $spec.watermark_png
'''


def scene_camera_transform(
    style: str,
    progress: float,
    sec: float,
    canvas_w: int,
    canvas_h: int,
    out_w: int,
    out_h: int,
) -> np.ndarray:
    """Compute smooth 2D affine matrix calibrated to 1.2x oversampled canvas so full width/headroom stays intact."""
    e = ease_in_out_cubic(progress)
    base_fit = out_w / float(canvas_w)  # ~0.8333 fits full source width at 1.0x
    breath = 0.003 * math.sin(2.0 * math.pi * 0.16 * sec)
    cx_base = canvas_w / 2.0
    cy_base = canvas_h / 2.0

    if style == "top_safe_zoom":
        zoom = base_fit * (1.005 + 0.055 * e) + breath * base_fit
        half_out_src_h = (out_h / 2.0) / zoom
        cy = min(cy_base, half_out_src_h + (cy_base - half_out_src_h) * 0.14)
        M = cv2.getRotationMatrix2D((cx_base, cy), 0.0, zoom)
        M[0, 2] += (out_w / 2.0 - cx_base)
        M[1, 2] += (out_h / 2.0 - cy)
        return M

    # Standard shots use gentle 1.02x..1.14x relative zoom around full image width (no tight 1.38x head crop)
    choreo: dict[str, tuple[float, float, float, float]] = {
        "zoom_in":   (base_fit * (1.02 + 0.11 * e + breath), cx_base, cy_base, 0.0),
        "zoom_out":  (base_fit * (1.13 - 0.10 * e + breath), cx_base, cy_base, 0.0),
        "pan_right": (base_fit * (1.07 + 0.03 * e + breath), cx_base - 65.0 + 130.0 * e, cy_base, 0.0),
        "pan_left":  (base_fit * (1.07 + 0.03 * e + breath), cx_base + 65.0 - 130.0 * e, cy_base, 0.0),
    }
    zoom, cx, cy, rot = choreo.get(style, choreo["zoom_in"])
    # Clamp pan/center so border reflection never triggers
    half_w = (out_w / 2.0) / zoom
    half_h = (out_h / 2.0) / zoom
    cx = max(half_w + 1.0, min(canvas_w - half_w - 1.0, cx))
    cy = max(half_h + 1.0, min(canvas_h - half_h - 1.0, cy))
    M = cv2.getRotationMatrix2D((cx, cy), rot, zoom)
    M[0, 2] += (out_w / 2.0 - cx)
    M[1, 2] += (out_h / 2.0 - cy)
    return M


def render_lower_third_overlays(scenes: list[SceneSpec], tmp_dir: str) -> tuple[list[tuple[np.ndarray, np.ndarray]], tuple[np.ndarray, np.ndarray]]:
    """Render minimal, crisp Telugu + English lower-third cards using Windows DirectWrite."""
    manifest_path = os.path.join(tmp_dir, "manifest.json")
    ps1_path = os.path.join(tmp_dir, "render_lt.ps1")
    wm_png = os.path.join(tmp_dir, "wm.png")

    manifest = {
        "width": WIDTH,
        "height": HEIGHT,
        "watermark_png": wm_png,
        "scenes": [
            {
                "id": sc.id,
                "telugu_l1": sc.telugu_l1,
                "telugu_l2": sc.telugu_l2,
                "english_essence": sc.english_essence,
                "out_png": os.path.join(tmp_dir, f"sc_{sc.id:02d}.png"),
            }
            for sc in scenes
        ],
    }
    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)
    with open(ps1_path, "w", encoding="utf-8-sig") as f:
        f.write(_WPF_LOWER_THIRD_PS1)

    subprocess.run(
        ["powershell", "-ExecutionPolicy", "Bypass", "-File", ps1_path, "-ManifestJson", manifest_path],
        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE
    )
    overlays = [_load_png_bgr_alpha(s["out_png"]) for s in manifest["scenes"]]
    wm_bgr, wm_a = _load_png_bgr_alpha(wm_png)
    return overlays, (wm_bgr, wm_a)


def blend_bottom_band(frame: np.ndarray, ov_bgr: np.ndarray, ov_alpha: np.ndarray, mult: float, y_start: int = 890) -> None:
    """Fast bottom-band-only alpha composite (keeps top ~82% completely untouched)."""
    if mult <= 0.004:
        return
    a = (ov_alpha[y_start:, :] * mult)[:, :, np.newaxis]
    roi = frame[y_start:, :].astype(np.float32)
    frame[y_start:, :] = np.clip(roi * (1.0 - a) + ov_bgr[y_start:, :].astype(np.float32) * a, 0, 255).astype(np.uint8)


def banner_alpha_for_frame(lf: int, scene_frames: int) -> float:
    start_f = int(0.45 * FPS)
    in_f = int(1.35 * FPS)
    end_f = max(in_f + 2, scene_frames - int(0.55 * FPS))
    out_f = max(in_f + 1, end_f - int(1.25 * FPS))
    if lf < start_f or lf > end_f:
        return 0.0
    if lf < in_f:
        return (lf - start_f) / float(in_f - start_f)
    if lf > out_f:
        return 1.0 - (lf - out_f) / float(end_f - out_f)
    return 1.0


def build_youtube_metadata(timeline_scenes: list[dict]) -> dict:
    chapters = []
    for ts, sc in zip(timeline_scenes, SCENES):
        st = ts["scene_start_s"]
        m, s = int(st // 60), int(st % 60)
        chapters.append(f"{m:02d}:{s:02d} - Scene {sc.id}: {sc.chapter_label}")

    return {
        "title": "Brahmamokkate Parabrahmamokkate | Annamayya Devotional Story (Telugu Lyrics & Meaning) | Divya Mangalam",
        "description": (
            "Experience Tallapaka Annamacharya's timeless Advaita & Bhakti sankirtana 'Brahmamokkate Parabrahmamokkate' "
            "as a visual devotional short story across all 11 scenes — portraying Sri Hari as the one indwelling soul "
            "within king and watchman, scholar and labourer, elephant and dog, sage and seeker.\n\n"
            "SCENE CHAPTERS:\n" + "\n".join(chapters) + "\n\n"
            "MUSIC & VOICE ATTRIBUTION:\n"
            "• Saraswati Veena (Raga Bowli): Veena Artist N Karthik (@guinnesskarthik), licensed under Creative Commons Attribution (CC-BY), softly arranged & mastered for devotional meditation.\n"
            "• Narration & Visual Story: Divya Mangalam (https://divyamangalam.com)\n\n"
            "#Brahmamokkate #Annamayya #Annamacharya #Tirumala #Venkateswara #TeluguDevotional #AIStorytelling #DivyaMangalam"
        ),
        "tags": [
            "Brahmamokkate", "Brahmamokkate Parabrahmamokkate", "Annamayya", "Annamacharya",
            "Telugu Devotional Story", "Lord Venkateswara", "Tirumala", "Sanatana Dharma",
            "Vedic Katha", "Divya Mangalam"
        ],
        "category": "22",
        "privacyStatus": "public",
    }


def main() -> None:
    if not os.path.exists(TIMELINE_JSON) or not os.path.exists(MASTER_AUDIO_WAV):
        raise FileNotFoundError("Timeline JSON or mastered audio WAV not found.")

    timeline = json.load(open(TIMELINE_JSON, encoding="utf-8"))
    tl_scenes = timeline["scenes"]
    total_dur_s = timeline["total_dur_s"]
    scene_frames_list = [int(round(s["scene_dur_s"] * FPS)) for s in tl_scenes]
    total_frames = sum(scene_frames_list)
    trans_frames = int(round(TRANSITION_S * FPS))
    canvas_w = int(round(WIDTH * OVERSAMPLE))
    canvas_h = int(round(HEIGHT * OVERSAMPLE))

    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    encoder_args = detect_best_video_encoder(ffmpeg)
    os.makedirs(os.path.dirname(DIVYA_OUT_MP4), exist_ok=True)
    os.makedirs(os.path.dirname(WORKSPACE_OUT_MP4), exist_ok=True)

    print("=" * 72)
    print("DIVYA MANGALAM - BRAHMAMOKKATE ANNAMAYYA DEVOTIONAL SHORT MOVIE")
    print(f"Specs: {WIDTH}x{HEIGHT} @ {FPS}fps | {total_dur_s:.2f}s ({total_frames} frames) | {len(SCENES)} Scenes")
    print(f"Encoder: {' '.join(encoder_args)}")
    print("=" * 72)

    vignette_u16 = build_vignette_u16(WIDTH, HEIGHT, strength=0.26)
    canvases = []
    for sc in SCENES:
        canvases.append(prepare_oversampled_canvas(sc.image_path, canvas_w, canvas_h, sc.warmth_boost))
        print(f"   Loaded Scene {sc.id:02d}: {os.path.basename(sc.image_path)} ({sc.motion_style})")

    with tempfile.TemporaryDirectory() as tmp_dir:
        print("Rendering minimalist Telugu DirectWrite lower-third overlays...")
        overlays, (wm_bgr, wm_alpha) = render_lower_third_overlays(SCENES, tmp_dir)

        pipe_cmd = [
            ffmpeg, "-y",
            "-f", "rawvideo", "-vcodec", "rawvideo",
            "-s", f"{WIDTH}x{HEIGHT}", "-pix_fmt", "bgr24", "-r", str(FPS),
            "-i", "-", "-i", MASTER_AUDIO_WAV,
            "-map", "0:v", "-map", "1:a",
            *encoder_args,
            "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "320k",
            "-shortest", "-movflags", "+faststart",
            DIVYA_OUT_MP4,
        ]
        proc = subprocess.Popen(pipe_cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        particles = BokehParticleSystem(WIDTH, HEIGHT, count=64, seed=108)
        t0 = time.time()

        def _scene_frame(s_idx: int, tf: int, tlen: int, gf: int) -> np.ndarray:
            sc = SCENES[s_idx]
            sec = gf / float(FPS)
            prog = tf / float(max(1, tlen))
            M = scene_camera_transform(sc.motion_style, prog, sec, canvas_w, canvas_h, WIDTH, HEIGHT)
            frm = cv2.warpAffine(canvases[s_idx], M, (WIDTH, HEIGHT), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
            return CinemaEngine._apply_optical_glow_and_vignette(frm, vignette_u16, sc.bloom_strength, sc.flicker_amp, sec)

        global_f = 0
        n_scenes = len(SCENES)
        for s_idx in range(n_scenes):
            sc = SCENES[s_idx]
            s_frames = scene_frames_list[s_idx]
            preroll = trans_frames if s_idx > 0 else 0
            timeline_len = s_frames + preroll
            ov_bgr, ov_alpha = overlays[s_idx]

            for lf in range(s_frames):
                frame = _scene_frame(s_idx, lf + preroll, timeline_len, global_f)

                if lf >= (s_frames - trans_frames) and s_idx < n_scenes - 1:
                    blend_lf = lf - (s_frames - trans_frames)
                    next_len = scene_frames_list[s_idx + 1] + trans_frames
                    next_frame = _scene_frame(s_idx + 1, blend_lf, next_len, global_f)
                    alpha_mix = ease_in_out_cubic(blend_lf / float(trans_frames))
                    frame = cv2.addWeighted(frame, 1.0 - alpha_mix, next_frame, alpha_mix, 0)

                frame = particles.step_and_draw(frame, sc.particle_theme, global_f)
                blend_bottom_band(frame, ov_bgr, ov_alpha, banner_alpha_for_frame(lf, s_frames), y_start=885)
                blend_bottom_band(frame, wm_bgr, wm_alpha, 1.0, y_start=1030)

                # Fade from warm dark on opening 0.6s and fade cleanly on closing 1.2s
                if global_f < int(0.6 * FPS):
                    f_in = ease_in_out_cubic(global_f / float(int(0.6 * FPS)))
                    frame = (frame.astype(np.float32) * f_in).astype(np.uint8)
                elif global_f > total_frames - int(1.2 * FPS):
                    rem = max(0, total_frames - global_f)
                    f_out = ease_in_out_cubic(rem / float(int(1.2 * FPS)))
                    frame = (frame.astype(np.float32) * f_out).astype(np.uint8)

                proc.stdin.write(frame.tobytes())
                global_f += 1
                if global_f % 150 == 0 or global_f == total_frames:
                    el = max(0.001, time.time() - t0)
                    print(f"   Frame {global_f}/{total_frames} ({100.0 * global_f / total_frames:.1f}%) | {global_f / el:.1f} fps | {el:.1f}s")

        proc.stdin.close()
        _, stderr = proc.communicate()
        if proc.returncode != 0:
            raise RuntimeError(f"FFmpeg encode failed: {stderr.decode('utf-8', errors='ignore')}")

    shutil.copy2(DIVYA_OUT_MP4, WORKSPACE_OUT_MP4)
    meta = build_youtube_metadata(tl_scenes)
    with open(DIVYA_META_JSON, "w", encoding="utf-8") as f:
        json.dump(meta, f, indent=2, ensure_ascii=False)

    print(f"\nCREATED MASTER MP4: {DIVYA_OUT_MP4} ({os.path.getsize(DIVYA_OUT_MP4)/(1024*1024):.2f} MB)")
    print(f"COPIED TO WORKSPACE: {WORKSPACE_OUT_MP4}")
    print(f"METADATA JSON: {DIVYA_META_JSON}")


if __name__ == "__main__":
    main()
