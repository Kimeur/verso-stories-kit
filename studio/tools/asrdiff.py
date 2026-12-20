#!/usr/bin/env python3
"""Compare whisper's transcript of the final audio (<film>/asr-final.txt) with the script (STORY.md), word by word.
  python3 tools/asrdiff.py <film_dir>
Prints the match rate and every differing span. Number words vs digits (« quarante-deux » / 42) count as differences:
read them, they are usually whisper's spelling, not the voice."""
import difflib, os, re, sys, unicodedata
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import story

def toks(t):
    t = unicodedata.normalize("NFKD", t.lower().replace("’", "'"))
    t = "".join(c for c in t if not unicodedata.combining(c))
    return [w for w in re.split(r"[^a-z0-9']+", t.replace("-", " ")) if w.strip("'")]

film = sys.argv[1]
s = story.load(film)
ref = toks(" ".join(l["text"] for l in s["lines"]))
hyp = toks(open(os.path.join(film, "asr-final.txt"), encoding="utf-8", errors="replace").read())
sm = difflib.SequenceMatcher(a=ref, b=hyp, autojunk=False)
same = sum(b.size for b in sm.get_matching_blocks())
print(f"script words: {len(ref)}, heard: {len(hyp)}, matched: {same} ({100 * same / max(1, len(ref)):.1f}%)")
for op, i1, i2, j1, j2 in sm.get_opcodes():
    if op != "equal":
        print(f"  {op:8s} script: {' '.join(ref[i1:i2]) or '-':40s} heard: {' '.join(hyp[j1:j2]) or '-'}")
