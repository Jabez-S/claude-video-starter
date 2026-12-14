"""Step 5: frames + narration -> video.mp4 with ffmpeg.

Each frame becomes a clip with a slow zoom (in on odd scenes, out on even ones), as long as its
narration. Each scene's audio is padded to exactly its clip length, so voice and picture stay in
sync to the frame. The last scene holds a little longer for the outro.
"""
from __future__ import annotations

import json
import math
import shutil
import subprocess
import wave
from pathlib import Path

from .formats import FORMATS, FPS

ZOOM = 0.06          # 6% zoom over a scene; the safe areas leave room for the crop
OUTRO_HOLD_S = 1.5


def ffmpeg(*args: str) -> None:
    exe = shutil.which("ffmpeg")
    if not exe:
        raise RuntimeError("ffmpeg not found on PATH (https://ffmpeg.org/download.html)")
    run = subprocess.run([exe, "-y", "-hide_banner", "-loglevel", "error", *args],
                         capture_output=True, text=True)
    if run.returncode:
        raise RuntimeError(f"ffmpeg failed: {run.stderr.strip()[-800:]}")


def scene_clip(png: Path, frames: int, size: tuple, zoom_in: bool, out: Path) -> None:
    w, h = size
    z = f"1+{ZOOM}*on/{frames}" if zoom_in else f"{1 + ZOOM}-{ZOOM}*on/{frames}"
    vf = (f"scale={w * 2}:{h * 2},"     # zoom on a 2x image: smoother motion
          f"zoompan=z='{z}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={frames}:s={w}x{h}:fps={FPS},"
          "format=yuv420p")
    ffmpeg("-i", str(png), "-vf", vf, "-frames:v", str(frames), "-c:v", "libx264",
           "-preset", "veryfast", "-crf", "20", "-r", str(FPS), str(out))


def narration_wav(folder: Path, board: dict, frame_counts: list[int], rate: int, out: Path) -> None:
    """All scene wavs in a row, each padded with silence to its clip's exact length."""
    with wave.open(str(out), "wb") as dst:
        dst.setnchannels(1)
        dst.setsampwidth(2)
        dst.setframerate(rate)
        for scene, frames in zip(board["scenes"], frame_counts):
            want = round(frames * rate / FPS)
            src_path = folder / "audio" / f"{scene['beat']:03d}.wav"
            data = b""
            if src_path.exists():
                with wave.open(str(src_path), "rb") as src:
                    data = src.readframes(src.getnframes())[: want * 2]
            dst.writeframes(data + b"\0\0" * (want - len(data) // 2))


def make_video(board: dict, fmt: str, folder: Path) -> Path:
    size = FORMATS[fmt]["size"]
    info = json.loads((folder / "audio" / "durations.json").read_text(encoding="utf-8"))
    durations = list(info["durations"])
    if len(durations) != len(board["scenes"]):
        raise RuntimeError("audio and storyboard differ: run again with --from audio")
    durations[-1] += OUTRO_HOLD_S
    clips = folder / "clips"
    clips.mkdir(exist_ok=True)
    counts = []
    for i, (scene, dur) in enumerate(zip(board["scenes"], durations)):
        frames = max(1, math.ceil(dur * FPS))
        counts.append(frames)
        png = folder / "frames" / f"{scene['beat']:03d}.png"
        scene_clip(png, frames, size, i % 2 == 0, clips / f"{scene['beat']:03d}.mp4")
        print(f"   clip {scene['beat']}/{len(board['scenes'])}: {frames / FPS:.1f}s")

    listing = clips / "list.txt"
    listing.write_text("".join(f"file '{s['beat']:03d}.mp4'\n" for s in board["scenes"]), encoding="utf-8")
    silent = clips / "silent.mp4"
    ffmpeg("-f", "concat", "-safe", "0", "-i", str(listing), "-c", "copy", str(silent))

    final = folder / "video.mp4"
    if info.get("voiced"):
        voice = folder / "audio" / "narration.wav"
        narration_wav(folder, board, counts, int(info["sample_rate"]), voice)
        ffmpeg("-i", str(silent), "-i", str(voice), "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
               "-shortest", "-movflags", "+faststart", str(final))
    else:
        ffmpeg("-i", str(silent), "-c", "copy", "-movflags", "+faststart", str(final))
    print(f"   {sum(counts) / FPS:.1f}s video: {final}")
    return final
