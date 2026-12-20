#!/usr/bin/env python3
"""Qwen3-TTS voice-over in a few blocks per film (the timbre drifts between separate items, so no line-by-line).

  python3 tools/voice.py <film_dir> <lang>              # job.json + voice/blocks.json, runs qwen-say -> voice/block-N.wav
  python3 tools/voice.py <film_dir> <lang> --job-only   # only write job.json / blocks.json
  python3 tools/voice.py <film_dir> <lang> --only 2     # redo block 2 (a bad take)
  python3 tools/voice.py <film_dir> <lang> --voice Malik

Blocks: consecutive lines, at most about 480 characters (the guard refuses items over 500), split at shot changes,
3 or 4 per film. Each item: "voice": <named voice from ~/.venvs/qwen-tts/voices.json> and "instruct" = only the
emotion (the block's line emotions in order). Default voice: Malik (fr), Jack (en).
~/.venvs/qwen-tts/guard.py queues Qwen runs machine-wide and may refuse with exit 75 (memory, disk...): this script
waits 3 min and retries, up to 20 times. Never set QWEN_FORCE. Log: <film>/voice/qwen-log.txt.
"""
import argparse
import json
import os
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import story  # noqa: E402

QWEN = os.path.expanduser("~/.venvs/qwen-tts/qwen-say")
DEFAULT_VOICE = {"fr": "Malik", "en": "Jack"}
ap = argparse.ArgumentParser()
ap.add_argument("film")
ap.add_argument("lang")
ap.add_argument("--job-only", action="store_true")
ap.add_argument("--only", nargs="*", help="block numbers to redo")
ap.add_argument("--voice")
a = ap.parse_args()

film = os.path.abspath(a.film)
s = story.load(film)
voice = a.voice or DEFAULT_VOICE[a.lang]
voice_dir = os.path.join(film, "voice")
os.makedirs(voice_dir, exist_ok=True)
bl = story.blocks(s["lines"])
items = []
for k, idx in enumerate(bl, 1):
    items.append({"name": f"block-{k}", "voice": voice, "text": " ".join(s["lines"][i]["text"] for i in idx),
                  "instruct": story.block_emotion(s["lines"], idx, a.lang)})
job = {"language": story.LANGS[a.lang], "out_dir": voice_dir, "device": "mps", "items": items}
json.dump(job, open(os.path.join(film, "job.json"), "w"), ensure_ascii=False, indent=1)
json.dump({"voice": voice, "blocks": [[s["lines"][i]["n"] for i in idx] for idx in bl]},
          open(os.path.join(voice_dir, "blocks.json"), "w"), indent=1)
print(f"job.json: {len(items)} blocks ({', '.join(str(len(i['text'])) for i in items)} chars), voice {voice}")
if a.job_only:
    sys.exit(0)
run = job
jp = os.path.join(film, "job.json")
if a.only:
    run = dict(job, items=[i for i in items if i["name"].split("-")[1] in a.only])
    jp = os.path.join(film, "job-redo.json")
    json.dump(run, open(jp, "w"), ensure_ascii=False, indent=1)
t = time.time()
with open(os.path.join(voice_dir, "qwen-log.txt"), "a") as log:
    for attempt in range(1, 21):
        log.write(f"--- {time.strftime('%Y-%m-%d %H:%M:%S')} {len(run['items'])} items, attempt {attempt}\n")
        log.flush()
        r = subprocess.run([QWEN, jp], stdout=log, stderr=subprocess.STDOUT)
        if r.returncode != 75:
            break
        log.write("--- guard refused or stopped the run (exit 75): retry in 3 min\n")
        log.flush()
        time.sleep(180)
    log.write(f"--- wall {time.time() - t:.0f}s exit {r.returncode}\n")
print(f"qwen: {time.time() - t:.0f}s, exit {r.returncode}; next: python3 tools/timing.py {a.film} {a.lang} --fit 69.5")
sys.exit(r.returncode)
