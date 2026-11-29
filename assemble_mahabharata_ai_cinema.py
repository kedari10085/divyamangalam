#!/usr/bin/env python3
"""
assemble_mahabharata_ai_cinema.py — Kling / Google Flow / Wan AI Clip Devotional Finisher
=======================================================================================
Takes raw generative AI video clips (5s-8s MP4s generated via Google Flow Veo 3, Kling AI,
or Colab Wan 2.2 / CogVideoX) and elevates them into broadcast-grade Divya Mangalam cinema:
  - Preserves true character motion with smooth 30fps interpolation & seamless crossfade loops
  - Adds luminous temple diya optical glow, fire sparks, petals & golden dust particles
  - Burns crisp Devanagari gold Sloka cards & chapter progress indicators
  - Mixes full synchronized Mahabharata voice narration + sidechain-ducked flute score (-14 LUFS)
    (or uses pure sweeping devotional instrumental score in '--mode trailer' 48s showcase)
  - Exports BOTH 1920x1080 16:9 YouTube Master AND 1080x1920 9:16 Luxury Framed Instagram Reel
"""

from __future__ import annotations

import argparse
import dataclasses
import glob
import os
import sys
import tempfile

from cinema_engine import CinemaEngine, CinemaProjectConfig
from render_mahabharata_adi_parva_master import (
    BASE_DIR,
    DEFAULT_DURATION_S,
    build_config,
    build_synchronized_soundtrack,
)

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")


# Veo 3 / Google Flow / Kling Pro Prompts following Camera + Framing + Physics + Devotional VFX
CHAPTER_AI_PROMPTS = [
    {
        "act": 1,
        "name": "Vyasa & Lord Ganesha",
        "keyframe": "images/mahabharata_p1_scene1_vyasa.jpg",
        "prompt": (
            "Slow cinematic dolly-in medium-wide shot, 35mm anamorphic lens, shallow bokeh depth of field. "
            "In a peaceful misty Himalayan hermitage at golden dawn, aged sage Maharshi Veda Vyasa gently raises "
            "his hand speaking sacred verses while four-armed golden-crowned Lord Ganesha sits calmly inscribing "
            "onto glowing palm-leaf manuscripts. Flickering brass oil lamps cast warm trembling light across "
            "silken yellow robes, gentle morning mist drifts past cedar pines, sacred golden embers float upward. "
            "No text overlays, hyper-detailed photorealistic sacred oil painting realism."
        ),
    },
    {
        "act": 2,
        "name": "Bhishma Pratigya on Ganga",
        "keyframe": "images/mahabharata_p1_scene2_bhishma.jpg",
        "prompt": (
            "Slow dramatic low-angle crane-up tracking shot bathed in heavenly volumetric sunbeams piercing dark "
            "monsoon storm clouds. Standing ankle-deep in rippling golden waters of River Ganga, noble warrior "
            "Prince Devavrata Bhishma slowly raises his right hand skyward in unbreakable solemn oath while water "
            "droplets glisten in sunlight and elderly King Shantanu bows humbly beside royal barges. Celestial "
            "golden parijata lotus petals rain down across billowing crimson and gold silk garments. 4K epic filmic motion."
        ),
    },
    {
        "act": 3,
        "name": "Guru Dronacharya & Arjuna",
        "keyframe": "images/mahabharata_p1_scene3_drona_arjuna.jpg",
        "prompt": (
            "Smooth lateral arc tracking shot around heroic young warrior Arjuna standing focused in an ancient "
            "banyan forest ashram. Arjuna slowly draws the taut string of his carved bow toward his cheek with "
            "unblinking razor-sharp gaze locked onto the golden bird perched high in sunlit banyan branches. "
            "Warm forest wind gently stirs saffron dhoti drapes, hanging banyan roots, sacrificial fire smoke, "
            "and suspended dust motes bathed in sacred amber sun rays. Cinematic epic realism."
        ),
    },
    {
        "act": 4,
        "name": "Lakshagriha Fire & Bhima Rescue",
        "keyframe": "images/mahabharata_p1_scene4_lakshagriha.jpg",
        "prompt": (
            "Dramatic sweeping dolly shot under full-moon storm clouds as the towering palace of lac erupts into "
            "roaring crimson-gold infernos behind. Mighty muscular Bhimasena strides purposefully toward an earthen "
            "forest escape tunnel carrying his elderly mother Kunti securely on his shoulder while Pandava brothers "
            "hold blazing torches leading the way. Glowing fire sparks and thick billowing smoke swirl dynamically "
            "in crisp night rim-lighting. Dramatic intense epic cinematography."
        ),
    },
    {
        "act": 5,
        "name": "Draupadi Swayamvara",
        "keyframe": "images/mahabharata_p1_scene5_draupadi_swayamvara.jpg",
        "prompt": (
            "Fluid sweeping orbit camera panning gently down toward a marbled royal assembly hall where humble "
            "disguised warrior Arjuna aims his curved bow skyward while looking sharply down at a bronze bowl "
            "of trembling oil reflecting the spinning golden fish target on the towering dome above. Astonished "
            "royal kings watch from pillars as radiant Princess Draupadi steps forth holding a jasmine garland "
            "under warm chandelier torchlight and drifting flower petals."
        ),
    },
    {
        "act": 6,
        "name": "Indraprastha & Celestial Gandiva",
        "keyframe": "images/mahabharata_p1_scene6_indraprastha_gandiva.jpg",
        "prompt": (
            "Majestic epic crane pullback shot under a fiery crimson-gold dusk sky above gleaming Indraprastha. "
            "On an ornate golden chariot pulled by four striding snowy-white warhorses, blue-complexioned Lord "
            "Sri Krishna stands holding the spinning glowing Sudarshana Chakra while grateful Arjuna folds hands. "
            "On the right, fiery crown-wreathed Agni Deva extends the radiant golden Gandiva bow amid leaping "
            "sacred flames and divine golden sparks. 4K grand finale cinematography."
        ),
    },
]


def resolve_scene_clips(clips_dir: str, num_acts: int = 6) -> list[str | None]:
    """Locate scene1..scene6 AI video clips inside clips_dir flexibly."""
    if not clips_dir or not os.path.isdir(clips_dir):
        return [None] * num_acts

    found: list[str | None] = []
    used: set[str] = set()
    for i in range(1, num_acts + 1):
        candidates = [
            os.path.join(clips_dir, f"scene{i}.mp4"),
            os.path.join(clips_dir, f"act{i}.mp4"),
            os.path.join(clips_dir, f"flow_{i}.mp4"),
            os.path.join(clips_dir, f"kling_{i}.mp4"),
            os.path.join(clips_dir, f"{i}.mp4"),
        ]
        candidates.extend(sorted(glob.glob(os.path.join(clips_dir, f"*scene{i}*.mp4"))))
        candidates.extend(sorted(glob.glob(os.path.join(clips_dir, f"*act{i}*.mp4"))))
        match = next((p for p in candidates if os.path.isfile(p) and p not in used), None)
        if match:
            used.add(match)
        found.append(match)

    # If named sequentially without act numbers (e.g. arbitrary Google Flow download names), fill remaining slots in sorted order
    if not any(found):
        all_mp4 = sorted(glob.glob(os.path.join(clips_dir, "*.mp4")))
        return [all_mp4[i] if i < len(all_mp4) else None for i in range(num_acts)]

    return found


def build_ai_cinema_config(
    clips_dir: str,
    mode: str,
    duration_override: float | None,
    synced_wav: str,
    out_prefix: str,
) -> CinemaProjectConfig:
    total_dur = duration_override if duration_override else (48.0 if mode == "trailer" else DEFAULT_DURATION_S)
    base_cfg = build_config(total_dur, synced_wav)

    clip_paths = resolve_scene_clips(clips_dir, len(base_cfg.acts))
    clip_speed = 1.0 if mode == "trailer" else 0.78

    upgraded_acts = []
    for act, clip_path in zip(base_cfg.acts, clip_paths):
        if clip_path:
            upgraded_acts.append(
                dataclasses.replace(
                    act,
                    video_clip_path=clip_path,
                    clip_playback_speed=clip_speed,
                    bloom_strength=max(0.14, act.bloom_strength * 0.72),
                )
            )
        else:
            upgraded_acts.append(act)

    out_dir = os.path.join(BASE_DIR, "images")
    return dataclasses.replace(
        base_cfg,
        project_name=f"Srimad Mahabharata Part 1: Adi Parva ({'AI Cinema Trailer' if mode == 'trailer' else 'AI Cinema Full Edition'})",
        audio_path=synced_wav,
        output_landscape_mp4=os.path.join(out_dir, f"{out_prefix}_landscape.mp4"),
        output_instagram_mp4=os.path.join(out_dir, f"{out_prefix}_instagram.mp4"),
        metadata_json_path=os.path.join(out_dir, f"{out_prefix}_youtube_metadata.json"),
        acts=upgraded_acts,
        instagram_video_bitrate="3000k" if total_dur <= 60 else "2200k",
    )


def print_prompts() -> None:
    print("\n" + "=" * 78)
    print("🎬 GOOGLE FLOW (VEO 3) & KLING AI — 6 ADI PARVA CINEMA PROMPTS")
    print("   Upload each keyframe as First Frame (16:9), paste prompt, click Generate.")
    print("=" * 78)
    for item in CHAPTER_AI_PROMPTS:
        print(f"\n[Act {item['act']}: {item['name']}]")
        print(f"Keyframe : {item['keyframe']}")
        print(f"Prompt   : {item['prompt']}")
    print("\nNegative Prompt (Kling / Wan): blurry, deformed limbs, extra arms, modern objects, text watermark, low-res")
    print("=" * 78 + "\n")


def main() -> None:
    parser = argparse.ArgumentParser(description="Assemble Google Flow / Kling / Wan AI clips into Mahabharata Devotional Cinema")
    parser.add_argument("--clips-dir", default=os.path.join(BASE_DIR, "ai_clips", "mahabharata_p1"), help="Folder containing scene1..scene6 MP4 clips")
    parser.add_argument("--mode", choices=["full", "trailer"], default="full", help="'full' (189s voice+music) or 'trailer' (48s crisp 8s/clip musical highlight)")
    parser.add_argument("--duration", type=float, default=None, help="Optional custom duration in seconds")
    parser.add_argument("--out-prefix", default="mahabharata_adi_parva_ai_cinema", help="Output filename prefix inside images/")
    parser.add_argument("--skip-instagram", action="store_true", help="Skip 9:16 Instagram export")
    parser.add_argument("--print-prompts", action="store_true", help="Print copy-paste Veo 3 / Kling prompts and exit")
    args = parser.parse_args()

    if args.print_prompts:
        print_prompts()
        return

    os.makedirs(args.clips_dir, exist_ok=True)
    clips = resolve_scene_clips(args.clips_dir)
    ai_count = sum(1 for c in clips if c)
    print(f"🎬 Found {ai_count}/6 generative AI clips in: {args.clips_dir}")
    for idx, c in enumerate(clips, 1):
        print(f"   Act {idx}: {os.path.basename(c) if c else '[Painting Fallback Canvas]'}")

    total_dur = args.duration if args.duration else (48.0 if args.mode == "trailer" else DEFAULT_DURATION_S)
    if args.mode == "full" and total_dur < 185.0:
        print(f"⚠️ Full narrated audio requires >=185s; clamping duration to {DEFAULT_DURATION_S:.0f}s to avoid overlapping voices.")
        total_dur = DEFAULT_DURATION_S
        args.duration = DEFAULT_DURATION_S
    with tempfile.TemporaryDirectory() as audio_tmp:
        if args.mode == "trailer":
            bg_music = os.path.join(BASE_DIR, "audio", "ramayan_5min_musical.mp3")
            if not os.path.exists(bg_music):
                bg_music = os.path.join(BASE_DIR, "audio", "krishna_divine_flute.mp3")
            soundtrack = bg_music
            print(f"🎵 Trailer mode ({total_dur:.0f}s): using pure sacred orchestral flute score...")
        else:
            soundtrack = os.path.join(audio_tmp, "adi_parva_ai_synced.wav")
            print(f"🎵 Full narrated mode ({total_dur:.0f}s): building chapter-synchronized narration + sidechain score...")
            build_synchronized_soundtrack(total_dur, soundtrack)

        cfg = build_ai_cinema_config(args.clips_dir, args.mode, args.duration, soundtrack, args.out_prefix)
        CinemaEngine(cfg).render(render_instagram=not args.skip_instagram)


if __name__ == "__main__":
    main()
