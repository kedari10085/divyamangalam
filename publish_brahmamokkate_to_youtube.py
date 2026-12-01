#!/usr/bin/env python3
"""
Divya Mangalam — Annamayya Brahmamokkate 11-Scene Devotional Story YouTube Publisher
Uploads the 1920x1080 Full HD landscape video to @divyamangalaminfo.
"""

import datetime
import json
import os
import sys
from upload_to_youtube import upload_video

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
VIDEO_FILE = os.path.join(BASE_DIR, "images", "brahmamokkate_annamayya_movie.mp4")
META_FILE = os.path.join(BASE_DIR, "images", "brahmamokkate_annamayya_movie_youtube_metadata.json")
RECEIPT_FILE = os.path.join(BASE_DIR, "images", "brahmamokkate_annamayya_youtube_published.json")


if __name__ == "__main__":
    print("=" * 50)
    print("DIVYA MANGALAM — BRAHMAMOKKATE YOUTUBE PUBLISHER")
    print("=" * 50)
    if os.path.exists(RECEIPT_FILE):
        try:
            info = json.load(open(RECEIPT_FILE, encoding="utf-8"))
            if info.get("yt_id"):
                print(f"Already published to YouTube: https://youtu.be/{info['yt_id']} ({info.get('published_at_ist')})")
                sys.exit(0)
        except Exception:
            pass

    if not os.path.exists(VIDEO_FILE):
        print("Error: Video not found at:", VIDEO_FILE)
        sys.exit(1)

    yt_id = upload_video(VIDEO_FILE, META_FILE)
    if yt_id:
        ist_now = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=5, minutes=30)))
        receipt = {
            "yt_id": yt_id,
            "url": f"https://youtu.be/{yt_id}",
            "video": VIDEO_FILE,
            "published_at_ist": ist_now.isoformat(),
        }
        with open(RECEIPT_FILE, "w", encoding="utf-8") as f:
            json.dump(receipt, f, indent=2, ensure_ascii=False)
        print(f"Published: https://youtu.be/{yt_id}")
    else:
        print("YouTube upload did not complete.")
        sys.exit(1)
