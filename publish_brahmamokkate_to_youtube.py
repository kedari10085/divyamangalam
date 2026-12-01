#!/usr/bin/env python3
"""
Divya Mangalam — Annamayya Brahmamokkate 11-Scene Devotional Story YouTube Publisher
Uploads the 1920x1080 Full HD landscape video to @divyamangalaminfo.
"""

import os
import sys
from upload_to_youtube import upload_video

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
VIDEO_FILE = os.path.join(BASE_DIR, "images", "brahmamokkate_annamayya_movie.mp4")
META_FILE = os.path.join(BASE_DIR, "images", "brahmamokkate_annamayya_movie_youtube_metadata.json")


if __name__ == "__main__":
    print("=" * 50)
    print("DIVYA MANGALAM — BRAHMAMOKKATE YOUTUBE PUBLISHER")
    print("=" * 50)
    if not os.path.exists(VIDEO_FILE):
        print("Error: Video not found at:", VIDEO_FILE)
        sys.exit(1)

    yt_id = upload_video(VIDEO_FILE, META_FILE)
    if yt_id:
        print(f"Published: https://youtu.be/{yt_id}")
    else:
        print("YouTube upload did not complete.")
        sys.exit(1)
