#!/usr/bin/env python3
"""Open-source offline TTS using Kokoro-82M ONNX (Apache 2.0, CPU-fast)."""
import argparse
import os
import pathlib
import subprocess
import sys
import urllib.request
import numpy as np
import soundfile as sf

MODEL_URL = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/kokoro-v1.0.onnx"
VOICES_URL = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/voices-v1.0.bin"


def ensure_models(model_dir: pathlib.Path):
    model_dir.mkdir(parents=True, exist_ok=True)
    m = model_dir / "kokoro-v1.0.onnx"
    v = model_dir / "voices-v1.0.bin"
    for url, dest in [(MODEL_URL, m), (VOICES_URL, v)]:
        if not dest.exists():
            print(f"[downloading] {url} -> {dest}")
            urllib.request.urlretrieve(url, dest)
    return str(m), str(v)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("project")
    ap.add_argument("--voice", default="am_adam", help="Narrator voice (e.g., am_adam, bm_george, af_heart)")
    ap.add_argument("--speed", type=float, default=1.05)
    a = ap.parse_args()

    from kokoro_onnx import Kokoro
    proj = pathlib.Path(a.project).resolve()
    (proj / "build").mkdir(parents=True, exist_ok=True)
    lines = [
        l.strip()
        for l in (proj / "script.txt").read_text(encoding="utf-8-sig").splitlines()
        if l.strip() and not l.strip().startswith("#")
    ]
    model_path, voices_path = ensure_models(pathlib.Path.home() / "models" / "kokoro")
    kokoro = Kokoro(model_path, voices_path)

    chunks = []
    sr = 24000
    gap = np.zeros(int(sr * 0.16), dtype=np.float32)
    for ln in lines:
        samples, sr = kokoro.create(ln, voice=a.voice, speed=a.speed, lang="en-us")
        chunks.append(samples)
        chunks.append(gap)

    raw_wav = proj / "build" / "kokoro_raw.wav"
    sf.write(str(raw_wav), np.concatenate(chunks), sr)

    voice_in = pathlib.Path(__file__).with_name("voice_in.py")
    subprocess.run([sys.executable, str(voice_in), str(raw_wav), str(proj)], check=True)
    raw_wav.unlink(missing_ok=True)


if __name__ == "__main__":
    main()