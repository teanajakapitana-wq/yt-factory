import asyncio
import importlib.util
import math
import shutil
import struct
import subprocess
import sys
import wave
from pathlib import Path
from typing import Dict, List, Tuple

import requests

from config import DEFAULT_VOICE_EDGE, ELEVENLABS_API_KEY, ELEVENLABS_VOICE_ID


def _probe_duration(audio_path: Path) -> float:
    """Get audio duration in seconds via ffprobe."""
    ffprobe = shutil.which("ffprobe") or r"C:\ffmpeg\bin\ffprobe.exe"
    cmd = [
        ffprobe,
        "-v", "error",
        "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1",
        str(audio_path),
    ]
    out = subprocess.check_output(cmd, text=True).strip()
    return max(1.0, float(out))


def _tts_elevenlabs(text: str, out_path: Path) -> Path:
    url = f"https://api.elevenlabs.io/v1/text-to-speech/{ELEVENLABS_VOICE_ID}"
    headers = {
        "xi-api-key": ELEVENLABS_API_KEY,
        "Content-Type": "application/json",
        "Accept": "audio/mpeg",
    }
    payload = {
        "text": text,
        "model_id": "eleven_multilingual_v2",
        "voice_settings": {"stability": 0.45, "similarity_boost": 0.75},
    }
    r = requests.post(url, json=payload, headers=headers, timeout=60)
    r.raise_for_status()
    out_path.write_bytes(r.content)
    return out_path


async def _tts_edge_async(text: str, out_path: Path) -> Path:
    import edge_tts

    communicate = edge_tts.Communicate(text, voice=DEFAULT_VOICE_EDGE, rate="+4%")
    await communicate.save(str(out_path))
    return out_path


def _tts_windows_sapi(text: str, out_wav: Path) -> Path:
    """Zero-dependency offline Windows SAPI speech synthesizer."""
    safe_text = text.replace("'", "''").replace("\n", " ")
    safe_out = str(out_wav).replace("'", "''")
    ps = (
        "Add-Type -AssemblyName System.Speech; "
        "$s = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
        "$s.Rate = 1; "
        "$en = $s.GetInstalledVoices() | Where-Object { $_.VoiceInfo.Culture.Name -like 'en-*' } | Select-Object -First 1; "
        "if ($en) { $s.SelectVoice($en.VoiceInfo.Name) }; "
        f"$s.SetOutputToWaveFile('{safe_out}'); "
        f"$s.Speak('{safe_text}'); "
        "$s.Dispose();"
    )
    subprocess.run(
        ["powershell", "-NoProfile", "-Command", ps],
        check=True,
        capture_output=True,
        text=True,
    )
    return out_wav


def _tts_timed_placeholder_wav(text: str, out_wav: Path) -> Path:
    """Generate a clean, low-volume ambient WAV matching natural English speaking duration."""
    words = max(4, len(text.split()))
    duration = max(2.5, round(words / 2.6, 2))
    sample_rate = 22050
    n_samples = int(sample_rate * duration)
    with wave.open(str(out_wav), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        # Very soft 110Hz documentary ambient hum so audio stream is valid & audible
        frames = bytearray()
        for i in range(n_samples):
            val = int(400 * math.sin(2.0 * math.pi * 110.0 * (i / sample_rate)))
            frames += struct.pack("<h", val)
        wf.writeframes(bytes(frames))
    return out_wav


def synthesize_scene_audio(text: str, out_dir: Path, scene_id: int, prefer_offline: bool = False) -> Tuple[Path, float]:
    """Synthesize narration for one scene and return (audio_path, duration_seconds)."""
    out_dir.mkdir(parents=True, exist_ok=True)
    mp3_path = out_dir / f"scene_{scene_id:02d}.mp3"
    wav_path = out_dir / f"scene_{scene_id:02d}.wav"

    if not prefer_offline and ELEVENLABS_API_KEY:
        try:
            _tts_elevenlabs(text, mp3_path)
            if mp3_path.exists() and mp3_path.stat().st_size > 1000:
                return mp3_path, _probe_duration(mp3_path)
        except Exception:
            pass

    if not prefer_offline and importlib.util.find_spec("edge_tts"):
        try:
            asyncio.run(_tts_edge_async(text, mp3_path))
            if mp3_path.exists() and mp3_path.stat().st_size > 1000:
                return mp3_path, _probe_duration(mp3_path)
        except Exception:
            pass

    if sys.platform == "win32":
        try:
            _tts_windows_sapi(text, wav_path)
            if wav_path.exists() and wav_path.stat().st_size > 1000:
                return wav_path, _probe_duration(wav_path)
        except Exception:
            pass

    _tts_timed_placeholder_wav(text, wav_path)
    return wav_path, _probe_duration(wav_path)


def _fmt_srt_time(seconds: float) -> str:
    ms = int(round(seconds * 1000))
    h, ms = divmod(ms, 3_600_000)
    m, ms = divmod(ms, 60_000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def build_srt_subtitles(scene_timings: List[Dict], srt_path: Path, words_per_chunk: int = 6) -> Path:
    """Create punchy chunked SRT captions aligned to each scene's real audio duration."""
    lines: List[str] = []
    idx = 1
    cursor = 0.0

    for item in scene_timings:
        dur = float(item["duration"])
        words = item["narration"].split()
        if not words:
            cursor += dur
            continue

        chunks = [
            " ".join(words[i : i + words_per_chunk])
            for i in range(0, len(words), words_per_chunk)
        ]
        step = dur / len(chunks)
        for c_idx, chunk in enumerate(chunks):
            start = cursor + c_idx * step
            end = cursor + (c_idx + 1) * step - 0.04
            if end <= start:
                end = start + 0.2
            lines.append(f"{idx}\n{_fmt_srt_time(start)} --> {_fmt_srt_time(end)}\n{chunk}\n")
            idx += 1
        cursor += dur

    srt_path.write_text("\n".join(lines), encoding="utf-8")
    return srt_path
