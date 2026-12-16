"""Ssenariydagi har bir gapni egasining ovozida (Chatterbox Uzbek) alohida WAV qiladi.

Ishga tushirish (chatterbox-uz venv bilan):
  D:\\ai\\chatterbox-uz\\.venv\\Scripts\\python.exe ovoz_batch.py
Natija: video/ovoz/<video>_<raqam>.wav
"""
import json
import os
import sys
import time
import warnings

warnings.filterwarnings("ignore")
HERE = os.path.dirname(os.path.abspath(__file__))
ENGINE_DIR = r"D:\ai\chatterbox-uz"
VOICE = r"D:\ai\myvoice\namuna_toza.wav"
OUT = os.path.join(HERE, "ovoz")

os.chdir(ENGINE_DIR)
sys.path.insert(0, ENGINE_DIR)

import soundfile as sf  # noqa: E402
import torch  # noqa: E402
from inference_uz import load_engine  # noqa: E402
from uz_tts import synthesize  # noqa: E402


def main():
    os.makedirs(OUT, exist_ok=True)
    script = json.load(open(os.path.join(HERE, "ssenariy.json"), encoding="utf-8"))
    only = sys.argv[1:]  # ixtiyoriy: faqat shu videolar
    device = "cuda" if torch.cuda.is_available() else "cpu"
    print(f"Model yuklanmoqda ({device})...", flush=True)
    engine = load_engine("pretrained_models", "uzbek_chatterbox/t3_finetuned_merged.safetensors", device)
    for video, lines in script.items():
        if only and video not in only:
            continue
        for i, text in enumerate(lines, 1):
            path = os.path.join(OUT, f"{video}_{i:02d}.wav")
            if os.path.exists(path):
                continue
            t0 = time.time()
            audio, sr, _ = synthesize(engine, text, VOICE, exaggeration=0.5, seed=42)
            sf.write(path, audio, sr)
            print(f"{video}_{i:02d}: {len(audio) / sr:.1f} s, {time.time() - t0:.0f} s ketdi", flush=True)
    print("TAYYOR", flush=True)


if __name__ == "__main__":
    main()
