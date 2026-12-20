#!/usr/bin/env python3
"""Join the voice blocks into one track and time every caption word.

  python3 tools/timing.py <film_dir> <lang> --fit 69.5 [--tail 1.0] [--gap 0.4] [--lead 0.4] [--max-tempo 1.08]
  python3 tools/timing.py <film_dir> <lang> --tempo 1.05          # fixed tempo instead of --fit

- reads voice/blocks.json + voice/block-N.wav (tools/voice.py); old films with voice/line-NN.wav still work
- trims the silence around each block, joins blocks with --gap seconds -> <film>/voice/voice.wav (48 kHz)
- --fit: speeds the voice up (atempo, pitch kept) just enough to reach the target, never past --max-tempo (1.08),
  then tries 0.3 s gaps; prints a WARNING if still too long (shorten lines in STORY.md instead)
- whisper.cpp (base, -l <lang>, one word per segment) on each block; the script's words are matched to whisper's
  (difflib) and take their start times; unmatched words are interpolated by length; words go back to their lines
- writes <film>/timing.json (total, lines[n, shot, start, end, text, words[{w,start,end}]]) and
  <film>/voice/asr-lines.txt (what whisper heard per block: a block that says something else is a bad take)
"""
import argparse
import difflib
import json
import os
import re
import subprocess
import sys
import tempfile
import unicodedata

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import story  # noqa: E402

WHISPER = "/opt/homebrew/bin/whisper-cli"
MODEL = os.path.expanduser("~/.cache/whisper-cpp/ggml-base.bin")

ap = argparse.ArgumentParser()
ap.add_argument("film")
ap.add_argument("lang")
ap.add_argument("--gap", type=float, default=0.4, help="silence between blocks")
ap.add_argument("--lead", type=float, default=0.4)
ap.add_argument("--tail", type=float, default=1.0)
ap.add_argument("--tempo", type=float, default=1.0)
ap.add_argument("--fit", type=float, help="target total in s (e.g. 69.5)")
ap.add_argument("--max-tempo", type=float, default=1.08)
a = ap.parse_args()
film = os.path.abspath(a.film)
s = story.load(film)
vdir = os.path.join(film, "voice")
tmp = tempfile.mkdtemp()
by_n = {l["n"]: i for i, l in enumerate(s["lines"])}

# units: blocks (new) or single lines (old films)
bj = os.path.join(vdir, "blocks.json")
if os.path.exists(bj):
    units = [(os.path.join(vdir, f"block-{k}.wav"), [by_n[n] for n in ns])
             for k, ns in enumerate(json.load(open(bj))["blocks"], 1)]
else:
    units = [(os.path.join(vdir, f"line-{l['n']}.wav"), [i]) for i, l in enumerate(s["lines"])]
for src, _ in units:
    if not os.path.exists(src):
        sys.exit(f"missing {src}: run tools/voice.py first")


def sh(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        sys.exit(f"failed: {' '.join(cmd)}\n{r.stderr[-1500:]}")
    return r.stdout


def dur(p):
    return float(sh(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", p]).strip())


def norm(w):
    w = unicodedata.normalize("NFKD", w.lower())
    w = "".join(c for c in w if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9']", "", w.replace("’", "'"))


def whisper_words(wav16):
    base = os.path.join(tmp, "w")
    subprocess.run([WHISPER, "-m", MODEL, "-l", a.lang, "-ml", "1", "-sow", "-oj", "-of", base, "-np", "-f", wav16],
                   capture_output=True, text=True)
    try:
        j = json.load(open(base + ".json", encoding="utf-8", errors="replace"))
    except Exception:
        return []
    out = []
    for seg in j.get("transcription", []):
        t = seg["text"].strip()
        if t and norm(t):
            out.append({"w": t, "start": seg["offsets"]["from"] / 1000, "end": seg["offsets"]["to"] / 1000})
    return out


TRIM = ("silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.05,areverse,"
        "silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.12,areverse,"
        "afade=t=in:d=0.01,aresample=48000")

if a.fit:
    speech = 0.0
    for k, (src, _) in enumerate(units):
        pre = os.path.join(tmp, f"pre{k:02d}.wav")
        sh(["ffmpeg", "-v", "error", "-y", "-i", src, "-af", TRIM, "-ac", "1", pre])
        speech += dur(pre)
    fixed = lambda g: a.lead + a.tail + g * (len(units) - 1)
    natural = speech + fixed(a.gap)
    a.tempo = min(a.max_tempo, max(1.0, speech / max(1.0, a.fit - fixed(a.gap))))
    if speech / a.tempo + fixed(a.gap) > a.fit and a.gap > 0.3:
        a.gap = 0.3
        a.tempo = min(a.max_tempo, max(1.0, speech / max(1.0, a.fit - fixed(a.gap))))
    est = speech / a.tempo + fixed(a.gap)
    print(f"fit: natural {natural:.1f}s -> tempo {a.tempo:.3f}, gap {a.gap}, about {est:.1f}s"
          + ("  WARNING: still over target, shorten lines in STORY.md" if est > a.fit + 0.3 else ""))


def silence(sec, name):
    p = os.path.join(tmp, name)
    sh(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "anullsrc=r=48000:cl=mono", "-t", f"{sec}", p])
    return p


parts, lines_out, asr_txt, t = [silence(a.lead, "lead.wav")], [None] * len(s["lines"]), [], a.lead
gap = silence(a.gap, "gap.wav")
for k, (src, idx) in enumerate(units):
    trimmed = os.path.join(tmp, f"t{k:02d}.wav")
    sh(["ffmpeg", "-v", "error", "-y", "-i", src, "-af", TRIM + (f",atempo={a.tempo:.4f}" if a.tempo != 1.0 else ""),
        "-ac", "1", "-c:a", "pcm_s16le", trimmed])
    d = dur(trimmed)
    w16 = os.path.join(tmp, f"w{k:02d}.wav")
    sh(["ffmpeg", "-v", "error", "-y", "-i", trimmed, "-ar", "16000", "-ac", "1", "-c:a", "pcm_s16le", w16])
    heard = whisper_words(w16)
    text = " ".join(s["lines"][i]["text"] for i in idx)
    asr_txt.append(f"block {k + 1} (lines {', '.join(s['lines'][i]['n'] for i in idx)}): {' '.join(h['w'] for h in heard)}\n"
                   f"    script: {text}")
    sw, owner = [], []
    for i in idx:
        for w in story.words(s["lines"][i]["text"]):
            sw.append(w)
            owner.append(i)
    starts = [None] * len(sw)
    sm = difflib.SequenceMatcher(a=[norm(w) for w in sw], b=[norm(h["w"]) for h in heard], autojunk=False)
    for blk in sm.get_matching_blocks():
        for m in range(blk.size):
            starts[blk.a + m] = heard[blk.b + m]["start"]
    if starts and starts[0] is None:
        starts[0] = heard[0]["start"] if heard else 0.0
    lens = [max(1, len(w)) for w in sw]
    m = 1
    while m < len(sw):  # monotonic, gaps interpolated by word length
        if starts[m] is not None and starts[m] >= starts[m - 1]:
            m += 1
            continue
        j = m
        while j < len(sw) and (starts[j] is None or starts[j] < starts[m - 1]):
            j += 1
        t0, t1 = starts[m - 1], (starts[j] if j < len(sw) else d)
        tot, acc = sum(lens[m - 1:j]), 0
        for q in range(m, j):
            acc += lens[q - 1]
            starts[q] = t0 + (t1 - t0) * acc / tot
        m = j
    for i in idx:
        ws = [q for q in range(len(sw)) if owner[q] == i]
        words = []
        for q in ws:
            st = min(max(0.0, starts[q]), d)
            en = min(starts[q + 1], d) if q + 1 < len(sw) else d
            words.append({"w": sw[q], "start": round(t + st, 3), "end": round(t + en, 3)})
        lines_out[i] = {"n": s["lines"][i]["n"], "shot": s["lines"][i]["shot"], "text": s["lines"][i]["text"],
                        "start": words[0]["start"], "end": words[-1]["end"], "words": words}
    parts.append(trimmed)
    t += d
    if k < len(units) - 1:
        parts.append(gap)
        t += a.gap
parts.append(silence(a.tail, "tail.wav"))
lst = os.path.join(tmp, "list.txt")
open(lst, "w").write("".join(f"file '{p}'\n" for p in parts))
out = os.path.join(vdir, "voice.wav")
sh(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c:a", "pcm_s16le", "-ar", "48000", out])
total = dur(out)
json.dump({"lang": a.lang, "total": round(total, 3), "gap": a.gap, "tempo": round(a.tempo, 4), "lines": lines_out},
          open(os.path.join(film, "timing.json"), "w"), ensure_ascii=False, indent=1)
open(os.path.join(vdir, "asr-lines.txt"), "w").write("\n".join(asr_txt) + "\n")
print(f"voice.wav {total:.2f}s, {len(units)} blocks, {len(lines_out)} lines -> timing.json; ASR per block in voice/asr-lines.txt")
