#!/usr/bin/env python3
"""FLUX.1-schnell stills for every shot of a film (local mflux, 4-bit, no download).

  python3 tools/images.py <film_dir>                      # all missing shots -> <film>/stills/<shot>.png
  python3 tools/images.py <film_dir> --only s03 s07       # (re)generate these shots
  python3 tools/images.py <film_dir> --only s03 --seed 3031   # new seed for a rejected still (write it back in STORY.md)
  python3 tools/images.py <film_dir> --from ../lift-fr    # copy stills of a sister film (same shots), generate the rest

Prompt = shot prompt + ", " + tools/style.txt. One image at a time (one GPU): never run while Qwen runs.
Times go to <film>/stills/flux-log.txt.
"""
import argparse
import os
import shutil
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import story  # noqa: E402

MFLUX = os.path.expanduser("~/.venvs/mflux/bin/mflux-generate")
MODEL = "dhairyashil/FLUX.1-schnell-mflux-4bit"
W, H = 576, 1024  # 9:16-ish; render.py crops to 9:16 and upscales (lanczos + light sharpen)

ap = argparse.ArgumentParser()
ap.add_argument("film")
ap.add_argument("--only", nargs="*")
ap.add_argument("--seed", type=int, help="override the seed (with --only and one shot)")
ap.add_argument("--from", dest="src", help="sister film dir whose stills/<shot>.png are copied when present")
ap.add_argument("--steps", type=int, default=4)
a = ap.parse_args()

s = story.load(a.film)
style = open(os.path.join(story.HERE, "style.txt"), encoding="utf-8").read().strip()
out = os.path.join(a.film, "stills")
os.makedirs(out, exist_ok=True)
used = []
for l in s["lines"]:
    if l["shot"] not in used:
        used.append(l["shot"])
todo = a.only or used
log = open(os.path.join(out, "flux-log.txt"), "a")
env = dict(os.environ, HF_HOME=os.path.expanduser("~/.venvs/mflux/hf"), HF_HUB_OFFLINE="1")
for sid in todo:
    if sid not in s["shots"]:
        sys.exit(f"shot {sid} used in Lines but missing from the Shots table")
    dst = os.path.join(out, sid + ".png")
    if a.src and not a.only:
        src = os.path.join(a.src, "stills", sid + ".png")
        if os.path.exists(src) and not os.path.exists(dst):
            shutil.copy2(src, dst)
            print(f"{sid}: copied from {src}")
            continue
    if os.path.exists(dst) and not a.only:
        continue
    shot = s["shots"][sid]
    seed = a.seed if (a.seed and a.only and len(a.only) == 1) else shot["seed"]
    prompt = f'{shot["prompt"]}, {style}'
    if os.path.exists(dst):  # mflux never overwrites (it writes <shot>_1.png): keep the old take in stills/rejected/
        os.makedirs(os.path.join(out, "rejected"), exist_ok=True)
        os.replace(dst, os.path.join(out, "rejected", f"{sid}-{time.strftime('%H%M%S')}.png"))
    story.wait_gpu()
    t = time.time()
    cmd = [MFLUX, "--model", MODEL, "--base-model", "schnell", "--steps", str(a.steps),
           "--width", str(W), "--height", str(H), "--seed", str(seed), "--prompt", prompt, "--output", dst]
    for attempt in (1, 2):  # an mflux run once hung for 2 h under memory pressure: time out and retry once
        try:
            r = subprocess.run(cmd, env=env, capture_output=True, text=True, timeout=1200)
            break
        except subprocess.TimeoutExpired:
            print(f"{sid}: mflux timed out after 1200 s (attempt {attempt})", flush=True)
            r = subprocess.CompletedProcess(cmd, 1, "", "timeout")
    dt = time.time() - t
    if r.returncode != 0 or not os.path.exists(dst):
        print(r.stdout[-2000:], r.stderr[-2000:])
        sys.exit(f"{sid}: mflux failed")
    msg = f"{time.strftime('%H:%M:%S')} {sid} seed {seed}: {dt:.0f}s"
    print(msg, flush=True)
    log.write(msg + "\n")
    log.flush()
print("done. Look at every still (text, hands, faces) before rendering.")
