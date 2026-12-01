"""
Divya Mangalam — 60-Second Lord Surya Narayana Sunday Devotional Reel
Full 1-Minute Vertical Video (1080x1920 at 24fps)
Powered by local Ollama Llama-3.2 (3B) devotional narration script,
432 Hz sacred solar drone, Edge-TTS divine voiceover & temple reverberation.
"""

import os, sys, math, datetime, argparse, wave, struct, subprocess, asyncio
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import imageio_ffmpeg

if hasattr(sys.stdout, 'reconfigure'):
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass

try:
    import edge_tts
    HAS_EDGE_TTS = True
except ImportError:
    HAS_EDGE_TTS = False

from generate_clock_post import calculate_clock_data, draw_vector_star, draw_vector_triangle, draw_sun_icon, draw_moon_icon

def create_432hz_drone(wav_path, duration=60.0, sample_rate=44100):
    n_samples = int(sample_rate * duration)
    with wave.open(wav_path, 'w') as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(sample_rate)
        for i in range(n_samples):
            t = i / sample_rate
            env = 1.0
            if t < 1.5: env = t / 1.5
            elif t > duration - 2.0: env = (duration - t) / 2.0
            
            # 432 Hz + 108 Hz + 216 Hz solar harmonics
            val = (
                0.38 * math.sin(2 * math.pi * 432 * t) +
                0.32 * math.sin(2 * math.pi * 108 * t) +
                0.30 * math.sin(2 * math.pi * 216 * t)
            ) * env
            sample = int(val * 16000)
            wav.writeframes(struct.pack('<h', sample))

async def synthesize_surya_voiceover(text, output_mp3):
    if not HAS_EDGE_TTS:
        return False
    try:
        # Soothing, soulful, and expressive Indian voice
        comm = edge_tts.Communicate(text, 'en-IN-NeerjaExpressiveNeural', rate='-8%', pitch='+0Hz')
        await comm.save(output_mp3)
        return True
    except Exception as e:
        try:
            comm = edge_tts.Communicate(text, 'en-IN-NeerjaNeural', rate='-8%')
            await comm.save(output_mp3)
            return True
        except Exception as e2:
            print(f"Warning: Edge-TTS synthesis failed ({e2}), falling back.")
            return False

def render_surya_60s_reel(target_date=None, output_mp4="images/surya_60s_reel.mp4", duration=60.0):
    if target_date is None:
        target_date = datetime.date(2026, 11, 1) # Sunday

    data = calculate_clock_data(target_date)
    ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()

    W, H = 1080, 1920
    FPS = 24
    TOTAL_FRAMES = int(FPS * duration)

    temp_drone = "temp_surya_drone.wav"
    temp_vocal = "temp_surya_vocal.mp3"
    temp_audio = "temp_surya_audio_final.wav"
    temp_video = "temp_surya_video.mp4"

    # 1. Prepare Sacred Music & Audio (Aditya Hrudayam Bhajan / Stotra)
    music_file = "audio/surya_music_60s.wav"
    if not os.path.exists(music_file) and os.path.exists("audio/aditya_hrudayam.mp3"):
        print("[SURYA 60S] Extracting 60s Aditya Hrudayam sacred hymn...")
        subprocess.run([
            ffmpeg_exe, '-y',
            '-ss', '00:00:00', '-t', '60',
            '-i', 'audio/aditya_hrudayam.mp3',
            '-c:a', 'pcm_s16le',
            music_file
        ], check=True)

    # 2. Get Soothing Devotional Narration Script
    vo_script = (
        "Om Suryaya Namah... Om Ghrinih Suryaya Namah. "
        "As the divine Sun God, Lord Surya Narayana, ascends upon His celestial golden chariot drawn by seven radiant horses, "
        "may His eternal grace awaken deep peace, health, and vitality in your heart. "
        "Today on Ravivara, harness the golden Abhijit Muhurta at midday for victory and auspicious new beginnings. "
        "During Rahu Kaal, pause, reflect inward, and chant the sacred Gayatri mantra. "
        "May the light of Surya Bhagavan illuminate your soul with unshakeable courage, longevity, and divine peace. "
        "Divya Mangalam wishes you a radiant, blessed Sunday. Om Suryaya Namah."
    )
    print(f"[SURYA 60S] Synthesizing soothing devotional voiceover ({len(vo_script.split())} words)...")
    has_vocal = asyncio.run(synthesize_surya_voiceover(vo_script, temp_vocal))

    # 3. Mix Audio: Sacred Aditya Hrudayam Music + Soothing Soulful Voice
    if os.path.exists(music_file) and has_vocal and os.path.exists(temp_vocal):
        print("[SURYA 60S] Mixing Aditya Hrudayam sacred music + soothing voice with temple reverb...")
        filter_str = (
            '[0:a]volume=0.42[bgm];'
            '[1:a]adelay=3500|3500,volume=1.45,aecho=0.8:0.7:30:0.2[voc];'
            '[bgm][voc]amix=inputs=2:duration=first:dropout_transition=2[aout]'
        )
        mix_cmd = [
            ffmpeg_exe, '-y',
            '-i', music_file,
            '-i', temp_vocal,
            '-filter_complex', filter_str,
            '-map', '[aout]',
            '-c:a', 'pcm_s16le',
            '-t', '60',
            temp_audio
        ]
        subprocess.run(mix_cmd, check=True)
    elif has_vocal and os.path.exists(temp_vocal):
        print(f"[SURYA 60S] Synthesizing {duration}s 432 Hz drone as fallback...")
        create_432hz_drone(temp_drone, duration=duration)
        mix_cmd = [
            ffmpeg_exe, '-y',
            '-i', temp_drone,
            '-i', temp_vocal,
            '-filter_complex', '[0:a]volume=0.25[d];[1:a]adelay=3000|3000,volume=1.45,aecho=0.8:0.8:35:0.25[v];[d][v]amix=inputs=2:duration=first[aout]',
            '-map', '[aout]',
            '-c:a', 'pcm_s16le',
            temp_audio
        ]
        subprocess.run(mix_cmd, check=True)
    elif os.path.exists(music_file):
        temp_audio = music_file
    else:
        create_432hz_drone(temp_drone, duration=duration)
        temp_audio = temp_drone

    try:
        import fetch_live_panchang
        _ist_d = (datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=5, minutes=30)).date()
        _live = fetch_live_panchang.get_live_muhurat_data(_ist_d) or {}
    except Exception:
        _live = {}
    _abhijit_str = _live.get("abhijit", "See divyamangalam.com")
    _rahu_str = _live.get("rahu_kaal", "See divyamangalam.com")

    # 4. Load Base Image of Lord Surya
    surya_img_path = "images/surya_bhagavan.jpg"
    if os.path.exists(surya_img_path):
        base_surya = Image.open(surya_img_path).convert("RGBA")
    else:
        base_surya = Image.new("RGBA", (1024, 1024), (245, 158, 11, 255))

    # Fonts
    font_bold = r"C:\Windows\Fonts\segoeuib.ttf"
    font_reg = r"C:\Windows\Fonts\segoeui.ttf"
    font_indic = r"C:\Windows\Fonts\Nirmala.ttc"

    def get_font(path, size, index=0):
        try:
            return ImageFont.truetype(path, size, index=index)
        except Exception:
            return ImageFont.load_default()

    f_brand = get_font(font_bold, 32)
    f_title = get_font(font_bold, 44)
    f_mantra_sa = get_font(font_indic, 54, index=1)
    f_subtitle = get_font(font_bold, 28)
    f_phase_badge = get_font(font_bold, 24)
    f_card_title = get_font(font_bold, 30)
    f_body = get_font(font_reg, 26)
    f_highlight = get_font(font_bold, 32)
    f_url = get_font(font_bold, 30)

    # Pre-render full-bleed background for vertical framing
    scale_h = H / base_surya.height
    bg_w = int(base_surya.width * scale_h * 1.15)
    bg_h = int(H * 1.15)
    bg_full = base_surya.resize((bg_w, bg_h), Image.Resampling.LANCZOS)
    bg_crop = bg_full.crop(((bg_w - W) // 2, (bg_h - H) // 2, (bg_w - W) // 2 + W, (bg_h - H) // 2 + H))
    bg_blurred = bg_crop.filter(ImageFilter.GaussianBlur(radius=26))

    # Dark overlays for top and bottom readability
    top_dark = Image.new("RGBA", (W, 400), (0, 0, 0, 190))
    bot_dark = Image.new("RGBA", (W, 580), (0, 0, 0, 210))

    # Start ffmpeg pipe for video frames
    cmd_video = [
        ffmpeg_exe, '-y',
        '-f', 'rawvideo',
        '-vcodec', 'rawvideo',
        '-s', f"{W}x{H}",
        '-pix_fmt', 'rgba',
        '-r', str(FPS),
        '-i', '-',
        '-c:v', 'libx264',
        '-pix_fmt', 'yuv420p',
        '-preset', 'fast',
        '-crf', '19',
        temp_video
    ]
    proc = subprocess.Popen(cmd_video, stdin=subprocess.PIPE)

    print(f"[SURYA 60S] Rendering {TOTAL_FRAMES} frames ({duration}s at {FPS}fps)...")

    # 4 distinct 15-second narrative phases:
    # Phase 1 (0s–15s): Divine Dawn & Darshan (Seven Horse Chariot)
    # Phase 2 (15s–30s): Cosmic Health & Arogyam Bhaskarad Ichhet
    # Phase 3 (30s–45s): Sunday Timings: Abhijit vs Rahu Kaal
    # Phase 4 (45s–60s): Gayatri Blessings & Illumination
    phase_titles = [
        ("PHASE 1: DIVINE DAWN", "Lord Surya Narayana Darshan", "Om Suryaya Namah • Golden Chariot of 7 Horses"),
        ("PHASE 2: COSMIC POWER", "Arogyam Bhaskarad Ichhet", "Supreme Giver of Health, Vitality & Illumination"),
        ("PHASE 3: TODAY'S MUHURAT", "Sunday Horology Windows", "Abhijit Midday Victory • Rahu Kaal Evening Caution"),
        ("PHASE 4: DIVINE BLESSINGS", "Radiance, Peace & Vitality", "May Lord Surya illuminate your consciousness")
    ]

    for frame_idx in range(TOTAL_FRAMES):
        t_sec = frame_idx / float(FPS)
        phase_idx = min(int(t_sec / 15.0), 3)
        p_badge, p_title, p_sub = phase_titles[phase_idx]

        # Base frame: blurred atmospheric deity background
        frame = bg_blurred.copy()

        # Dynamic Ken Burns Zoom on Center Deity (1080x1080 square in middle)
        # Slow zoom in: 1.0 to 1.15 over 60s
        zoom_factor = 1.0 + 0.12 * math.sin(math.pi * (t_sec / duration))
        dw = int(760 * zoom_factor)
        dh = int(760 * zoom_factor)
        deity_scaled = base_surya.resize((dw, dh), Image.Resampling.LANCZOS)
        
        # Center square position
        cx = W // 2
        cy = 820
        dx = cx - dw // 2
        dy = cy - dh // 2
        
        # Golden glowing frame behind deity
        glow_pulse = 0.5 + 0.5 * math.sin(2 * math.pi * t_sec * 0.8)
        glow_w = dw + int(24 * glow_pulse)
        glow_h = dh + int(24 * glow_pulse)
        
        glow_img = Image.new("RGBA", (glow_w, glow_h), (255, 183, 77, int(90 * glow_pulse)))
        frame.paste(glow_img, (cx - glow_w//2, cy - glow_h//2), glow_img)
        
        # Paste deity in center
        frame.paste(deity_scaled, (dx, dy), deity_scaled)

        # Draw overlays
        frame.paste(top_dark, (0, 0), top_dark)
        frame.paste(bot_dark, (0, H - 580), bot_dark)

        draw = ImageDraw.Draw(frame)

        # Gold Borders
        draw.rectangle([(25, 25), (W - 25, H - 25)], outline='#FFD700', width=3)
        draw.rectangle([(32, 32), (W - 32, H - 32)], outline='#855A10', width=1)

        for cx_s, cy_s in [(50, 50), (W - 50, 50), (50, H - 50), (W - 50, H - 50)]:
            draw_vector_star(draw, cx_s, cy_s, 14, '#FFD700')

        # Top Header
        draw_vector_star(draw, 220, 105, 12, '#FFD700')
        draw.text((250, 85), "DIVYA MANGALAM", fill='#FFD700', font=f_brand)
        draw_vector_star(draw, 860, 105, 12, '#FFD700')

        draw.text((W//2, 160), "SUNDAY • LORD SURYA NARAYANA", fill='#FFFFFF', font=f_title, anchor='mm')
        draw.text((W//2, 215), "ॐ घृणिः सूर्याय नमः", fill='#FFD700', font=f_mantra_sa, anchor='mm')

        # 4 Progress Bars at Top
        tracker_y = 270
        bar_w = (W - 120 - 30) // 4
        for i in range(4):
            bx = 60 + i * (bar_w + 10)
            is_active = (i == phase_idx)
            is_past = (i < phase_idx)
            fill_col = '#F59E0B' if (is_active or is_past) else '#3D2A14'
            border_col = '#FDE68A' if is_active else '#5A4210'
            draw.rounded_rectangle([(bx, tracker_y), (bx + bar_w, tracker_y + 12)], radius=6, fill=fill_col, outline=border_col, width=2 if is_active else 1)

        # Phase Badge (Current Chapter)
        draw.rounded_rectangle([(70, 310), (70 + 440, 360)], radius=12, fill='#B45309', outline='#FDE68A', width=2)
        draw.text((90, 322), p_badge, fill='#FFFFFF', font=f_phase_badge)

        # Lower Dynamic Information Card (Changes every 15s)
        CARD_Y = 1260
        CARD_H = 460
        draw.rounded_rectangle([(60, CARD_Y), (W - 60, CARD_Y + CARD_H)], radius=22, fill='#160E06', outline='#F59E0B', width=3)

        if phase_idx == 0:
            # Phase 1: Divine Dawn
            draw.text((95, CARD_Y + 35), "THE GOLDEN SUN GOD (SURYA)", fill='#FFD700', font=f_card_title)
            draw.text((95, CARD_Y + 80), "Salutations to Lord Surya Narayana", fill='#FFFFFF', font=f_highlight)
            draw.text((95, CARD_Y + 145), "Riding the golden chariot drawn by seven radiant horses,", fill='#E2E8F0', font=f_body)
            draw.text((95, CARD_Y + 185), "symbolizing the seven rays of cosmic light and seven days.", fill='#E2E8F0', font=f_body)
            draw.text((95, CARD_Y + 245), "Mantra: Om Hram Hrim Hraum Sah Suryaya Namah", fill='#FCD34D', font=f_body)
            draw.text((95, CARD_Y + 300), "Today is Sunday (Ravivara) — The Day of Radiant Health.", fill='#FDE68A', font=f_body)

        elif phase_idx == 1:
            # Phase 2: Arogyam Bhaskarad Ichhet
            draw.text((95, CARD_Y + 35), "VEDIC WISDOM: AROGYAM BHASKARAD ICHHET", fill='#FFD700', font=f_card_title)
            draw.text((95, CARD_Y + 80), "“Seek Radiant Health from the Sun God”", fill='#FFFFFF', font=f_highlight)
            draw.text((95, CARD_Y + 145), "Lord Surya governs the Heart, Vitality (Prana), and Eyes.", fill='#E2E8F0', font=f_body)
            draw.text((95, CARD_Y + 185), "Worship with copper Arghya water during sunrise removes", fill='#E2E8F0', font=f_body)
            draw.text((95, CARD_Y + 225), "inertia, mental depression, and brings royal leadership.", fill='#E2E8F0', font=f_body)
            draw.text((95, CARD_Y + 285), "Beneficial Gemstone: Ruby (Manikya) • Color: Saffron & Gold", fill='#FCD34D', font=f_body)

        elif phase_idx == 2:
            # Phase 3: Sunday 24h Clock Timings
            draw.text((95, CARD_Y + 35), "TODAY'S 24-HOUR VEDIC TIMINGS", fill='#FFD700', font=f_card_title)
            # Abhijit Row
            draw.rounded_rectangle([(95, CARD_Y + 85), (W - 95, CARD_Y + 180)], radius=14, fill='#0B241A', outline='#10B981', width=2)
            draw.text((120, CARD_Y + 100), f"☀️ ABHIJIT MUHURTA (Midday Victory): {_abhijit_str}", fill='#34D399', font=f_body)
            draw.text((120, CARD_Y + 138), "Supreme for business deals, investments & commencing new tasks.", fill='#A7F3D0', font=f_body)

            # Rahu Kaal Row
            draw.rounded_rectangle([(95, CARD_Y + 205), (W - 95, CARD_Y + 300)], radius=14, fill='#2B0E14', outline='#EF4444', width=2)
            draw.text((120, CARD_Y + 220), f"🚫 RAHU KAAL (Strictly Avoid): {_rahu_str}", fill='#F87171', font=f_body)
            draw.text((120, CARD_Y + 258), "Avoid signing agreements, financial risks, or starting travels.", fill='#FCA5A5', font=f_body)

        else:
            # Phase 4: Gayatri Blessing & CTA
            draw.text((95, CARD_Y + 35), "DIVINE SUNDAY BLESSING", fill='#FFD700', font=f_card_title)
            draw.text((95, CARD_Y + 80), "May Surya Deva Illuminate Your Life", fill='#FFFFFF', font=f_highlight)
            draw.text((95, CARD_Y + 145), "May the divine light banish darkness, remove fear, and", fill='#E2E8F0', font=f_body)
            draw.text((95, CARD_Y + 185), "bestow unshakeable willpower and divine peace.", fill='#E2E8F0', font=f_body)
            draw.text((95, CARD_Y + 255), "Daily Panchang & 24h Clock: https://divyamangalam.com", fill='#FFD700', font=f_body)
            draw.text((95, CARD_Y + 300), "Follow @divyamangalam.info for Daily Darshan Alerts", fill='#FDE68A', font=f_body)

        # Footer CTA
        draw_vector_star(draw, 120, H - 90, 8, '#FFD700')
        draw.text((W//2, H - 90), "Divya Mangalam • 10-Year Interactive Clock & Panchang", fill='#FFD700', font=f_url, anchor='mm')
        draw_vector_star(draw, W - 120, H - 90, 8, '#FFD700')
        draw.text((W//2, H - 50), "✦ Sanatana Dharma • Daily Sacred Darshan • @divyamangalam.info ✦", fill='#FDE68A', font=f_subtitle, anchor='mm')

        # Push frame to ffmpeg
        proc.stdin.write(frame.tobytes())

        if (frame_idx + 1) % 120 == 0:
            print(f"[SURYA 60S] Rendered {frame_idx + 1}/{TOTAL_FRAMES} frames ({(frame_idx + 1)/FPS:.1f}s / {duration:.0f}s)...")

    proc.stdin.close()
    proc.wait()
    print("[SURYA 60S] Video frames completed. Merging audio...")

    os.makedirs(os.path.dirname(os.path.abspath(output_mp4)), exist_ok=True)
    mux_cmd = [
        ffmpeg_exe, '-y',
        '-i', temp_video,
        '-i', temp_audio,
        '-c:v', 'copy',
        '-c:a', 'aac',
        '-b:a', '192k',
        '-shortest',
        output_mp4
    ]
    subprocess.run(mux_cmd, check=True)

    for tmp in [temp_video, temp_drone, temp_vocal, temp_audio]:
        if os.path.exists(tmp):
            try: os.remove(tmp)
            except Exception: pass

    print(f"[SUCCESS] 60-Second Surya Reel created successfully at: {output_mp4}")
    return output_mp4

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description="Generate 60-Second Surya Reel")
    parser.add_argument('--date', type=str, default=None, help="Target date YYYY-MM-DD")
    parser.add_argument('--out', type=str, default="images/surya_60s_reel.mp4", help="Output file path")
    args = parser.parse_args()

    render_surya_60s_reel(output_mp4=args.out)
