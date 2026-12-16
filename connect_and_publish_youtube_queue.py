#!/usr/bin/env python3
"""
Divya Mangalam — Interactive YouTube OAuth Reconnect, GitHub Secret Sync & Cadence Queue Publisher

What it does:
1. Starts a clean loopback OAuth 2.0 listener on http://127.0.0.1:8080/ (handling /favicon.ico cleanly)
   so you can sign in to Google (divyamangalam.info@gmail.com) and save a fresh yt_token.pickle.
2. Verifies the connected YouTube channel identity via youtube.channels().list(mine=True).
3. Encrypts yt_token.pickle (base64) with Libsodium SealedBox and uploads YOUTUBE_TOKEN_BASE64
   directly to GitHub Actions Secrets (if a GitHub PAT with repo scope is available in .git/config or env).
4. Sequentially publishes queued cadence videos up to --max-uploads (default 5, safely within 10k quota).
"""

import argparse
import base64
import json
import os
import pickle
import re
import sys
import urllib.parse
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, HTTPServer

import requests

from publish_daily_calendar_to_youtube import build_daily_calendar_metadata
from upload_to_youtube import upload_video

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
IMAGES_DIR = os.path.join(BASE_DIR, "images")
CLIENT_SECRETS = os.path.join(BASE_DIR, "client_secrets.json")
TOKEN_PATH = os.path.join(BASE_DIR, "yt_token.pickle")
BACKUP_TOKEN_PATH = os.path.join(BASE_DIR, "yt_token_backup.pickle")
REGISTRY_PATH = os.path.join(IMAGES_DIR, "youtube_published_registry.json")

SCOPES = [
    "https://www.googleapis.com/auth/youtube.upload",
    "https://www.googleapis.com/auth/youtube.readonly",
]

CADENCE_QUEUE = [
    {
        "key": "achyutam_keshavam_leela_youtube",
        "video": os.path.join(IMAGES_DIR, "achyutam_keshavam_leela_youtube.mp4"),
        "meta": os.path.join(IMAGES_DIR, "achyutam_keshavam_leela_youtube_metadata.json"),
        "label": "Achyutam Keshavam — 6 Sacred Leelas of Sri Krishna (16:9 Cinema)",
    },
    {
        "key": "kalabhairava_kashi_youtube",
        "video": os.path.join(IMAGES_DIR, "kalabhairava_kashi_youtube.mp4"),
        "meta": os.path.join(IMAGES_DIR, "kalabhairava_kashi_youtube_metadata.json"),
        "label": "Kalabhairava Ashtakam — Kashi Guardian of Time (16:9 Cinema)",
    },
    {
        "key": "ashtalakshmi_vaibhavam_youtube",
        "video": os.path.join(IMAGES_DIR, "ashtalakshmi_vaibhavam_youtube.mp4"),
        "meta": os.path.join(IMAGES_DIR, "ashtalakshmi_vaibhavam_youtube_metadata.json"),
        "label": "Ashtalakshmi Stotram — 8 Sacred Blessings Cinema (16:9)",
    },
    {
        "key": "daily_calendar_reel_today",
        "video": os.path.join(IMAGES_DIR, "daily_calendar_reel_today.mp4"),
        "meta": os.path.join(IMAGES_DIR, "daily_calendar_reel_today_youtube_metadata.json"),
        "label": "Daily Vedic Calendar & Investment Guide",
    },
    {
        "key": "daily_ganesha_morning_shorts",
        "video": os.path.join(IMAGES_DIR, "daily_ganesha_morning_shorts.mp4"),
        "meta": os.path.join(IMAGES_DIR, "daily_ganesha_morning_shorts_youtube_metadata.json"),
        "label": "Budhavara Lord Ganesha Morning Song Short",
    },
    {
        "key": "daily_ganesha_evening_shorts",
        "video": os.path.join(IMAGES_DIR, "daily_ganesha_evening_shorts.mp4"),
        "meta": os.path.join(IMAGES_DIR, "daily_ganesha_evening_shorts_youtube_metadata.json"),
        "label": "Budhavara Lord Ganesha Evening Song Short",
    },
    {
        "key": "subh_muhurat_ganesha_2026_12_16",
        "video": os.path.join(IMAGES_DIR, "subh_muhurat_ganesha_2026-12-16.mp4"),
        "meta": os.path.join(IMAGES_DIR, "subh_muhurat_ganesha_2026-12-16_youtube_metadata.json"),
        "label": "Budhavara Shubh Muhurat Darshan Short",
    },
    {
        "key": "mahabharata_adi_parva_ep1",
        "video": os.path.join(IMAGES_DIR, "mahabharata_adi_parva_ep1_landscape.mp4"),
        "meta": os.path.join(IMAGES_DIR, "mahabharata_adi_parva_ep1_youtube_metadata.json"),
        "label": "Srimad Mahabharata Part 1 (Adi Parva 1080p)",
    },
    {
        "key": "shiva_karthika_deepotsavam_2min",
        "video": os.path.join(IMAGES_DIR, "shiva_karthika_deepotsavam_2min_landscape.mp4"),
        "meta": os.path.join(IMAGES_DIR, "shiva_karthika_deepotsavam_2min_youtube_metadata.json"),
        "label": "Karthika Deepotsavam Lord Shiva 2-Min Cinema",
    },
]


def load_existing_valid_creds():
    from google.auth.transport.requests import Request

    if not os.path.exists(TOKEN_PATH):
        return None
    try:
        with open(TOKEN_PATH, "rb") as f:
            creds = pickle.load(f)
        if creds and creds.valid:
            return creds
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
            with open(TOKEN_PATH, "wb") as f:
                pickle.dump(creds, f)
            return creds
    except Exception:
        return None
    return None


def interactive_oauth(port: int = 8080, open_browser: bool = True, print_url_only: bool = False):
    from google_auth_oauthlib.flow import InstalledAppFlow

    if not os.path.exists(CLIENT_SECRETS):
        raise FileNotFoundError(f"Missing {CLIENT_SECRETS}")

    redirect_uri = f"http://localhost:{port}/"
    flow = InstalledAppFlow.from_client_secrets_file(
        CLIENT_SECRETS,
        SCOPES,
        redirect_uri=redirect_uri,
    )
    auth_url, _ = flow.authorization_url(
        access_type="offline",
        include_granted_scopes="true",
        prompt="select_account consent",
    )

    print("\n" + "=" * 68, flush=True)
    print("🔐 DIVYA MANGALAM — YOUTUBE OAUTH 2.0 AUTHORIZATION", flush=True)
    print("=" * 68, flush=True)
    print("Sign in with: divyamangalam.info@gmail.com (select channel Divya Mangalam)\n", flush=True)
    print(f"OAUTH_URL={auth_url}\n", flush=True)
    if print_url_only:
        return None

    state = {"code": None, "error": None}

    class OAuthCallbackHandler(BaseHTTPRequestHandler):
        def do_GET(self):
            parsed = urllib.parse.urlparse(self.path)
            if parsed.path == "/favicon.ico":
                self.send_response(204)
                self.end_headers()
                return

            params = urllib.parse.parse_qs(parsed.query)
            if "code" in params:
                state["code"] = params["code"][0]
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.end_headers()
                self.wfile.write(
                    (
                        "<html><body style='font-family:sans-serif;text-align:center;padding:40px;'>"
                        "<h1 style='color:#16a34a;'>Divya Mangalam YouTube Connected!</h1>"
                        "<p>OAuth authorization succeeded. Publishing queued videos & syncing GitHub Secret now.</p>"
                        "<p>You may close this browser tab.</p>"
                        "</body></html>"
                    ).encode("utf-8")
                )
            elif "error" in params:
                state["error"] = params["error"][0]
                self.send_response(400)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.end_headers()
                self.wfile.write(
                    f"<html><body><h1>Authorization failed: {state['error']}</h1></body></html>".encode("utf-8")
                )
            else:
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.end_headers()
                self.wfile.write(
                    f"<meta http-equiv='refresh' content='0;url={auth_url}'><a href='{auth_url}'>Continue to Google Sign-In</a>".encode(
                        "utf-8"
                    )
                )

        def log_message(self, format, *args):
            return

    HTTPServer.allow_reuse_address = True
    server = HTTPServer(("127.0.0.1", port), OAuthCallbackHandler)
    print(f"🌐 Local callback server listening on {redirect_uri} (waiting for Google redirect)...", flush=True)

    if open_browser:
        try:
            if sys.platform == "win32":
                os.startfile(auth_url)
            else:
                import webbrowser
                webbrowser.open(auth_url)
        except Exception:
            pass

    while state["code"] is None and state["error"] is None:
        server.handle_request()
    server.server_close()

    if state["error"]:
        raise RuntimeError(f"Google OAuth returned error: {state['error']}")

    flow.fetch_token(code=state["code"])
    creds = flow.credentials

    if os.path.exists(TOKEN_PATH):
        try:
            with open(TOKEN_PATH, "rb") as src, open(BACKUP_TOKEN_PATH, "wb") as dst:
                dst.write(src.read())
        except Exception:
            pass

    with open(TOKEN_PATH, "wb") as f:
        pickle.dump(creds, f)
    print(f"✅ Saved fresh OAuth credentials to {TOKEN_PATH}", flush=True)
    return creds


def verify_youtube_channel(creds, allow_any_channel: bool = False):
    from googleapiclient.discovery import build

    youtube = build("youtube", "v3", credentials=creds)
    resp = youtube.channels().list(part="snippet,statistics", mine=True).execute()
    items = resp.get("items") or []
    if not items:
        print("⚠️ No YouTube channel found on the authorized Google account!")
        return None
    ch = items[0]
    title = ch["snippet"]["title"]
    ch_id = ch["id"]
    custom_url = ch["snippet"].get("customUrl", "")
    subs = ch.get("statistics", {}).get("subscriberCount", "?")
    vids = ch.get("statistics", {}).get("videoCount", "?")
    print(f"📺 Connected Channel: {title} ({custom_url}) | ID: {ch_id} | Subs: {subs} | Videos: {vids}", flush=True)
    if not allow_any_channel and "divyamangalam" not in f"{title} {custom_url}".lower():
        print(
            f"❌ Connected channel '{title}' ({custom_url}) is NOT Divya Mangalam (@DivyamangalamInfo). "
            "Re-run and select the Divya Mangalam / @DivyamangalamInfo brand channel (or pass --any-channel to override).",
            flush=True,
        )
        return False
    return {"title": title, "id": ch_id, "customUrl": custom_url}


def extract_github_pat_and_repo():
    env_pat = os.getenv("GITHUB_TOKEN") or os.getenv("GH_TOKEN")
    git_cfg = os.path.join(BASE_DIR, ".git", "config")
    owner_repo = "kedari10085/divyamangalam"
    pat = env_pat
    if os.path.exists(git_cfg):
        with open(git_cfg, "r", encoding="utf-8", errors="ignore") as f:
            txt = f.read()
        for line in txt.splitlines():
            m = re.search(r"(https://[^\s]*github\.com/[^\s]+)", line)
            if not m:
                continue
            parsed = urllib.parse.urlparse(m.group(1))
            repo_path = parsed.path.strip("/")
            if repo_path.endswith(".git"):
                repo_path = repo_path[:-4]
            if repo_path:
                owner_repo = repo_path
            if not pat:
                if parsed.password and parsed.password != "x-oauth-basic":
                    pat = parsed.password
                elif parsed.username and parsed.username != "x-access-token":
                    pat = parsed.username
            break
    return owner_repo, pat


def sync_github_secret():
    if not os.path.exists(TOKEN_PATH):
        print("⚠️ Cannot sync GitHub Secret: yt_token.pickle missing.")
        return False

    with open(TOKEN_PATH, "rb") as f:
        token_b64 = base64.b64encode(f.read()).decode("ascii")

    owner_repo, pat = extract_github_pat_and_repo()
    if not pat:
        print("⚠️ No GitHub PAT found in .git/config or GITHUB_TOKEN; update YOUTUBE_TOKEN_BASE64 manually in GitHub Secrets.")
        return False

    try:
        from nacl import encoding, public
    except ImportError:
        print("⚠️ pynacl not installed; cannot encrypt GitHub Actions secret automatically.")
        return False

    headers = {
        "Authorization": f"token {pat}",
        "Accept": "application/vnd.github+json",
    }
    pk_url = f"https://api.github.com/repos/{owner_repo}/actions/secrets/public-key"
    r = requests.get(pk_url, headers=headers, timeout=20)
    if r.status_code != 200:
        print(f"⚠️ Failed to fetch GitHub Actions public key ({r.status_code}): {r.text}")
        return False

    pk_data = r.json()
    public_key = public.PublicKey(pk_data["key"].encode("utf-8"), encoding.Base64Encoder())
    sealed_box = public.SealedBox(public_key)
    encrypted = base64.b64encode(sealed_box.encrypt(token_b64.encode("utf-8"))).decode("utf-8")

    put_url = f"https://api.github.com/repos/{owner_repo}/actions/secrets/YOUTUBE_TOKEN_BASE64"
    put_resp = requests.put(
        put_url,
        headers=headers,
        json={"encrypted_value": encrypted, "key_id": pk_data["key_id"]},
        timeout=20,
    )
    if put_resp.status_code in (201, 204):
        print(f"☁️ Synced YOUTUBE_TOKEN_BASE64 to GitHub Actions Secrets ({owner_repo}) [HTTP {put_resp.status_code}]!", flush=True)
        return True
    print(f"⚠️ GitHub Secret update returned HTTP {put_resp.status_code}: {put_resp.text}")
    return False


def load_registry() -> dict:
    if os.path.exists(REGISTRY_PATH):
        try:
            with open(REGISTRY_PATH, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return {}


def save_registry(reg: dict):
    with open(REGISTRY_PATH, "w", encoding="utf-8") as f:
        json.dump(reg, f, ensure_ascii=False, indent=2)


def publish_queue(max_uploads: int = 5):
    # Ensure today's daily calendar metadata reflects live panchang_today.json
    panchang_path = os.path.join(IMAGES_DIR, "panchang_today.json")
    cal_meta = os.path.join(IMAGES_DIR, "daily_calendar_reel_today_youtube_metadata.json")
    if os.path.exists(panchang_path):
        build_daily_calendar_metadata(panchang_path, cal_meta)

    registry = load_registry()
    uploaded = []
    failed = []
    skipped = []

    ist = timezone(timedelta(hours=5, minutes=30))
    for item in CADENCE_QUEUE:
        if len(uploaded) >= max_uploads:
            skipped.append((item["label"], "Reached --max-uploads quota guard"))
            continue

        video_path = item["video"]
        meta_path = item["meta"]
        if not os.path.exists(video_path):
            skipped.append((item["label"], "Video file not found locally"))
            continue

        # Daily calendar is allowed once per IST date; static epics skipped if already registered
        ist_date = datetime.now(ist).strftime("%Y-%m-%d")
        reg_key = f"{item['key']}:{ist_date}" if item["key"] == "daily_calendar_reel_today" else item["key"]
        if reg_key in registry:
            skipped.append((item["label"], f"Already uploaded ({registry[reg_key]['url']})"))
            continue

        print(f"\n▶️ Publishing [{len(uploaded) + 1}/{max_uploads}]: {item['label']}", flush=True)
        yt_id = upload_video(video_path, meta_path)
        if yt_id:
            url = f"https://youtu.be/{yt_id}"
            registry[reg_key] = {
                "yt_id": yt_id,
                "url": url,
                "label": item["label"],
                "uploaded_at_ist": datetime.now(ist).isoformat(),
            }
            save_registry(registry)
            uploaded.append((item["label"], url))
        else:
            failed.append(item["label"])
            # Stop immediately if token became invalid or quota limit likely hit
            break

    print("\n" + "=" * 68)
    print("📊 YOUTUBE CADENCE PUBLISH SUMMARY")
    print("=" * 68)
    for label, url in uploaded:
        print(f"  ✅ {label} -> {url}")
    for label, reason in skipped:
        print(f"  ⏭️ {label} -> {reason}")
    for label in failed:
        print(f"  ❌ {label} -> FAILED")
    return len(uploaded) > 0 and len(failed) == 0


def main():
    parser = argparse.ArgumentParser(description="Reconnect YouTube OAuth, sync GitHub Secret & publish queued videos")
    parser.add_argument("--port", type=int, default=8080)
    parser.add_argument("--max-uploads", type=int, default=5)
    parser.add_argument("--force-reauth", action="store_true")
    parser.add_argument("--auth-only", action="store_true")
    parser.add_argument("--publish-only", action="store_true")
    parser.add_argument("--no-browser", action="store_true")
    parser.add_argument("--print-url-only", action="store_true")
    parser.add_argument("--any-channel", action="store_true")
    args = parser.parse_args()

    if args.print_url_only:
        interactive_oauth(port=args.port, open_browser=False, print_url_only=True)
        return

    creds = None if args.force_reauth else load_existing_valid_creds()
    if creds is None:
        if args.publish_only:
            print("❌ No valid YouTube token found for --publish-only.")
            sys.exit(1)
        creds = interactive_oauth(port=args.port, open_browser=not args.no_browser)

    ch_info = verify_youtube_channel(creds, allow_any_channel=args.any_channel)
    if ch_info is False:
        print("❌ Wrong channel authorized — re-run with --force-reauth and pick @DivyamangalamInfo.", flush=True)
        sys.exit(1)
    sync_github_secret()

    if args.auth_only:
        print("✅ Auth & GitHub Secret sync complete (--auth-only).")
        return

    ok = publish_queue(max_uploads=args.max_uploads)
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
