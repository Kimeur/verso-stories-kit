"""Generate speech with Qwen3-TTS VoiceDesign on Apple Silicon.

Usage: python gen.py job.json
job.json: {"language": "French", "out_dir": "out", "device": "mps",
           "items": [{"name": "full", "text": "...", "instruct": "..."}]}
Named voices (voices.json): {"out_dir": "out", "items": [{"name": "l1", "voice": "Malik", "text": "...",
           "instruct": "<emotion only>"}]}  ("voice" may also sit on the job; "language" then comes from the voice)
"""
import json
import os
import sys
import time

import guard  # limits that keep this Mac alive: must run before torch is imported

guard.enter([i["text"] for i in json.load(open(sys.argv[1], encoding="utf-8"))["items"]])

import numpy as np
import soundfile as sf
import torch
from qwen_tts import Qwen3TTSModel

job = json.load(open(sys.argv[1]))
# named voices: an item's "voice" (or the job's) is a name in voices.json beside this file; its description goes in
# front of the item's "instruct" (then only the emotion). The job's language defaults to the voice's.
VOICES = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "voices.json"), encoding="utf-8"))
LANGS = {"zh": "Chinese", "en": "English", "ja": "Japanese", "ko": "Korean", "de": "German", "fr": "French",
         "ru": "Russian", "pt": "Portuguese", "es": "Spanish", "it": "Italian"}
for item in job["items"]:
    who = item.get("voice") or job.get("voice")
    if who:
        if who not in VOICES:
            sys.exit(f"unknown voice {who!r} (one of {', '.join(VOICES)})")
        item["instruct"] = (VOICES[who]["design"] + " " + item.get("instruct", "")).strip()
        item.setdefault("language", LANGS[VOICES[who]["lang"]])
        if "seed" in VOICES[who]:
            item.setdefault("seed", VOICES[who]["seed"])   # the take the user picked for this voice
device = job.get("device", "mps")
dtype = torch.float32

torch.set_num_threads(4)
t0 = time.time()
model = Qwen3TTSModel.from_pretrained(
    "Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign",
    device_map=device,
    dtype=dtype,
)
print(f"loaded on {device} in {time.time() - t0:.1f}s", flush=True)

os.makedirs(job["out_dir"], exist_ok=True)
for item in job["items"]:
    t = time.time()
    if "seed" in item:
        torch.manual_seed(item["seed"])
    wavs, sr = model.generate_voice_design(
        text=item["text"],
        language=item.get("language") or job["language"],
        instruct=item["instruct"],
    )
    wav = np.asarray(wavs[0], dtype=np.float32)
    path = os.path.join(job["out_dir"], item["name"] + ".wav")
    sf.write(path, wav, sr)
    guard.after_item()
    dur = len(wav) / sr
    print(
        f"{item['name']}: {dur:.1f}s audio, {time.time() - t:.1f}s gen, "
        f"peak {np.abs(wav).max():.3f}, rms {np.sqrt((wav ** 2).mean()):.4f} -> {path}",
        flush=True,
    )
