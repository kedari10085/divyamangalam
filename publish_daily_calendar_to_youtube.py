#!/usr/bin/env python3
"""
Divya Mangalam — Daily Vedic Calendar & Panchang YouTube Shorts Publisher
Reads live Panchang data (Speciality, Best Investment Windows, Muhurats)
and publishes today's dynamic Vedic Calendar Reel to YouTube Shorts.
"""

import json
import os
import subprocess
import sys
from datetime import datetime, timedelta, timezone

from upload_to_youtube import upload_video

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
IMAGES_DIR = os.path.join(BASE_DIR, "images")


def ist_today_str() -> str:
    ist = timezone(timedelta(hours=5, minutes=30))
    return datetime.now(ist).strftime("%Y-%m-%d")


def build_daily_calendar_metadata(panchang_path: str, meta_path: str) -> dict:
    p = {}
    if os.path.exists(panchang_path):
        with open(panchang_path, "r", encoding="utf-8") as f:
            p = json.load(f)

    date_str = p.get("date_str") or ist_today_str()
    day_vedic = p.get("day_vedic") or "Daily"
    day_en = p.get("day_en") or ""
    deity_name = (p.get("deity") or {}).get("deity_name") or "Sacred Deity"
    speciality = (p.get("speciality") or {}).get("title") or "Daily Vedic Auspicious Observance"
    invest = p.get("investment") or {}
    best_invest = invest.get("best_window") or p.get("amrit_kaal") or p.get("abhijit") or "See Panchang"
    invest_verdict = invest.get("verdict") or "Check Choghadiya"

    title = f"🕉️ {day_vedic} Vedic Calendar ({date_str}) • Best Invest & Muhurat | Divya Mangalam #Shorts"
    if len(title) > 100:
        title = f"🕉️ Daily Vedic Panchang & Best Invest Time ({date_str}) #Shorts"

    description = (
        f"🕉️ Today's Live Vedic Calendar & Shubh Muhurat — {date_str} ({day_vedic} / {day_en})\n"
        f"✨ Day Speciality: {speciality}\n"
        f"🙏 Presiding Deity: {deity_name}\n\n"
        f"📅 LIVE PANCHANG TIMINGS (divyamangalam.com):\n"
        f"• Sunrise: {p.get('sunrise', 'See site')} | Sunset: {p.get('sunset', 'See site')}\n"
        f"• Tithi: {p.get('tithi', 'Today')}\n"
        f"• Nakshatra: {p.get('nakshatra', 'Today')}\n"
        f"• Yoga: {p.get('yoga', 'Auspicious')}\n"
        f"• Brahma Muhurta: {p.get('brahma_muhurta', 'Early Morning')}\n"
        f"• Abhijit Muhurta: {p.get('abhijit', 'Noon')}\n"
        f"• Vijaya Muhurta: {p.get('vijaya_muhurta', 'Afternoon')}\n"
        f"• Rahu Kaal (Avoid): {p.get('rahu_kaal', 'Check App')}\n"
        f"• Yamagandam (Avoid): {p.get('yamagandam', 'Check App')}\n"
        f"• Gulika Kalam: {p.get('gulika', 'Check App')}\n\n"
        f"💰 DAILY INVESTMENT & AUSPICIOUS TIMINGS:\n"
        f"• Best Window: {best_invest}\n"
        f"• Guidance: {invest_verdict}\n\n"
        f"🌐 Live Clock, Full Panchang & Free Kundli: https://divyamangalam.com\n"
        f"📲 Instagram: @divyamangalam.info • YouTube: @divyamangalaminfo\n\n"
        f"#Shorts #VedicCalendar #DailyPanchang #ShubhMuhurat #BestTimeToInvest "
        f"#HinduCalendar #DivyaMangalam #SanatanaDharma"
    )

    meta = {
        "title": title,
        "description": description,
        "tags": [
            "Daily Panchang",
            "Vedic Calendar",
            "Shubh Muhurat",
            "Best Time To Invest",
            day_vedic,
            "Divya Mangalam",
            "Shorts",
        ],
        "category": "22",
        "privacyStatus": "public",
    }

    with open(meta_path, "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False, indent=2)
    return meta


def main():
    video_path = os.path.join(IMAGES_DIR, "daily_calendar_reel_today.mp4")
    panchang_path = os.path.join(IMAGES_DIR, "panchang_today.json")
    meta_path = os.path.join(IMAGES_DIR, "daily_calendar_reel_today_youtube_metadata.json")

    today = ist_today_str()
    needs_regen = not os.path.exists(video_path) or not os.path.exists(panchang_path)
    if not needs_regen and os.path.exists(panchang_path):
        try:
            with open(panchang_path, "r", encoding="utf-8") as f:
                loaded_p = json.load(f)
                if loaded_p.get("date_str") != today or loaded_p.get("city") != "nellore":
                    needs_regen = True
        except Exception:
            needs_regen = True

    if needs_regen:
        gen_script = os.path.join(BASE_DIR, "generate_dynamic_daily_calendar_reel.py")
        if os.path.exists(gen_script):
            print(f"📅 Generating fresh Daily Vedic Calendar reel for {today}...")
            subprocess.run([sys.executable, gen_script, "--date", today], check=True)

    if not os.path.exists(video_path):
        print(f"❌ Daily calendar video not found at {video_path}")
        sys.exit(1)

    build_daily_calendar_metadata(panchang_path, meta_path)
    yt_id = upload_video(video_path, meta_path)
    if yt_id:
        print(f"🎉 Daily Vedic Calendar Reel published to YouTube: https://youtu.be/{yt_id}")
        sys.exit(0)
    print("❌ Daily Vedic Calendar YouTube upload failed.")
    sys.exit(1)


if __name__ == "__main__":
    main()
