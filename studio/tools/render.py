#!/usr/bin/env python3
"""Montage: FLUX stills + Ken Burns + hard cuts + word-timed captions + ducked music -> master MP4.

  python3 tools/render.py <film_dir> [--music <mp3>] [--music-offset 0] [--music-db -17]

Reads <film>/timing.json (tools/timing.py) and <film>/stills/<shot>.png (tools/images.py).
Writes <film>/captions.ass, <film>/renders/<film>.mp4 (1080x1920, 30 fps, H.264, AAC 48 kHz stereo, -14 LUFS).
A shot held longer than --max-shot seconds is split into framings of the same still (cut every 3-5 s).
Captions sit inside the safe box x 48..900, y 156..1476.
"""
import argparse
import json
import math
import os
import re
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import story  # noqa: E402

REPO = os.path.abspath(os.path.join(story.HERE, "..", "..", ".."))
DEF_MUSIC = os.path.join(story.HERE, "..", "music", "thriller-doc.mp3")
FONTS = os.path.join(story.HERE, "fonts")
FONT_FILE = os.path.join(FONTS, "Montserrat-ExtraBold.ttf")
FONT_NAME = "Montserrat Thin ExtraBold"
FPS, W, H = 30, 1080, 1920
FIT_W = 780  # widest caption in px (safe box is 852 wide; leaves room for the 108% pop)
SAFE_X0, SAFE_X1, SAFE_Y0, SAFE_Y1 = 48, 900, 156, 1476
CAP_X, CAP_Y, CAP_SIZE, CAP_MAXW = (SAFE_X0 + SAFE_X1) // 2, 1200, 92, 780

ap = argparse.ArgumentParser()
ap.add_argument("film")
ap.add_argument("--music", default=DEF_MUSIC)
ap.add_argument("--music-offset", type=float, default=0.0)
ap.add_argument("--music-db", type=float, default=-17.0, help="music level before ducking, dB")
ap.add_argument("--max-shot", type=float, default=5.2)
ap.add_argument("--keep", action="store_true", help="keep the temp dir")
a = ap.parse_args()
film = os.path.abspath(a.film)
name = os.path.basename(film)
tm = json.load(open(os.path.join(film, "timing.json"), encoding="utf-8"))
total = tm["total"]
tmp = tempfile.mkdtemp(prefix="sf-")
os.makedirs(os.path.join(film, "renders"), exist_ok=True)


def sh(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        sys.exit(f"failed: {' '.join(cmd)[:400]}\n{r.stderr[-2500:]}")
    return r.stdout + r.stderr


# ---------- 1. shots: group lines by still, cut in the gap before the line ----------
scenes = []
for l in tm["lines"]:
    if scenes and scenes[-1]["shot"] == l["shot"]:
        continue
    start = 0.0 if not scenes else max(0.0, l["start"] - tm["gap"] / 2)
    scenes.append({"shot": l["shot"], "start": start})
for i, sc in enumerate(scenes):
    sc["end"] = scenes[i + 1]["start"] if i + 1 < len(scenes) else total
# split long holds into N framings of the same still (cuts at line or word boundaries, every 3-5 s)
cuts = []
for sc in scenes:
    d = sc["end"] - sc["start"]
    parts = max(1, math.ceil(d / a.max_shot))
    if parts == 1:
        cuts.append(dict(sc, part=0))
        continue
    lb = [l["start"] - tm["gap"] / 2 for l in tm["lines"] if sc["start"] < l["start"] < sc["end"]]
    wb = [w["start"] for l in tm["lines"] for w in l["words"] if sc["start"] < w["start"] < sc["end"]]
    marks, prev = [], sc["start"]
    for k in range(1, parts):
        target = sc["start"] + k * d / parts
        ok = lambda b: b - prev >= 1.5 and sc["end"] - b >= 1.5
        cand = [b for b in lb if ok(b) and abs(b - target) < 1.0] or [b for b in wb if ok(b)]
        if not cand:
            continue
        prev = min(cand, key=lambda b: abs(b - target))
        marks.append(prev)
    edges = [sc["start"]] + marks + [sc["end"]]
    for k in range(len(edges) - 1):
        cuts.append(dict(sc, start=edges[k], end=edges[k + 1], part=k))

# ---------- 2. stills -> 1620x2880 9:16 ----------
up = {}
for sc in scenes:
    sid = sc["shot"]
    if sid in up:
        continue
    src = os.path.join(film, "stills", sid + ".png")
    if not os.path.exists(src):
        sys.exit(f"missing still {src}")
    dst = os.path.join(tmp, f"up-{sid}.png")
    sh(["ffmpeg", "-v", "error", "-y", "-i", src, "-vf",
        "crop='min(iw,ih*9/16)':'min(ih,iw*16/9)',scale=1620:2880:flags=lanczos,unsharp=5:5:0.7:5:5:0,format=rgb24", dst])
    up[sid] = dst

# ---------- 3. Ken Burns clips ----------
# (z0, z1, px0, px1, py0, py1): zoom from/to, pan position 0..1 from/to
MOVES = [(1.00, 1.12, .5, .5, .45, .45), (1.14, 1.02, .5, .5, .5, .5), (1.10, 1.10, .25, .75, .5, .5),
         (1.08, 1.18, .5, .5, .6, .4), (1.12, 1.12, .75, .25, .5, .5), (1.02, 1.14, .5, .5, .35, .55)]
PUNCHES = [(1.38, 1.46, .5, .5, .42, .42), (1.30, 1.22, .3, .7, .55, .5), (1.45, 1.55, .6, .4, .35, .4)]
frame_of = lambda t: int(round(t * FPS))
clips = []
for i, c in enumerate(cuts):
    n = frame_of(c["end"]) - frame_of(c["start"])
    if n <= 0:
        continue
    z0, z1, px0, px1, py0, py1 = PUNCHES[(c["part"] - 1) % len(PUNCHES)] if c["part"] else MOVES[i % len(MOVES)]
    p = f"(on/{max(1, n - 1)})"
    # ease in-out
    e = f"(0.5-0.5*cos(PI*{p}))"
    vf = (f"zoompan=z='{z0}+({z1}-{z0})*{e}':x='(iw-iw/zoom)*({px0}+({px1}-{px0})*{e})':"
          f"y='(ih-ih/zoom)*({py0}+({py1}-{py0})*{e})':d=1:s={W}x{H}:fps={FPS},format=yuv420p")
    out = os.path.join(tmp, f"c{i:02d}.mp4")
    sh(["ffmpeg", "-v", "error", "-y", "-loop", "1", "-framerate", str(FPS), "-i", up[c["shot"]], "-vf", vf,
        "-frames:v", str(n), "-c:v", "libx264", "-preset", "veryfast", "-crf", "12", "-r", str(FPS), out])
    clips.append(out)
    print(f"clip {i:02d} {c['shot']} part{c['part']} {c['start']:.2f}-{c['end']:.2f} ({n} f)", flush=True)
lst = os.path.join(tmp, "clips.txt")
open(lst, "w").write("".join(f"file '{p}'\n" for p in clips))
video = os.path.join(tmp, "video.mp4")
sh(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", video])

# ---------- 4. captions (ASS) ----------
from fontTools.ttLib import TTFont  # noqa: E402

_f = TTFont(FONT_FILE)
_cmap, _hmtx, _upm = _f.getBestCmap(), _f["hmtx"], _f["head"].unitsPerEm


def width(text, size=CAP_SIZE):
    w = 0
    for ch in text:
        g = _cmap.get(ord(ch)) or _cmap.get(ord(" "))
        w += _hmtx[g][0]
    return w * size / _upm


def cap(w):
    return w.upper()


chunks = []  # list of (line_index, [word dicts])
for li, l in enumerate(tm["lines"]):
    cur = []
    for w in l["words"]:
        trial = " ".join(cap(x["w"]) for x in cur + [w])
        if cur and (width(trial) > CAP_MAXW or len(cur) >= 3):
            chunks.append((li, cur))
            cur = []
        cur.append(w)
        if re.search(r"[.?!:…»]$", w["w"]):
            chunks.append((li, cur))
            cur = []
    if cur:
        chunks.append((li, cur))


def ts(t):
    t = max(0.0, t)
    h, r = divmod(t, 3600)
    m, s = divmod(r, 60)
    return f"{int(h)}:{int(m):02d}:{s:05.2f}"


WHITE, YELLOW = "&H00FFFFFF&", "&H0033D6FF&"
ev = []
for ci, (li, ws) in enumerate(chunks):
    line_end = tm["lines"][li]["end"]
    nxt = chunks[ci + 1][1][0]["start"] if ci + 1 < len(chunks) else total
    chunk_end = min(nxt, max(ws[-1]["end"], line_end) + 0.30) if (ci + 1 < len(chunks) and chunks[ci + 1][0] != li) else nxt
    if ci + 1 == len(chunks):
        chunk_end = total
    for wi, w in enumerate(ws):
        st = w["start"]
        en = ws[wi + 1]["start"] if wi + 1 < len(ws) else chunk_end
        if en - st < 0.02:
            continue
        parts = []
        for k, x in enumerate(ws):
            col = YELLOW if k == wi else WHITE
            parts.append(f"{{\\c{col}}}{cap(x['w'])}")
        pop = "\\fscx108\\fscy108\\t(0,110,\\fscx100\\fscy100)" if wi == 0 else ""
        txt = " ".join(cap(x["w"]) for x in ws)
        wpx = width(txt) + len(txt) * 1 + 2 * 7  # glyphs + 1 px spacing + outline
        fit = f"\\fs{int(CAP_SIZE * FIT_W / wpx)}" if wpx > FIT_W else ""
        ev.append(f"Dialogue: 0,{ts(st)},{ts(en)},Cap,,0,0,0,,{{\\an5\\pos({CAP_X},{CAP_Y}){fit}{pop}}}" + " ".join(parts))
ass = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cap,{FONT_NAME},{CAP_SIZE},&H00FFFFFF,&H00FFFFFF,&H00101010,&H90000000,0,0,0,0,100,100,1,0,1,7,3,5,{SAFE_X0},{W - SAFE_X1},0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
""" + "\n".join(ev) + "\n"
ass_path = os.path.join(film, "captions.ass")
open(ass_path, "w", encoding="utf-8").write(ass)

# ---------- 5. audio: voice + ducked music, two-pass loudnorm to -14 LUFS ----------
voice = os.path.join(film, "voice", "voice.wav")
mix = os.path.join(tmp, "mix.wav")
fc = (f"[1:a]atrim=start={a.music_offset},asetpts=N/SR/TB,aformat=sample_rates=48000:channel_layouts=stereo,"
      f"volume={a.music_db}dB,afade=t=in:d=0.8,afade=t=out:st={max(0, total - 2.5):.2f}:d=2.5,atrim=end={total}[m];"
      f"[0:a]aformat=sample_rates=48000:channel_layouts=stereo,asplit=2[v][sc];"
      f"[m][sc]sidechaincompress=threshold=0.03:ratio=6:attack=15:release=350:makeup=1[md];"
      f"[v][md]amix=inputs=2:normalize=0:duration=first[out]")
sh(["ffmpeg", "-v", "error", "-y", "-i", voice, "-stream_loop", "-1", "-i", a.music, "-filter_complex", fc,
    "-map", "[out]", "-t", str(total), "-c:a", "pcm_s16le", mix])
m = sh(["ffmpeg", "-hide_banner", "-i", mix, "-af", "loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"])
js = json.loads(m[m.rindex("{"):m.rindex("}") + 1])
ln = (f"loudnorm=I=-14:TP=-1.5:LRA=11:measured_I={js['input_i']}:measured_TP={js['input_tp']}:"
      f"measured_LRA={js['input_lra']}:measured_thresh={js['input_thresh']}:offset={js['target_offset']}:linear=true")
mixn = os.path.join(tmp, "mixn.wav")
sh(["ffmpeg", "-v", "error", "-y", "-i", mix, "-af", ln + ",aresample=48000", "-c:a", "pcm_s16le", mixn])

# ---------- 6. final ----------
out = os.path.join(film, "renders", f"{name}.mp4")
vf = (f"vignette=angle=PI/5,ass={ass_path}:fontsdir={FONTS},format=yuv420p")
sh(["ffmpeg", "-v", "error", "-y", "-i", video, "-i", mixn, "-vf", vf, "-map", "0:v", "-map", "1:a",
    "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-r", str(FPS), "-pix_fmt", "yuv420p",
    "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
    "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-shortest", "-movflags", "+faststart", out])
print(f"master: {out} ({total:.2f}s, {len(clips)} cuts, {len(chunks)} caption chunks)")
if not a.keep:
    subprocess.run(["rm", "-rf", tmp])
