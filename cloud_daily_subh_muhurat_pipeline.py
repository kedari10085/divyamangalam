#!/usr/bin/env python3
"""
Divya Mangalam — Fully Autonomous Cloud Daily Multi-Deity Subh Muhurat Video Engine & Publisher
Zero Local PC Resource Consumption: Runs seamlessly in GitHub Actions & Google Colab.

Features:
1. Dynamic Vedic Panchang & Subh Muhurat calculation for any day.
2. 7-Day Rotating Deity Cadence:
   - Sunday    -> Bhagavan Surya Narayana (Aditya Hridaya Stotram)
   - Monday    -> Lord Shiva Someshwara (Shiva Tandava Stotram)
   - Tuesday   -> Lord Hanuman & Murugan (Hanuman Chalisa)
   - Wednesday -> Lord Ganesha Vighnaharta (Ganapati Atharvashirsha)
   - Thursday  -> Lord Venkateswara & Vishnu (Venkateswara Suprabhatam)
   - Friday    -> Maa Durga & Mahalakshmi (Aigiri Nandini & Mahalakshmi Ashtakam)
   - Saturday  -> Lord Ayyappa & Shani Dev (Harivarasanam & Swamiye Saranam)
3. Multiple High-Definition Videos Generated at Subh Muhurat:
   - Video 1: Daily Vedic Panchang & Muhurat Reel (9:16 Vertical)
   - Video 2: Deity Sacred Cosmic Motion Video (9:16 Vertical, Pure Sacred Music)
   - Video 3: Morning Subh Muhurat Darshan & Temple Chanting Reel (9:16 Vertical)
4. Anti-Theft Watermark "DIVYAMANGALAM.COM" embedded in every frame.
5. Multi-Platform Auto-Publisher:
   - Instagram Reels (@divyamangalam.info) via Meta Graph API v20.0
   - YouTube Shorts (@DivyaMangalam) via YouTube Data API v3
"""

import os
import sys
import json
import base64
import argparse
import datetime
import subprocess

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# Ensure essential runtime packages are present
for _pkg, _name in [("edge_tts", "edge-tts"), ("imageio_ffmpeg", "imageio-ffmpeg"), ("PIL", "Pillow")]:
    try:
        __import__(_pkg)
    except ImportError:
        subprocess.run([sys.executable, "-m", "pip", "install", "-q", _name], check=False)

WEEKDAY_DEITY_MAP = {
    0: ("shiva", "Lord Shiva", "Somavara", "॥ श्री शिव ताण्डव स्तोत्रम् ॥", "Lord Shiva Someshwara Ananda Tandava"),
    1: ("hanuman", "Lord Hanuman", "Mangalavara", "॥ श्री हनुमान चालीसा ॥", "Lord Hanuman Veer Cosmic Tandava"),
    2: ("ganesha", "Lord Ganesha", "Budhavara", "॥ श्री गणपति अथर्वशीर्षम् ॥", "Lord Ganesha Vighnaharta Divine Motion"),
    3: ("venkateswara", "Lord Venkateswara", "Guruvara", "॥ श्री वेङ्कटेश्वर सुप्रभातम ॥", "Lord Venkateswara Tirumala Suprabhata Darshan"),
    4: ("durga", "Maa Durga & Mahalakshmi", "Shukravara", "॥ श्री महिषासुरमर्दिनी स्तोत्रम् ॥", "Maa Durga & Mahalakshmi Classical Motion"),
    5: ("ayyappa", "Lord Ayyappa", "Shanivara", "॥ श्री हरिवरासनम् ॥", "Lord Ayyappa Swamiye Saranam Sabarimala Motion"),
    6: ("surya", "Bhagavan Surya", "Ravivara", "॥ श्री आदित्य हृदय स्तोत्रम् ॥", "Bhagavan Surya Narayana Celestial Chariot Motion")
}

def get_ist_now():
    utc = datetime.datetime.now(datetime.timezone.utc)
    ist = utc + datetime.timedelta(hours=5, minutes=30)
    return ist

def setup_cloud_credentials():
    """Restores YouTube token from GitHub secret if needed."""
    token_pickle = os.path.join(BASE_DIR, "yt_token.pickle")
    b64_secret = os.getenv("YOUTUBE_TOKEN_BASE64")
    if b64_secret and not os.path.exists(token_pickle):
        try:
            with open(token_pickle, "wb") as f:
                f.write(base64.b64decode(b64_secret))
            print("🔑 Successfully restored YouTube OAuth credentials from YOUTUBE_TOKEN_BASE64!")
        except Exception as e:
            print(f"⚠️ Warning restoring YouTube secret: {e}")

def git_push_assets(files, commit_msg):
    """Pushes generated videos/metadata to GitHub so public raw URLs are live."""
    try:
        subprocess.run(["git", "config", "--local", "user.email", "bot@divyamangalam.com"], cwd=BASE_DIR, check=False)
        subprocess.run(["git", "config", "--local", "user.name", "DivyaMangalam Cloud Bot"], cwd=BASE_DIR, check=False)
        for f in files:
            subprocess.run(["git", "add", f], cwd=BASE_DIR, check=False)
        subprocess.run(["git", "commit", "-m", commit_msg], cwd=BASE_DIR, check=False)
        subprocess.run(["git", "pull", "--rebase", "--autostash", "origin", "main"], cwd=BASE_DIR, check=False)
        subprocess.run(["git", "push", "origin", "main"], cwd=BASE_DIR, check=True)
        print("✅ Pushed video assets to GitHub main branch!")
        return True
    except Exception as e:
        print(f"⚠️ Git push notice (may already be clean or no remote auth): {e}")
        return False

def publish_instagram_reel(video_raw_url, caption):
    """Publishes a video to Instagram Reels via node publish_universal_reel.js."""
    script = os.path.join(BASE_DIR, "instagram-agent", "publish_universal_reel.js")
    if not os.path.exists(script):
        print(f"⚠️ Instagram script not found: {script}")
        return False

    cmd = [
        "node", script,
        f"--video_url={video_raw_url}",
        f"--caption={caption}"
    ]
    try:
        print(f"▶️ Publishing to Instagram Reels: {video_raw_url}")
        subprocess.run(cmd, cwd=BASE_DIR, check=True)
        print("✅ Successfully published to Instagram Reels!")
        return True
    except Exception as e:
        print(f"⚠️ Instagram publication error: {e}")
        return False

def upload_youtube_short(video_path, title, description, tags):
    """Uploads a video to YouTube Shorts via upload_to_youtube.py."""
    setup_cloud_credentials()
    meta_path = video_path.replace(".mp4", "_youtube_metadata.json")
    meta = {
        "title": title,
        "description": description,
        "tags": tags,
        "category": "22",
        "privacyStatus": "public"
    }
    with open(meta_path, "w", encoding="utf-8") as f:
        json.dump(meta, f, indent=2, ensure_ascii=False)

    yt_script = os.path.join(BASE_DIR, "upload_to_youtube.py")
    if not os.path.exists(yt_script):
        return False

    try:
        print(f"▶️ Uploading to YouTube Shorts: {video_path}")
        res = subprocess.run([sys.executable, yt_script, "--video", video_path, "--meta", meta_path], capture_output=True, text=True, check=False)
        if res.stdout:
            print(res.stdout)
        if res.stderr:
            print(res.stderr)
        if res.returncode == 0 and ("SUCCESS! Uploaded to YouTube:" in (res.stdout or "")):
            print("✅ Successfully uploaded to YouTube!")
            return True
        print("⚠️ WARNING: YouTube upload did NOT complete! Check OAuth token (YOUTUBE_TOKEN_BASE64) / run connect_and_publish_youtube_queue.py.")
        return False
    except Exception as e:
        print(f"⚠️ YouTube upload error: {e}")
        return False

def _load_daily_panchang_json(target_date_str):
    for cand in [os.path.join(BASE_DIR, "images", f"panchang_{target_date_str}.json"), os.path.join(BASE_DIR, "images", "panchang_today.json")]:
        if os.path.exists(cand):
            try:
                with open(cand, "r", encoding="utf-8") as pf:
                    loaded = json.load(pf)
                if loaded.get("date_str") == target_date_str:
                    return loaded
            except Exception:
                pass
    try:
        if BASE_DIR not in sys.path:
            sys.path.insert(0, BASE_DIR)
        import fetch_live_panchang
        return fetch_live_panchang.get_live_muhurat_data(datetime.date.fromisoformat(target_date_str)) or {}
    except Exception:
        return {}


def _format_full_panchang_block(p):
    chog = p.get("choghadiya_good") or []
    chog_str = ", ".join(f"{c.get('label')} ({c.get('range')})" for c in chog if isinstance(c, dict)) or "See divyamangalam.com"
    acts = p.get("actions") or []
    acts_lines = []
    for a in acts:
        if isinstance(a, dict):
            st = "Auspicious" if a.get("status") == "shubh" else "Caution"
            extra = f" — {a.get('note')}" if a.get("id") == "travel" and a.get("note") else ""
            acts_lines.append(f"• {a.get('name', '')} [{st}]: {a.get('bestTime', '')}{extra}")
    acts_block = ("\n🎯 ACTION SUITABILITY:\n" + "\n".join(acts_lines)) if acts_lines else ""
    inv = p.get("investment") or {}
    return (
        f"📅 LIVE PANCHANG TIMINGS (divyamangalam.com):\n"
        f"• Sunrise: {p.get('sunrise', 'See site')} | Sunset: {p.get('sunset', 'See site')}\n"
        f"• Tithi: {p.get('tithi_live') or p.get('tithi', 'Today')}\n"
        f"• Nakshatra: {p.get('nakshatra_live') or p.get('nakshatra', 'Today')}\n"
        f"• Yoga: {p.get('yoga_live') or p.get('yoga', 'Auspicious')} | Karana: {p.get('karana', 'Shubha')}\n"
        f"• Moon Rashi: {p.get('moon_rashi', 'Check site')} | Day Score: {p.get('overall_score', 'See site')}/100\n"
        f"• Brahma Muhurta: {p.get('brahma_muhurta', 'Early Morning')}\n"
        f"• Abhijit Muhurta: {p.get('abhijit', 'Noon')}\n"
        f"• Vijaya Muhurta: {p.get('vijaya_muhurta', 'Afternoon')} | Godhuli: {p.get('godhuli_muhurta', 'Sunset')}\n"
        f"• Good Choghadiya: {chog_str}\n"
        f"• Rahu Kaal (Avoid): {p.get('rahu_kaal', 'See site')}\n"
        f"• Yamagandam (Avoid): {p.get('yamagandam', 'See site')}\n"
        f"• Gulika Kalam: {p.get('gulika', 'See site')}\n"
        f"💰 Investment: {inv.get('best_window') or p.get('abhijit', 'See site')} ({inv.get('verdict', 'Check Choghadiya')})"
        f"{acts_block}"
    )


def run_panchang_reel_step(target_date_str, do_publish=True, publish_target="all"):
    """Generates and publishes today's Vedic Panchang Reel."""
    print("\n" + "="*60)
    print("🌅 [STAGE 1] GENERATING DAILY VEDIC PANCHANG REEL")
    print("="*60)
    
    script = os.path.join(BASE_DIR, "generate_dynamic_daily_calendar_reel.py")
    cmd = [sys.executable, script, "--date", target_date_str]
    subprocess.run(cmd, check=True)

    video_path = os.path.join(BASE_DIR, "images", "daily_calendar_reel_today.mp4")
    if not os.path.exists(video_path):
        print("❌ Error: Panchang reel not found at expected path")
        return False

    git_push_assets(
        ["images/daily_calendar_reel_today.mp4", f"images/panchang_reel_{target_date_str}.mp4", f"images/panchang_{target_date_str}.json", "images/panchang_today.json"],
        f"feat(reel): auto-generate full panchang reel for {target_date_str} [skip ci]"
    )

    if do_publish:
        if publish_target in ("all", "instagram"):
            insta_script = os.path.join(BASE_DIR, "instagram-agent", "publish_dynamic_calendar_reel.js")
            if os.path.exists(insta_script):
                try:
                    subprocess.run(["node", insta_script, target_date_str], check=True)
                except Exception as e:
                    print(f"⚠️ Instagram Panchang publish error: {e}")

        p = _load_daily_panchang_json(target_date_str)
        day_vedic = p.get("day_vedic") or p.get("vara") or "Daily"
        day_en = p.get("day_en") or p.get("day_name") or ""
        deity_name = (p.get("deity") or {}).get("deity_name") or (p.get("deity") or {}).get("name") or p.get("deity_name") or "Sacred Deity"
        speciality = (p.get("speciality") or {}).get("title") or "Daily Vedic Auspicious Observance"

        if publish_target in ("all", "youtube"):
            upload_youtube_short(
                video_path,
                title=f"🕉️ {day_vedic} Vedic Calendar ({target_date_str}) • Full Muhurat & Actions | Divya Mangalam #Shorts"[:100],
                description=(
                    f"🕉️ Today's Live Vedic Calendar & Full Action Matrix — {target_date_str} ({day_vedic} / {day_en})\n"
                    f"✨ Day Speciality: {speciality}\n"
                    f"🙏 Presiding Deity: {deity_name}\n\n"
                    f"{_format_full_panchang_block(p)}\n\n"
                    f"🌐 Live Clock, Full Panchang & Free Kundli: https://divyamangalam.com\n"
                    f"📲 Instagram: @divyamangalam.info • YouTube: @divyamangalaminfo\n\n"
                    f"#Shorts #DailyPanchang #VedicCalendar #ShubhMuhurat #BestTimeToInvest #RahuKaal #SanatanaDharma #DivyaMangalam"
                ),
                tags=["Daily Panchang", "Vedic Calendar", "Shubh Muhurat", "Best Time To Invest", "Rahu Kaal", "Sanatana Dharma", "Divya Mangalam", "Shorts"]
            )
    return True

def run_deity_dance_step(deity_key, target_date_str, do_publish=True, publish_target="all", slot="morning"):
    """Generates and publishes today's Presiding Deity Sacred Cosmic Motion Video (slot-distinct song version)."""
    print("\n" + "="*60)
    print(f"🕉️ [STAGE 2] GENERATING {deity_key.upper()} SACRED MOTION VIDEO ({slot.upper()} VERSION)")
    print("="*60)

    slot_video_rel = f"images/daily_{deity_key}_{slot}_shorts.mp4"
    slot_video = os.path.join(BASE_DIR, slot_video_rel)
    latest_video_rel = f"images/daily_{deity_key}_motion_shorts.mp4"
    latest_video = os.path.join(BASE_DIR, latest_video_rel)
    render_script = os.path.join(BASE_DIR, "generate_pure_music_dance_video.py")

    cmd = [
        sys.executable, render_script,
        "--deity", deity_key,
        "--mode", "shorts",
        "--duration", "60.0",
        "--date", target_date_str,
        "--slot", slot,
        "--out", slot_video
    ]
    subprocess.run(cmd, check=True)

    import shutil
    shutil.copyfile(slot_video, latest_video)
    slot_meta_path = os.path.splitext(slot_video)[0] + ".json"
    latest_meta_path = os.path.splitext(latest_video)[0] + ".json"
    song_meta = {}
    if os.path.exists(slot_meta_path):
        shutil.copyfile(slot_meta_path, latest_meta_path)
        try:
            with open(slot_meta_path, encoding="utf-8") as mf:
                song_meta = json.load(mf)
        except Exception:
            pass

    song_title = song_meta.get("song_title") or f"{deity_key.capitalize()} Sacred Stotram"
    stotram_native = song_meta.get("stotram_native") or ""
    deity_display = song_meta.get("deity_name") or deity_key.capitalize()
    slot_label = "Morning Darshan" if slot == "morning" else "Sandhya Evening Darshan"
    raw_url = f"https://raw.githubusercontent.com/kedari10085/divyamangalam/main/{slot_video_rel}"

    git_push_assets(
        [slot_video_rel, latest_video_rel, f"images/daily_{deity_key}_{slot}_shorts.json", f"images/daily_{deity_key}_motion_shorts.json"],
        f"feat(deity): auto-generate {deity_key} {slot} ({song_title}) motion reel for {target_date_str} [skip ci]"
    )

    if do_publish:
        p = _load_daily_panchang_json(target_date_str)
        caption = (
            f"🕉️ Divya Mangalam — {slot_label} & Sacred Devotion\n"
            f"📅 {target_date_str}\n"
            f"🙏 Presiding Deity: {deity_display}\n"
            f"🎶 Stotram Version: {song_title} {stotram_native}\n"
            f"✦ ──────────────────────── ✦\n"
            f"{_format_full_panchang_block(p)}\n\n"
            f"🌐 Explore Live Vedic Clock, Daily Panchang & Tools: https://divyamangalam.com\n"
            f"🔔 Follow @divyamangalam.info • YouTube: @divyamangalaminfo\n\n"
            f"#Shorts #{deity_key.capitalize()} #SanatanaDharma #VedicChanting #SpiritualReels #DivyaMangalam #Bhakti"
        )

        if publish_target in ("all", "instagram"):
            publish_instagram_reel(raw_url, caption)

        if publish_target in ("all", "youtube"):
            upload_youtube_short(
                slot_video,
                title=f"🕉️ {song_title} ({slot_label}) — {deity_display} ({target_date_str}) #Shorts"[:100],
                description=caption,
                tags=[deity_key.capitalize(), song_title, slot_label, "Divya Mangalam", "Shorts", "Vedic Chanting", "Sanatana Dharma", "Daily Darshan", "Bhakti"]
            )
    return True

def run_darshan_reel_step(deity_key, target_date_str, do_publish=True, publish_target="all"):
    """Generates and publishes early morning Subh Muhurat Darshan Reel."""
    print("\n" + "="*60)
    print(f"🌅 [STAGE 3] GENERATING {deity_key.upper()} SUBH MUHURAT DARSHAN REEL")
    print("="*60)

    output_video = os.path.join(BASE_DIR, "images", f"subh_muhurat_{deity_key}_{target_date_str}.mp4")
    render_script = os.path.join(BASE_DIR, "generate_subh_muhurat_darshan_reel.py")

    cmd = [
        sys.executable, render_script,
        "--deity", deity_key,
        "--duration", "30.0",
        "--out", output_video,
        "--date", target_date_str
    ]
    subprocess.run(cmd, check=True)

    raw_url = f"https://raw.githubusercontent.com/kedari10085/divyamangalam/main/images/subh_muhurat_{deity_key}_{target_date_str}.mp4"
    git_push_assets([f"images/subh_muhurat_{deity_key}_{target_date_str}.mp4"], f"feat(darshan): auto-generate {deity_key} subh muhurat reel for {target_date_str} [skip ci]")

    if do_publish:
        live_data = _load_daily_panchang_json(target_date_str)
        caption = (
            f"🌅 Subh Muhurat Morning Darshan & Full Vedic Blessings\n"
            f"📅 {target_date_str} (Live Timings from divyamangalam.com)\n"
            f"✦ ──────────────────────── ✦\n"
            f"{_format_full_panchang_block(live_data)}\n\n"
            f"Start your day with divine sanctum darshan and supreme sacred vibrations.\n\n"
            f"🌐 Free Vedic Kundli, Panchang & Shubh Muhurat: https://divyamangalam.com\n"
            f"Follow @divyamangalam.info • YouTube: @divyamangalaminfo\n\n"
            f"#SubhMuhurat #BrahmaMuhurta #AbhijitMuhurta #RahuKaal #{deity_key.capitalize()} #DailyDarshan #SpiritualMorning #DivyaMangalam"
        )

        if publish_target in ("all", "instagram"):
            publish_instagram_reel(raw_url, caption)

        if publish_target in ("all", "youtube"):
            upload_youtube_short(
                output_video,
                title=f"🌅 Shubh Muhurat Morning Darshan & Divine Blessings ({target_date_str}) #Shorts"[:100],
                description=caption,
                tags=["Subh Muhurat", "Brahma Muhurta", deity_key.capitalize(), "Divya Mangalam", "Shorts", "Morning Prayer"]
            )
    return True

def run_full_length_video(mode, do_publish=True, publish_target="all"):
    """Handles full-length epic devotional cinema releases."""
    configs = {
        "karthika_2min": {
            "name": "Lord Shiva Karthika Deepotsavam 2-Minute Landscape Cinema",
            "render": "render_shiva_karthika_deepotsavam_2min.py",
            "video": "images/shiva_karthika_deepotsavam_2min_instagram.mp4",
            "insta": "instagram-agent/publish_karthika_deepotsavam_2min.js",
            "yt": "publish_karthika_deepotsavam_to_youtube.py"
        },
        "5min_shiva": {
            "name": "Lord Shiva Kartika Pournami 5-Minute Master",
            "video": "images/shiva_kartika_pournami_5min_instagram.mp4",
            "insta": "instagram-agent/publish_shiva_5min_video.js",
            "yt": "publish_shiva_5min_to_youtube.py"
        },
        "5min_suprabhatam": {
            "name": "Lord Venkateswara 5-Minute Suprabhatam",
            "video": "images/venkateswara_suprabhatam_5min_instagram.mp4",
            "insta": "instagram-agent/publish_suprabhatam_video.js",
            "yt": "publish_suprabhatam_to_youtube.py"
        },
        "5min_ayyappa": {
            "name": "Lord Ayyappa Swamiye Saranam 5-Minute Master",
            "video": "images/ayyappa_swamiye_saranam_5min_instagram.mp4",
            "insta": "instagram-agent/publish_ayyappa_video.js",
            "yt": "publish_ayyappa_to_youtube.py"
        },
        "5min_durga": {
            "name": "Maa Durga Aigiri Nandini 5-Minute Epic",
            "video": "images/durga_aigiri_nandini_5min_instagram.mp4",
            "insta": "instagram-agent/publish_durga_5min_video.js",
            "yt": "publish_durga_to_youtube.py"
        },
        "5min_ramayana": {
            "name": "Complete Epic Ramayanam 5-Minute Feature",
            "video": "images/ramayana_5min_full_epic.mp4",
            "insta": "instagram-agent/publish_ramayana_5min_video.js",
            "yt": "publish_ramayana_to_youtube.py"
        },
        "mahabharata_p1": {
            "name": "Srimad Mahabharata Part 1 Adi Parva Cinema Master",
            "render": "render_mahabharata_adi_parva_master.py",
            "video": "images/mahabharata_adi_parva_ep1_instagram.mp4",
            "insta": "instagram-agent/publish_mahabharata_video.js",
            "yt": "publish_mahabharata_to_youtube.py"
        }
    }
    cfg = configs.get(mode)
    if not cfg:
        print(f"Unknown full-length mode: {mode}")
        return False
    print("\n" + "="*60)
    print(f"🎬 [FULL-LENGTH RELEASE] {cfg['name']}")
    print("="*60)

    if cfg.get("render") and not os.path.exists(os.path.join(BASE_DIR, cfg["video"])):
        render_script = os.path.join(BASE_DIR, cfg["render"])
        if os.path.exists(render_script):
            subprocess.run([sys.executable, render_script], check=True)

    if do_publish:
        git_push_assets([cfg["video"]], f"feat(release): publish {cfg['name']} [skip ci]")

        if publish_target in ("all", "instagram"):
            insta_script = os.path.join(BASE_DIR, cfg["insta"])
            if os.path.exists(insta_script):
                try:
                    subprocess.run(["node", insta_script], check=True)
                except Exception as e:
                    print(f"⚠️ Instagram error: {e}")

        if publish_target in ("all", "youtube"):
            yt_script = os.path.join(BASE_DIR, cfg["yt"])
            if os.path.exists(yt_script):
                try:
                    subprocess.run([sys.executable, yt_script], check=True)
                except Exception as e:
                    print(f"⚠️ YouTube error: {e}")
    return True

def main():
    parser = argparse.ArgumentParser(description="Divya Mangalam Autonomous Cloud Subh Muhurat Video Pipeline")
    parser.add_argument("--mode", type=str, default="all", choices=[
        "all", "panchang", "deity", "darshan",
        "karthika_2min", "5min_shiva", "5min_suprabhatam", "5min_ayyappa", "5min_durga", "5min_ramayana", "mahabharata_p1"
    ])
    parser.add_argument("--deity", type=str, default="auto")
    parser.add_argument("--publish", type=str, default="all", choices=["all", "instagram", "youtube", "none"])
    parser.add_argument("--slot", type=str, default="auto", choices=["auto", "morning", "evening"])
    parser.add_argument("--date", type=str, default=None)
    args = parser.parse_args()

    ist_now = get_ist_now()
    if args.date:
        tdate = datetime.datetime.strptime(args.date, "%Y-%m-%d").date()
    else:
        tdate = ist_now.date()

    active_slot = ("morning" if ist_now.hour < 14 else "evening") if args.slot == "auto" else args.slot

    target_date_str = tdate.strftime("%Y-%m-%d")
    weekday_idx = tdate.weekday()
    default_deity_key, deity_name, vara_name, stotram, title_desc = WEEKDAY_DEITY_MAP[weekday_idx]

    active_deity = default_deity_key if args.deity == "auto" else args.deity
    do_publish = (args.publish != "none")

    print("==================================================================")
    print("🕉️ DIVYA MANGALAM — CLOUD SUBH MUHURAT VIDEO & PUBLISHING ENGINE")
    print(f"Date (IST):        {target_date_str} ({vara_name} / {tdate.strftime('%A')})")
    print(f"Slot:              {active_slot.upper()}")
    print(f"Presiding Deity:   {deity_name} ({active_deity.upper()})")
    print(f"Mode:              {args.mode}")
    print(f"Auto-Publish:      {args.publish}")
    print("==================================================================")

    stop_flag = os.path.join(BASE_DIR, "STOP_AUTOMATION")
    if os.path.exists(stop_flag):
        print("🛑 STOP_AUTOMATION flag active! All autonomous pipelines are paused per user request.")
        sys.exit(0)

    setup_cloud_credentials()

    if args.mode in ["karthika_2min", "5min_shiva", "5min_suprabhatam", "5min_ayyappa", "5min_durga", "5min_ramayana", "mahabharata_p1"]:
        run_full_length_video(args.mode, do_publish=do_publish, publish_target=args.publish)
        print("\n🎉 [COMPLETED] Full Length Video Execution Finished Successfully!")
        return

    # In evening 'all' slot, keep the morning calendar reel unless missing for today, and focus on generating a DISTINCT evening song version!
    if args.mode == "panchang" or (args.mode == "all" and (active_slot == "morning" or not os.path.exists(os.path.join(BASE_DIR, "images", f"panchang_reel_{target_date_str}.mp4")))):
        run_panchang_reel_step(target_date_str, do_publish=do_publish, publish_target=args.publish)

    if args.mode in ["all", "deity"]:
        run_deity_dance_step(active_deity, target_date_str, do_publish=do_publish, publish_target=args.publish, slot=active_slot)

    if args.mode == "darshan" or (args.mode == "all" and (active_slot == "morning" or not os.path.exists(os.path.join(BASE_DIR, "images", f"subh_muhurat_{active_deity}_{target_date_str}.mp4")))):
        run_darshan_reel_step(active_deity, target_date_str, do_publish=do_publish, publish_target=args.publish)

    print("\n🎉 [COMPLETED] Cloud Subh Muhurat Pipeline Execution Finished Successfully!")

if __name__ == '__main__':
    main()
