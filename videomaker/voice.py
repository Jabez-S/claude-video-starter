"""Step 3: the narration, one wav per scene, with Kokoro (a free local text-to-speech model).

Kokoro is optional. Without it (or without its model files) the video is made silent, and each
scene lasts as long as its narration would take to read (~2.7 words a second), so you can add a
voice-over in any editor later.
"""
from __future__ import annotations

import json
import os
import wave
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MODEL_DIR = Path(os.getenv("KOKORO_DIR", ROOT / "models"))
VOICE = os.getenv("KOKORO_VOICE", "am_michael")
SPEED = float(os.getenv("KOKORO_SPEED", "1.05"))
LANG = os.getenv("KOKORO_LANG", "en-us")
PAUSE_S = 0.35            # breath after each scene


def load_tts():
    """A Kokoro instance, or None when kokoro-onnx or its model files are missing."""
    model, voices = MODEL_DIR / "kokoro-v1.0.onnx", MODEL_DIR / "voices-v1.0.bin"
    if not (model.exists() and voices.exists()):
        return None
    try:
        from kokoro_onnx import Kokoro
    except ImportError:
        return None
    return Kokoro(str(model), str(voices))


def estimate_seconds(text: str) -> float:
    return max(2.5, len(text.split()) / 2.7 + 0.6)


def write_wav(path: Path, samples, rate: int) -> None:
    import numpy as np   # installed with kokoro-onnx
    pcm = (np.clip(samples, -1.0, 1.0) * 32767).astype("<i2").tobytes()
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(pcm)


def make_audio(board: dict, folder: Path) -> dict:
    out = folder / "audio"
    out.mkdir(parents=True, exist_ok=True)
    tts = load_tts()
    if tts is None:
        print("   no Kokoro voice found: making a silent video (see README, 'Voice')")
    durations, rate = [], 0
    for s in board["scenes"]:
        if tts is None:
            durations.append(round(estimate_seconds(s["narration"]), 3))
            continue
        samples, rate = tts.create(s["narration"], voice=VOICE, speed=SPEED, lang=LANG)
        write_wav(out / f"{s['beat']:03d}.wav", samples, rate)
        durations.append(round(len(samples) / rate + PAUSE_S, 3))
        print(f"   scene {s['beat']}: {durations[-1]:.1f}s")
    info = {"voiced": tts is not None, "sample_rate": rate, "durations": durations}
    (out / "durations.json").write_text(json.dumps(info, indent=2), encoding="utf-8")
    return info
