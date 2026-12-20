"""Read a story-flux STORY.md.

Sections the tools use (headings in French or English, matched by keyword):
  ## Voice | ## Voix            one paragraph: the voice description, in the spoken language
  ## Lines | ## Lignes          table: | # | shot/plan | emotion/émotion | text/texte |
  ## Shots | ## Plans           table: | shot/plan | seed/graine | prompt |
Optional line in the Voice section:  `lang: fr` (else pass the language on the command line).
"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
LANGS = {"fr": "French", "en": "English", "es": "Spanish", "de": "German", "it": "Italian",
         "pt": "Portuguese", "ru": "Russian", "ja": "Japanese", "ko": "Korean", "zh": "Chinese"}


def _sections(md):
    out, cur = {}, None
    for line in md.splitlines():
        m = re.match(r"^##\s+(.*)$", line)
        if m:
            cur = m.group(1).strip().lower()
            out[cur] = []
        elif cur is not None:
            out[cur].append(line)
    return out


def _find(secs, *keys):
    for name, body in secs.items():
        if any(k in name for k in keys):
            return body
    return None


def _table(lines):
    rows = []
    for l in lines:
        l = l.strip()
        if not l.startswith("|"):
            continue
        cells = [c.strip() for c in l.strip("|").split("|")]
        if all(re.fullmatch(r":?-+:?", c) for c in cells if c):
            continue
        rows.append(cells)
    return rows[1:] if rows else []  # drop header


def load(film_dir):
    md = open(os.path.join(film_dir, "STORY.md"), encoding="utf-8").read()
    secs = _sections(md)
    voice_body = _find(secs, "voice", "voix") or []
    voice = " ".join(l.strip() for l in voice_body if l.strip() and not l.strip().startswith("lang:")).strip()
    lang = None
    for l in voice_body:
        m = re.match(r"\s*lang:\s*(\w+)", l)
        if m:
            lang = m.group(1)
    lines = []
    for r in _table(_find(secs, "lines", "lignes") or []):
        if len(r) < 4:
            continue
        lines.append({"n": r[0], "shot": r[1], "emotion": r[2], "text": r[3]})
    shots = {}
    for r in _table(_find(secs, "shots", "plans") or []):
        if len(r) < 3:
            continue
        shots[r[0]] = {"id": r[0], "seed": int(r[1]), "prompt": r[2]}
    if not voice or not lines:
        sys.exit(f"STORY.md in {film_dir}: need a Voice/Voix paragraph and a Lines/Lignes table")
    return {"voice": voice, "lang": lang, "lines": lines, "shots": shots}


def words(text):
    """Caption words of a line: split on spaces, keep punctuation attached (French « x » and x ? stay one word)."""
    raw = [w for w in text.replace(" ", " ").replace(" ", " ").split(" ") if w]
    out = []
    pending = ""
    for w in raw:
        if re.fullmatch(r"[«“(\[]+", w):
            pending += w + " "
        elif re.fullmatch(r"[»”)\]?!:;.,…]+", w) and out:
            out[-1] += " " + w
        else:
            out.append(pending + w)
            pending = ""
    return out


def wait_gpu(poll=15, max_wait=None):
    """Wait while another FLUX (mflux) or Qwen-TTS job holds the Apple GPU (one GPU job at a time on this Mac).
    Gives up after STORY_FLUX_MAX_WAIT seconds (default 600) and runs alongside: other sessions' loops leave no gap.
    Our own jobs never overlap anyway (make-media.sh runs them one after another)."""
    if max_wait is None:
        max_wait = int(os.environ.get("STORY_FLUX_MAX_WAIT", "600"))
    import subprocess as sp
    import time as tm
    pat = r"bin/mflux-generate|qwen-tts/gen\.py|qwen-tts/venv/bin/python"
    waited = 0
    while True:
        r = sp.run(["pgrep", "-f", pat], capture_output=True, text=True)
        pids = [p for p in r.stdout.split() if p.strip()]
        if not pids:
            if waited:
                print(f"GPU free after {waited}s wait", flush=True)
            return waited
        if waited % 300 == 0:
            print(f"GPU busy (pids {' '.join(pids)}), waiting...", flush=True)
        if waited >= max_wait:
            print(f"GPU still busy after {waited}s: running alongside (slower)", flush=True)
            return waited
        tm.sleep(poll)
        waited += poll


def blocks(lines, max_chars=480, n_min=3):
    """Group lines into voice blocks (Qwen keeps the timbre inside one item, it drifts between items).
    Blocks break at a shot change once they reach about total/N characters, and never exceed max_chars
    (the guard refuses items over 500). Returns a list of lists of line indexes."""
    import math
    lens = [len(l["text"]) + 1 for l in lines]
    total = sum(lens)
    n = max(n_min, math.ceil(total / max_chars))
    target = total / n
    out, cur, size = [], [], 0
    for i, l in enumerate(lines):
        shot_change = cur and lines[cur[-1]]["shot"] != l["shot"]
        if cur and (size + lens[i] > max_chars or (shot_change and size >= 0.8 * target and len(out) < n - 1)):
            out.append(cur)
            cur, size = [], 0
        cur.append(i)
        size += lens[i]
    if cur:
        out.append(cur)
    return out


def block_emotion(lines, idx, lang):
    """One emotion description for a block: the lines' emotions in order, without repeats."""
    seen, parts = set(), []
    for i in idx:
        e = lines[i]["emotion"].strip().rstrip(".")
        if e not in seen:
            seen.add(e)
            parts.append(e)
    if len(parts) == 1:
        return parts[0] + "."
    first, rest = ("D'abord ", " Puis ") if lang == "fr" else ("First ", " Then ")
    return first + parts[0][0].lower() + parts[0][1:] + "." + "".join(f"{rest}{p[0].lower() + p[1:]}." for p in parts[1:])
