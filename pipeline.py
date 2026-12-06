import argparse
import json
import re
import time
from pathlib import Path
from typing import Any, Dict

from config import OUTPUT_DIR
from muse_client import upload_to_muse
from render import assemble_video
from scout import mark_topic_used, pick_next_topic, scout_youtube_outliers
from script_gen import generate_script_package
from visuals import generate_thumbnail
from voice import build_srt_subtitles, synthesize_scene_audio
from yt_publisher import upload_to_youtube


def _slugify(text: str) -> str:
    slug = re.sub(r"[^a-zA-Z0-9]+", "-", text.lower()).strip("-")
    return (slug[:48] or "video") + "-" + time.strftime("%Y%m%d-%H%M%S")


def run_pipeline(
    topic: str,
    angle: str = "",
    demo: bool = False,
    publish: bool = False,
) -> Dict[str, Any]:
    run_id = _slugify(topic)
    run_dir = OUTPUT_DIR / run_id
    work_dir = run_dir / "work"
    audio_dir = work_dir / "audio"
    work_dir.mkdir(parents=True, exist_ok=True)

    print(f"[1/6] Generating script & storyboard for: {topic}")
    pkg = generate_script_package(topic=topic, angle=angle, demo=demo)
    (run_dir / "package.json").write_text(json.dumps(pkg, indent=2, ensure_ascii=False), encoding="utf-8")

    print(f"[2/6] Synthesizing voiceover ({len(pkg['scenes'])} scenes)...")
    scene_items = []
    for scene in pkg["scenes"]:
        audio_path, duration = synthesize_scene_audio(
            text=scene["narration"],
            out_dir=audio_dir,
            scene_id=scene["id"],
            prefer_offline=demo,
        )
        scene_items.append({
            "scene": scene,
            "audio_path": str(audio_path),
            "duration": duration,
            "narration": scene["narration"],
        })

    long_srt = work_dir / "long.srt"
    build_srt_subtitles(scene_items, long_srt, words_per_chunk=6)

    print("[3/6] Rendering 16:9 Long-form MP4 via FFmpeg...")
    long_mp4 = run_dir / "long_form_16x9.mp4"
    assemble_video(
        scene_items=scene_items,
        srt_path=long_srt,
        out_mp4=long_mp4,
        work_dir=work_dir,
        size=(1920, 1080),
        orientation="landscape",
        use_pexels=not demo,
    )

    print("[4/6] Rendering 9:16 YouTube Short MP4 from hook scenes...")
    short_scenes = [s for s in scene_items if s["scene"].get("is_short_hook")] or scene_items[:2]
    short_srt = work_dir / "short.srt"
    build_srt_subtitles(short_scenes, short_srt, words_per_chunk=4)
    short_mp4 = run_dir / "short_9x16.mp4"
    assemble_video(
        scene_items=short_scenes,
        srt_path=short_srt,
        out_mp4=short_mp4,
        work_dir=work_dir,
        size=(1080, 1920),
        orientation="portrait",
        use_pexels=not demo,
    )

    print("[5/6] Generating 1280x720 high-contrast thumbnail...")
    thumb_png = run_dir / "thumbnail_1280x720.png"
    generate_thumbnail(
        headline=pkg.get("thumbnail_headline", "EXPLAINED"),
        subtext=pkg.get("thumbnail_subtext", "CASE STUDY"),
        out_path=thumb_png,
    )

    muse_long = {"skipped": True}
    muse_short = {"skipped": True}
    yt_long = {"skipped": True}
    yt_short = {"skipped": True}

    if publish and not demo:
        print("[6/6] Syncing to muse.ai & scheduling YouTube publish...")
        muse_long = upload_to_muse(long_mp4, title=pkg["title"], description=pkg["description"])
        muse_short = upload_to_muse(short_mp4, title=f"{pkg['title']} #Shorts", description=pkg["description"])

        yt_long = upload_to_youtube(
            video_path=long_mp4,
            title=pkg["title"],
            description=pkg["description"],
            tags=pkg.get("tags", []),
            thumbnail_path=thumb_png,
            schedule_days_ahead=1,
        )
        yt_short = upload_to_youtube(
            video_path=short_mp4,
            title=f"{pkg['title'][:85]} #Shorts",
            description=pkg["description"],
            tags=pkg.get("tags", []) + ["shorts"],
            thumbnail_path=None,
            schedule_days_ahead=1,
        )
        mark_topic_used(topic)
    else:
        print("[6/6] Publish skipped (pass --publish in production mode to upload to muse.ai & YouTube).")

    result = {
        "run_id": run_id,
        "output_dir": str(run_dir),
        "title": pkg["title"],
        "long_mp4": str(long_mp4),
        "short_mp4": str(short_mp4),
        "thumbnail_png": str(thumb_png),
        "muse_long": muse_long,
        "muse_short": muse_short,
        "yt_long": yt_long,
        "yt_short": yt_short,
    }
    (run_dir / "result.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description="YT-Factory — Automated High-RPM Faceless YouTube Pipeline")
    parser.add_argument("--demo", action="store_true", help="Run offline end-to-end render demo (no API keys needed)")
    parser.add_argument("--scout", action="store_true", help="Scrape fresh viral outlier topics from YouTube")
    parser.add_argument("--topic", type=str, default="", help="Custom topic to produce")
    parser.add_argument("--auto", action="store_true", help="Pick next unused scouted topic, produce, and publish")
    parser.add_argument("--publish", action="store_true", help="Upload to muse.ai and schedule publish to YouTube")
    args = parser.parse_args()

    if args.scout:
        topics = scout_youtube_outliers()
        print(f"Scouted {len(topics)} outlier topics. Top 5:")
        for i, t in enumerate(topics[:5], 1):
            print(f"  {i}. [{t.get('outlier_score')}] {t['topic']}")
        return

    if args.demo:
        res = run_pipeline(
            topic="Why WeWork Burned $47 Billion in 6 Weeks",
            demo=True,
            publish=False,
        )
        print(json.dumps(res, indent=2))
        return

    if args.auto:
        scout_youtube_outliers()
        picked = pick_next_topic()
        res = run_pipeline(
            topic=picked["topic"],
            angle=picked.get("angle", ""),
            demo=False,
            publish=True,
        )
        print(json.dumps(res, indent=2))
        return

    if args.topic:
        res = run_pipeline(topic=args.topic, demo=False, publish=args.publish)
        print(json.dumps(res, indent=2))
        return

    parser.print_help()


if __name__ == "__main__":
    main()
