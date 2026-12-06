import shutil
import subprocess
from pathlib import Path
from typing import Any, Dict, List, Tuple

from visuals import fetch_pexels_video, render_editorial_slide


def _ffmpeg() -> str:
    return shutil.which("ffmpeg") or r"C:\ffmpeg\bin\ffmpeg.exe"


def _escape_sub_path(p: Path) -> str:
    """Escape Windows path for FFmpeg subtitles filter."""
    s = str(p.resolve()).replace("\\", "/")
    return s.replace(":", r"\:")


def _render_scene_clip(
    scene: Dict[str, Any],
    audio_path: Path,
    duration: float,
    work_dir: Path,
    size: Tuple[int, int],
    orientation: str,
    use_pexels: bool = True,
) -> Path:
    w, h = size
    sid = scene["id"]
    clip_out = work_dir / f"clip_{orientation}_{sid:02d}.mp4"
    stock_path = work_dir / f"stock_{orientation}_{sid:02d}.mp4"
    slide_path = work_dir / f"slide_{orientation}_{sid:02d}.png"

    video_source = None
    if use_pexels and scene.get("visual_query"):
        video_source = fetch_pexels_video(scene["visual_query"], stock_path, orientation=orientation)

    if video_source and video_source.exists():
        vf = (
            f"scale={w}:{h}:force_original_aspect_ratio=increase,"
            f"crop={w}:{h},fps=30,format=yuv420p"
        )
        cmd = [
            _ffmpeg(), "-y",
            "-stream_loop", "-1",
            "-i", str(video_source),
            "-i", str(audio_path),
            "-t", f"{duration:.3f}",
            "-vf", vf,
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "22",
            "-c:a", "aac", "-b:a", "192k", "-ar", "44100", "-ac", "2",
            "-shortest",
            str(clip_out),
        ]
    else:
        accents = [(0, 212, 255), (0, 245, 160), (255, 59, 92), (255, 183, 3)]
        accent = accents[(sid - 1) % len(accents)]
        render_editorial_slide(
            label=scene.get("label", f"PART {sid}"),
            callout=scene.get("callout") or scene.get("label", ""),
            out_path=slide_path,
            size=size,
            accent_rgb=accent,
        )
        # Subtle slow zoom (Ken Burns) without heavy CPU overhead
        frames = max(30, int(duration * 30))
        vf = (
            f"scale={int(w * 1.08)}:{int(h * 1.08)},"
            f"zoompan=z='min(zoom+0.0005,1.08)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={frames}:s={w}x{h}:fps=30,"
            f"format=yuv420p"
        )
        cmd = [
            _ffmpeg(), "-y",
            "-loop", "1",
            "-i", str(slide_path),
            "-i", str(audio_path),
            "-t", f"{duration:.3f}",
            "-vf", vf,
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "22",
            "-c:a", "aac", "-b:a", "192k", "-ar", "44100", "-ac", "2",
            "-shortest",
            str(clip_out),
        ]

    subprocess.run(cmd, check=True, capture_output=True, text=True)
    return clip_out


def assemble_video(
    scene_items: List[Dict[str, Any]],
    srt_path: Path,
    out_mp4: Path,
    work_dir: Path,
    size: Tuple[int, int] = (1920, 1080),
    orientation: str = "landscape",
    use_pexels: bool = True,
) -> Path:
    """Render each scene clip, concatenate, and burn in high-contrast subtitles."""
    clips: List[Path] = []
    for item in scene_items:
        clip = _render_scene_clip(
            scene=item["scene"],
            audio_path=Path(item["audio_path"]),
            duration=float(item["duration"]),
            work_dir=work_dir,
            size=size,
            orientation=orientation,
            use_pexels=use_pexels,
        )
        clips.append(clip)

    concat_txt = work_dir / f"concat_{orientation}.txt"
    concat_txt.write_text(
        "\n".join(f"file '{c.resolve().as_posix()}'" for c in clips),
        encoding="utf-8",
    )

    merged_raw = work_dir / f"merged_{orientation}.mp4"
    subprocess.run(
        [
            _ffmpeg(), "-y",
            "-f", "concat", "-safe", "0",
            "-i", str(concat_txt),
            "-c", "copy",
            str(merged_raw),
        ],
        check=True,
        capture_output=True,
        text=True,
    )

    # Burn in clean high-contrast subtitles
    sub_escaped = _escape_sub_path(srt_path)
    margin_v = 60 if orientation == "landscape" else 220
    font_size = 24 if orientation == "landscape" else 18
    style = (
        f"FontName=Segoe UI,FontSize={font_size},Bold=1,"
        f"PrimaryColour=&H00FFFFFF,OutlineColour=&H00000000,"
        f"BorderStyle=1,Outline=2,Shadow=1,Alignment=2,MarginV={margin_v}"
    )

    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        [
            _ffmpeg(), "-y",
            "-i", str(merged_raw),
            "-vf", f"subtitles='{sub_escaped}':force_style='{style}'",
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "21",
            "-c:a", "copy",
            str(out_mp4),
        ],
        check=True,
        capture_output=True,
        text=True,
    )
    return out_mp4
