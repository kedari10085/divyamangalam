#!/usr/bin/env python3
"""
Divya Mangalam — Unique Multi-Scene Devotional Cinema & Popular Bhajan Engine
=============================================================================
Produces visually distinct, story-driven multi-act videos (16:9 1080p YouTube Master
+ 9:16 Luxury Cinema Shorts/Reels) paired with iconic, copyright-safe popular devotional
hymns from open public-domain / Creative Commons archives.

Unlike daily single-clip loops, each feature transitions smoothly across 6 unique
custom-painted scenes with cubic Ken Burns motion, Harathi diya glow, floating
bokeh embers/petals, and synchronized OpenType Devanagari/English lyric cards.
"""

from __future__ import annotations

import argparse
import os
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from PIL import Image, ImageDraw, ImageFilter

from cinema_engine import ActSpec, CinemaEngine, CinemaProjectConfig

IMG_DIR = os.path.join(BASE_DIR, "images")
UNIQUE_DIR = os.path.join(IMG_DIR, "unique")
CLIP_DIR = os.path.join(BASE_DIR, "ai_clips")
POPULAR_AUDIO_DIR = os.path.join(BASE_DIR, "audio", "popular")
AUDIO_DIR = os.path.join(BASE_DIR, "audio")


def _first_existing(*candidates: str) -> str:
    for p in candidates:
        if p and os.path.exists(p) and os.path.getsize(p) > 20_000:
            return p
    return candidates[-1]


def _ensure_landscape_framed(src_path: str) -> str:
    """For portrait/square paintings, frame full uncropped deity onto a glowing 1920x1080 temple aura backdrop."""
    if not os.path.exists(src_path):
        return src_path
    with Image.open(src_path) as im:
        w, h = im.size
        if w / float(max(1, h)) >= 1.55:
            return src_path
        os.makedirs(UNIQUE_DIR, exist_ok=True)
        stem = os.path.splitext(os.path.basename(src_path))[0]
        framed_path = os.path.join(UNIQUE_DIR, f"{stem}_framed_16x9.jpg")
        rgb = im.convert("RGB")
        # Soft atmospheric temple glow background filling 1920x1080
        bg_scale = max(1920.0 / w, 1080.0 / h)
        bg = rgb.resize((int(w * bg_scale), int(h * bg_scale)), Image.Resampling.LANCZOS)
        bx0 = (bg.width - 1920) // 2
        by0 = (bg.height - 1080) // 2
        bg = bg.crop((bx0, by0, bx0 + 1920, by0 + 1080)).filter(ImageFilter.GaussianBlur(radius=32))
        bg_arr = Image.blend(bg, Image.new("RGB", (1920, 1080), (14, 10, 22)), 0.42)
        # Centered intact deity with golden sanctuary frame (height=1000 so top crown & lotus both breathe)
        target_h = 980
        fg_w = int(w * (target_h / float(h)))
        fg = rgb.resize((fg_w, target_h), Image.Resampling.LANCZOS)
        fx0 = (1920 - fg_w) // 2
        fy0 = 42
        draw = ImageDraw.Draw(bg_arr)
        draw.rectangle([fx0 - 4, fy0 - 4, fx0 + fg_w + 4, fy0 + target_h + 4], outline=(245, 195, 65), width=4)
        bg_arr.paste(fg, (fx0, fy0))
        bg_arr.save(framed_path, quality=94)
        return framed_path


def build_feature_config(feature_key: str, duration_s: float = 84.0) -> CinemaProjectConfig:
    key = feature_key.lower().strip()

    if key == "achyutam_keshavam":
        audio_path = _first_existing(
            os.path.join(POPULAR_AUDIO_DIR, "achyutam_keshavam_popular.mp3"),
            os.path.join(AUDIO_DIR, "krishna_divine_flute.mp3"),
        )
        acts = [
            ActSpec(
                id=1,
                image_path=_first_existing(os.path.join(UNIQUE_DIR, "krishna_1_cradle.jpg"), os.path.join(IMG_DIR, "krishna_ji.jpg")),
                sanskrit_title="अच्युतं केशवं कृष्ण दामोदरम्",
                english_subtitle="Gokula Midnight — The Supreme Infinite rests peacefully in Yashoda's cradle",
                motion_style="zoom_in",
                particle_theme="embers",
                bloom_strength=0.22,
                flicker_amp=0.06,
            ),
            ActSpec(
                id=2,
                image_path=_first_existing(os.path.join(UNIQUE_DIR, "krishna_2_makkhan.jpg"), os.path.join(IMG_DIR, "krishna_ji.jpg")),
                sanskrit_title="राम नारायणं जानकी वल्लभम्",
                english_subtitle="Brindavan Dawn — Pure joy and innocent love disarming every seeker's heart",
                motion_style="pan_right",
                particle_theme="gold_motes",
                bloom_strength=0.20,
                flicker_amp=0.04,
            ),
            ActSpec(
                id=3,
                image_path=_first_existing(os.path.join(UNIQUE_DIR, "krishna_3_kaliya.jpg"), os.path.join(IMG_DIR, "krishna_ji.jpg")),
                sanskrit_title="कौन कहता है भगवान आते नहीं",
                english_subtitle="Kaliya Mardan — Dancing fearless upon dark waters to dissolve fear & ego",
                motion_style="tilt_up",
                particle_theme="harathi_sparks",
                bloom_strength=0.25,
                flicker_amp=0.07,
            ),
            ActSpec(
                id=4,
                image_path=_first_existing(os.path.join(UNIQUE_DIR, "krishna_4_govardhan.jpg"), os.path.join(IMG_DIR, "krishna_ji.jpg")),
                sanskrit_title="तुम मीरा के जैसे बुलाते नहीं",
                english_subtitle="Govardhan Grace — Sheltering devotees effortlessly through life's fiercest storms",
                motion_style="zoom_out",
                particle_theme="embers",
                bloom_strength=0.22,
                flicker_amp=0.06,
            ),
            ActSpec(
                id=5,
                image_path=_first_existing(os.path.join(UNIQUE_DIR, "krishna_5_flute.jpg"), os.path.join(IMG_DIR, "krishna_ji.jpg")),
                sanskrit_title="अच्युतं केशवं सत्यभामाधवम्",
                english_subtitle="Maha Raas Flute — Under the full autumn moon, every note awakens cosmic peace",
                motion_style="harathi_sway",
                particle_theme="petals",
                bloom_strength=0.26,
                flicker_amp=0.05,
            ),
            ActSpec(
                id=6,
                image_path=_first_existing(os.path.join(UNIQUE_DIR, "krishna_6_gita.jpg"), os.path.join(IMG_DIR, "krishna_ji.jpg")),
                sanskrit_title="माधवं श्रीधरं राधिकाराधितम्",
                english_subtitle="Kurukshetra Vishwaroopa — Walk fearlessly in Dharma; surrender the fruits to Sri Hari",
                motion_style="breathe",
                particle_theme="gold_motes",
                bloom_strength=0.28,
                flicker_amp=0.06,
            ),
        ]
        return CinemaProjectConfig(
            project_name="Achyutam Keshavam — Six Sacred Leelas of Sri Krishna (6-Act Cinema)",
            top_left_badge="SRI KRISHNA LEELA SERIES",
            top_right_badge="ACHYUTAM KESHAVAM",
            audio_path=audio_path,
            output_landscape_mp4=os.path.join(IMG_DIR, "achyutam_keshavam_leela_youtube.mp4"),
            output_instagram_mp4=os.path.join(IMG_DIR, "achyutam_keshavam_leela_reel.mp4"),
            metadata_json_path=os.path.join(IMG_DIR, "achyutam_keshavam_leela_youtube_metadata.json"),
            youtube_title="🦚 Achyutam Keshavam Krishna Damodaram — 6 Sacred Leelas Visual Cinema | Divya Mangalam #Shorts",
            youtube_description=(
                "🦚 Experience the iconic Achyutam Keshavam bhajan brought to life across 6 unique devotional paintings:\n"
                "1. Gokul Midnight Cradle\n"
                "2. Brindavan Makhan Leela\n"
                "3. Kaliya Mardan Over Yamuna\n"
                "4. Lifting Mount Govardhan\n"
                "5. Full-Moon Yamuna Flute\n"
                "6. Kurukshetra Gita Vishwaroopa\n\n"
                "🌐 Live 10-Year Vedic Clock, Daily Panchang & Scriptures: https://divyamangalam.com\n"
                "📲 Instagram: @divyamangalam.info • YouTube: @DivyamangalamInfo\n\n"
                "#AchyutamKeshavam #KrishnaBhajan #SriKrishna #KrishnaLeela #DevotionalCinema #DivyaMangalam #Shorts"
            ),
            youtube_tags=["Achyutam Keshavam", "Krishna Bhajan", "Sri Krishna Leela", "Devotional Song", "Divya Mangalam", "Shorts", "Janmashtami"],
            instagram_header_text="॥ अच्युतं केशवं कृष्ण दामोदरम् ॥",
            instagram_header_subtitle="6 SACRED LEELAS OF SRI KRISHNA  •  POPULAR BHAJAN CINEMA",
            instagram_footer_title="॥ हरे कृष्ण हरे कृष्ण • श्री कृष्णाय नमः ॥",
            instagram_footer_text="DIVYAMANGALAM.COM  •  SACRED STORY SERIES",
            acts=acts,
            width=1920,
            height=1080,
            fps=24,
            total_duration_s=duration_s,
            transition_s=1.1,
            audio_start_s=2.0,
        )

    if key == "kalabhairava_ashtakam":
        audio_path = _first_existing(
            os.path.join(POPULAR_AUDIO_DIR, "kalabhairava_ashtakam_pd.mp3"),
            os.path.join(AUDIO_DIR, "shiva_tandava.mp3"),
        )
        acts = [
            ActSpec(
                id=1,
                image_path=_first_existing(os.path.join(UNIQUE_DIR, "kashi_1_ghat_aarti.jpg"), os.path.join(IMG_DIR, "shiva_kailash.jpg")),
                sanskrit_title="देवराजसेव्यमानपावनाङ्घ्रिपङ्कजम्",
                english_subtitle="Dashashwamedh Twilight — Sacred camphor flames illuminate eternal Kashi on the Ganges",
                motion_style="zoom_in",
                particle_theme="harathi_sparks",
                bloom_strength=0.25,
                flicker_amp=0.07,
            ),
            ActSpec(
                id=2,
                image_path=_first_existing(os.path.join(UNIQUE_DIR, "kashi_2_kalabhairava.jpg"), os.path.join(IMG_DIR, "shiva_kailash.jpg")),
                sanskrit_title="भानुकोटिभास्वरं भवाब्धितारकं परम्",
                english_subtitle="Lord Kalabhairava — Radiant as crore suns, fearless Guardian who ferries souls beyond fear",
                motion_style="breathe",
                particle_theme="embers",
                bloom_strength=0.26,
                flicker_amp=0.08,
            ),
            ActSpec(
                id=3,
                image_path=_first_existing(os.path.join(UNIQUE_DIR, "kashi_3_kalachakra.jpg"), os.path.join(IMG_DIR, "shiva_kailash.jpg")),
                sanskrit_title="धर्मसेतुपालकं त्वधर्ममार्गनाशकम्",
                english_subtitle="Sovereign of Cosmic Time — Turning the golden Kala Chakra of Dharma and destiny",
                motion_style="pan_left",
                particle_theme="gold_motes",
                bloom_strength=0.24,
                flicker_amp=0.06,
            ),
            ActSpec(
                id=4,
                image_path=_first_existing(os.path.join(UNIQUE_DIR, "kashi_4_lingam_abhishekam.jpg"), os.path.join(IMG_DIR, "shiva_kailash.jpg")),
                sanskrit_title="रत्नपादुकाप्रभाभिरामपादयुग्मकम्",
                english_subtitle="Sanctum Rudrabhishekam — Flowing milk and sacred Bilva cleanse restlessness and karma",
                motion_style="tilt_up",
                particle_theme="harathi_sparks",
                bloom_strength=0.22,
                flicker_amp=0.07,
            ),
            ActSpec(
                id=5,
                image_path=_ensure_landscape_framed(os.path.join(IMG_DIR, "shiva_kailash.jpg")),
                sanskrit_title="अष्टसिद्धिदायकं कपालमालिकाधरम्",
                english_subtitle="Mount Kailash Cosmic Shakti — All Eight Siddhis bow before timeless stillness & inner power",
                motion_style="harathi_sway",
                particle_theme="embers",
                bloom_strength=0.26,
                flicker_amp=0.06,
            ),
            ActSpec(
                id=6,
                image_path=_first_existing(os.path.join(UNIQUE_DIR, "kashi_5_dawn_ghat.jpg"), os.path.join(IMG_DIR, "shiva_kailash.jpg")),
                sanskrit_title="काशीपुराधिनाथ कालभैरवं भजे",
                english_subtitle="Varanasi Sunrise — Take refuge in the Lord of Kashi for unshakeable courage and peace",
                motion_style="zoom_out",
                particle_theme="gold_motes",
                bloom_strength=0.23,
                flicker_amp=0.05,
            ),
        ]
        return CinemaProjectConfig(
            project_name="Kalabhairava Ashtakam — Kashi Sanctuary & Guardian of Time (6-Act Cinema)",
            top_left_badge="KASHI GUARDIAN SERIES",
            top_right_badge="KALABHAIRAVA ASHTAKAM",
            audio_path=audio_path,
            output_landscape_mp4=os.path.join(IMG_DIR, "kalabhairava_kashi_youtube.mp4"),
            output_instagram_mp4=os.path.join(IMG_DIR, "kalabhairava_kashi_reel.mp4"),
            metadata_json_path=os.path.join(IMG_DIR, "kalabhairava_kashi_youtube_metadata.json"),
            youtube_title="🔱 Kalabhairava Ashtakam — Kashi Guardian of Time (Full Multi-Scene Cinema) | Divya Mangalam",
            youtube_description=(
                "🔱 Adi Shankaracharya's sacred Kalabhairava Ashtakam visualized across 6 unique Varanasi sanctuary scenes:\n"
                "1. Dashashwamedh Ganga Aarti\n"
                "2. Fearless Midnight Kalabhairava Darshan\n"
                "3. Cosmic Kala Chakra Wheel of Time\n"
                "4. Ancient Kashi Lingam Rudrabhishekam\n"
                "5. Living Mahadev Ananda Tandava\n"
                "6. Peaceful Dawn over Varanasi Ghats\n\n"
                "🌐 Live 10-Year Vedic Clock & Daily Panchang: https://divyamangalam.com\n"
                "📲 Instagram: @divyamangalam.info • YouTube: @DivyamangalamInfo\n\n"
                "#KalabhairavaAshtakam #Kashi #LordShiva #Mahadev #Bhairav #VedicChanting #DivyaMangalam"
            ),
            youtube_tags=["Kalabhairava Ashtakam", "Kashi", "Lord Shiva", "Adi Shankaracharya", "Mahadev", "Divya Mangalam"],
            instagram_header_text="॥ श्री कालभैरव अष्टकम् • काशी दर्शन ॥",
            instagram_header_subtitle="GUARDIAN OF KASHI & TIME  •  ADI SHANKARA STOTRAM",
            instagram_footer_title="॥ काशीपुराधिनाथ कालभैरवं भजे ॥",
            instagram_footer_text="DIVYAMANGALAM.COM  •  KASHI CINEMA",
            acts=acts,
            width=1920,
            height=1080,
            fps=24,
            total_duration_s=duration_s,
            transition_s=1.0,
            audio_start_s=16.0,
        )

    if key == "ashtalakshmi_vaibhavam":
        audio_path = _first_existing(
            os.path.join(POPULAR_AUDIO_DIR, "ashtalakshmi_stotram_popular.mp3"),
            os.path.join(AUDIO_DIR, "durga_mahalakshmi_ashtakam.mp3"),
        )
        acts = [
            ActSpec(
                id=1,
                image_path=_ensure_landscape_framed(_first_existing(os.path.join(IMG_DIR, "deepavali_maha_lakshmi.jpg"), os.path.join(IMG_DIR, "durga_mata.jpg"))),
                sanskrit_title="सुमनस वन्दित सुन्दरि माधवि",
                english_subtitle="Adi Lakshmi — The Primeval Mother radiant upon cosmic pink lotus waters",
                motion_style="zoom_in",
                particle_theme="petals",
                bloom_strength=0.25,
                flicker_amp=0.05,
            ),
            ActSpec(
                id=2,
                image_path=_first_existing(os.path.join(IMG_DIR, "deepavali_deepotsav_diyas.jpg"), os.path.join(IMG_DIR, "durga_mata.jpg")),
                sanskrit_title="अयि खगवाहिनि मोहिनि चक्रिणि",
                english_subtitle="Dhanya & Deepa Lakshmi — Golden harvest flames warming serene, grateful households",
                motion_style="harathi_sway",
                particle_theme="harathi_sparks",
                bloom_strength=0.24,
                flicker_amp=0.07,
            ),
            ActSpec(
                id=3,
                image_path=_first_existing(os.path.join(IMG_DIR, "deepavali_lakshmi_ganesha.jpg"), os.path.join(IMG_DIR, "durga_mata.jpg")),
                sanskrit_title="जय वरवर्णिनी वैष्णवि भार्गवि",
                english_subtitle="Vidya & Dhana Lakshmi — Divine Wisdom and Dharmic prosperity flourishing together",
                motion_style="pan_right",
                particle_theme="gold_motes",
                bloom_strength=0.22,
                flicker_amp=0.05,
            ),
            ActSpec(
                id=4,
                image_path=_first_existing(os.path.join(IMG_DIR, "deepavali_ayodhya_rama_sita.jpg"), os.path.join(IMG_DIR, "durga_mata.jpg")),
                sanskrit_title="जय मधुसूदन कामिनि दायिनि",
                english_subtitle="Santana & Griha Lakshmi — Devotion, harmony, and peace blessing every family home",
                motion_style="zoom_out",
                particle_theme="petals",
                bloom_strength=0.22,
                flicker_amp=0.05,
            ),
            ActSpec(
                id=5,
                image_path=_ensure_landscape_framed(os.path.join(IMG_DIR, "durga_mata.jpg")),
                sanskrit_title="जय कमलासन सद्गति दायिनि",
                english_subtitle="Dhairya & Vijaya Lakshmi — Fearless inner strength conquering all adversity",
                motion_style="tilt_up",
                particle_theme="embers",
                bloom_strength=0.25,
                flicker_amp=0.06,
            ),
            ActSpec(
                id=6,
                image_path=_ensure_landscape_framed(_first_existing(os.path.join(IMG_DIR, "deepavali_maha_lakshmi.jpg"), os.path.join(IMG_DIR, "durga_mata.jpg"))),
                sanskrit_title="जय जय हे मधुसूदन कामिनि",
                english_subtitle="Gaja Lakshmi Grace — Endless auspiciousness, clarity & abundance upon your path",
                motion_style="breathe",
                particle_theme="gold_motes",
                bloom_strength=0.27,
                flicker_amp=0.06,
            ),
        ]
        return CinemaProjectConfig(
            project_name="Ashtalakshmi Stotram — Eight Sacred Blessings of Mahalakshmi",
            top_left_badge="ASHTALAKSHMI SERIES",
            top_right_badge="ASHTALAKSHMI STOTRAM",
            audio_path=audio_path,
            output_landscape_mp4=os.path.join(IMG_DIR, "ashtalakshmi_vaibhavam_youtube.mp4"),
            output_instagram_mp4=os.path.join(IMG_DIR, "ashtalakshmi_vaibhavam_reel.mp4"),
            metadata_json_path=os.path.join(IMG_DIR, "ashtalakshmi_vaibhavam_youtube_metadata.json"),
            youtube_title="🪷 Ashtalakshmi Stotram — Eight Sacred Blessings of Maa Mahalakshmi Cinema | Divya Mangalam",
            youtube_description=(
                "🪷 Celebrate the eight sacred manifestations of Goddess Mahalakshmi with the beloved Ashtalakshmi Stotram:\n"
                "Adi, Dhanya, Dhairya, Gaja, Santana, Vijaya, Vidya, and Dhana Lakshmi.\n\n"
                "🌐 Live 10-Year Vedic Clock & Daily Shubh Muhurat: https://divyamangalam.com\n"
                "📲 Instagram: @divyamangalam.info • YouTube: @DivyamangalamInfo\n\n"
                "#AshtalakshmiStotram #Mahalakshmi #Shukravara #MaaDurga #ProsperityMantra #DivyaMangalam"
            ),
            youtube_tags=["Ashtalakshmi Stotram", "Mahalakshmi", "Lakshmi Stotram", "Maa Durga", "Shukravara", "Divya Mangalam"],
            instagram_header_text="॥ श्री अष्टलक्ष्मी स्तोत्रम् ॥",
            instagram_header_subtitle="EIGHT SACRED FORMS OF MAA MAHALAKSHMI",
            instagram_footer_title="॥ ॐ श्रीं महालक्ष्म्यै नमः ॥",
            instagram_footer_text="DIVYAMANGALAM.COM  •  SHUKRAVARA SPECIAL",
            acts=acts,
            width=1920,
            height=1080,
            fps=24,
            total_duration_s=duration_s,
            transition_s=1.0,
            audio_start_s=8.0,
        )

    raise ValueError(f"Unknown unique cinema feature: {feature_key}")


def main():
    parser = argparse.ArgumentParser(description="Divya Mangalam Unique Multi-Scene Devotional Cinema Renderer")
    parser.add_argument(
        "--feature",
        default="all",
        choices=["all", "achyutam_keshavam", "kalabhairava_ashtakam", "ashtalakshmi_vaibhavam"],
    )
    parser.add_argument("--duration", type=float, default=84.0)
    args = parser.parse_args()

    keys = (
        ["achyutam_keshavam", "kalabhairava_ashtakam", "ashtalakshmi_vaibhavam"]
        if args.feature == "all"
        else [args.feature]
    )

    for fk in keys:
        cfg = build_feature_config(fk, duration_s=args.duration)
        engine = CinemaEngine(cfg)
        master_mp4, reel_mp4 = engine.render(render_instagram=True)
        print(f"🎉 Feature '{fk}' ready:\n   16:9 YouTube Master -> {master_mp4}\n   9:16 IG/Shorts Reel -> {reel_mp4}")


if __name__ == "__main__":
    main()
