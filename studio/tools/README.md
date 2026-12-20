# story-flux: story shorts from a STORY.md

The stack is FLUX.1-schnell for the stills, Qwen3-TTS for the voice, and ffmpeg for the montage. Everything runs on this Mac, with no paid API. One story has one set of stills, shared by its French (TikTok) and English (YouTube) films.

Pilot: `studio/example/lift-fr/` and `lift-en/`. Copy the structure of their STORY.md.

## 1. Write the STORY.md files

Make one folder per language: `videos/story-flux/<story>-fr/STORY.md` and `<story>-en/STORY.md`. The film's name is the folder name. The tools read four sections (French or English headings both work):

- `## Voice` / `## Voix`: a note only. The voice is a named voice from `~/.venvs/qwen-tts/voices.json`: Malik for every FR film, Jack for every EN film (channel consistency; `voice.py --voice <Name>` to change). Qwen's `instruct` then carries only the emotion.
- `## Lines` / `## Lignes`: a table with the columns `| # | shot | emotion | text |`. Number the lines 01, 02, and so on. The emotion is written in the spoken language. Qwen reads it as an instruction, so describe tone, pace and emphasis. Keep the text to 1 or 2 short sentences, with no `|` character. Spell numbers out ("quarante-deux" or "forty-two"), because captions show them exactly as written.
- `## Shots` / `## Plans`: a table with the columns `| shot | seed | prompt |`. Use 6 to 8 shots per story, and reuse a shot on non-adjacent lines (each reuse gets a different push or pan). The EN table is the same as the FR one.
- Anything else (premise, loop chain, post) is for people and the tools ignore it.

Craft: second person, present tense, hook under 3 s, one new fact per line, open loops, a twist, and a final question to the viewer. Aim for 55 to 70 s, which is about 150 to 170 French words or 140 to 160 English words. See the PROMPT.md craft notes.

Image rules:
- FLUX schnell does not keep a face stable between shots. Design around that: use POV, hands, backs, silhouettes, objects and places, plus fixed character descriptions that you repeat word for word in every prompt where the character appears. The pilot used "a tall grey-haired executive in a charcoal suit, face hidden in shadow" and "a man in his thirties with short dark hair in a light blue office shirt". Give the two characters different hair, clothes and age, because a back view only reads through those. Say "man in his thirties", not "young employee", which drew a child.
- Never ask for text, screens, signs or labels. Words like "emergency" or "exit" get drawn as garbled text. All text goes in the captions.
- `tools/style.txt` is the channel look and is appended to every prompt. Don't change it per story.

## 2. GPU work: stills and voices (one command, in the background)

```bash
cd studio
nohup bash tools/make-media.sh <story> fr en > <story>-media.log 2>&1 &
```

The script runs these steps, one after another:
1. `python3 tools/images.py <story>-fr`: one mflux run per shot at 576x1024, 4 steps, saved to `<story>-fr/stills/<shot>.png`. Times are logged in `stills/flux-log.txt`.
2. `python3 tools/images.py <story>-en --from <story>-fr` copies the stills.
3. `python3 tools/voice.py <film> <lang>` groups the lines into 3 or 4 blocks (consecutive lines, split at shot changes, at most about 480 characters: the guard refuses items over 500). Qwen's timbre drifts between separate items, so a film is never generated line by line. Each block is one item with `"voice": "Malik"|"Jack"` and `instruct` = the block's line emotions in order ("D'abord …. Puis …."). It writes `job.json` and `voice/blocks.json` and runs `~/.venvs/qwen-tts/qwen-say`, producing `voice/block-N.wav` and `voice/qwen-log.txt`. `~/.venvs/qwen-tts/guard.py` runs one Qwen job at a time on the whole Mac and refuses or stops a run with exit 75 (memory, time): voice.py waits 3 min and retries (20 tries). Never set QWEN_FORCE or raise the limits.
4. `python3 tools/timing.py <film> <lang> [--fit 69.5 | --tempo 1.05] [--gap 0.4 --tail 1.0]` trims each block, joins the blocks with 0.4 s gaps (pauses inside a block are Qwen's own), and writes `voice/voice.wav`. It runs whisper.cpp on each block with word timestamps, matches the script's words to whisper's, and derives every line's start and end from its words (`timing.json`); `voice/asr-lines.txt` shows what whisper heard per block next to the script. Old films with `voice/line-NN.wav` still work.

Each FLUX job first waits until no other mflux or Qwen process is running, for at most 10 minutes (`STORY_FLUX_MAX_WAIT=600`). After that it runs alongside, which is slower, because other sessions' loops never leave a gap. Qwen jobs don't use that rule: guard.py queues them machine-wide. Don't start two `make-media.sh` runs yourself.

## Several stories in one go (recommended)

```bash
cd studio
nohup bash tools/queue.sh twin wrongtext parcel raise pool > queue.log 2>&1 &
```

- GPU work runs one story after another (`make-media.sh`, with `timing.py --fit 69.5 --tail 1.0`, so at most 8% speed-up).
- Each story's montage (`montage.sh` = render + upload + check, CPU only) runs as soon as its media is done, while the next story generates.
- `STORY DONE <story>` appears in queue.log when both films are finished. Review the stills, `voice/asr-lines.txt`, `contact-4s.png` and `asr-diff.txt` then.
- To fix a still in a story that is already done: change its prompt and seed in both STORY.md files, then `echo "<story> <shot>" >> fixes.todo`. The queue regenerates it between two stories (so never at the same time as our other GPU jobs), copies it to `-en` and re-runs that story's montage.
- If a story's natural length is more than about 75 s, `timing.py --fit` prints a WARNING. Shorten lines in STORY.md, redo the block with `voice.py --only N`, then run timing again. Don't go past 1.08.

## 3. Review the media, then redo what's bad

- Look at every still in `<story>-fr/stills/`. Reject garbled text or letters, extra or fused fingers, broken faces, and a character that looks nothing like the description. To redo one: `python3 tools/images.py <story>-fr --only s3 --seed 3031`. Write the new seed back into both STORY.md files, then copy it with `cp <story>-fr/stills/s3.png <story>-en/stills/`.
- Read `voice/asr-lines.txt`. A block whose transcript says something else is a bad take. Redo it with `python3 tools/voice.py <film> <lang> --only 2` (block numbers). Qwen is not deterministic, so a retry gives a new take. Then run `python3 tools/timing.py <film> <lang>` again.
- Check the length printed by timing.py (target 55 to 70 s) and the end of line 01 in `timing.json` (under 3 s). If a film runs long, first rerun timing with `--tempo` (atempo keeps the pitch; nobody has listened yet to how far it can go before it sounds wrong) and `--tail 1.0`, then `--gap 0.3`. Past that, cut words in STORY.md and redo those lines. The pilot used `--tempo 1.08 --tail 1.0` for FR and `--tempo 1.11 --gap 0.3 --tail 1.0` for EN.
- whisper base mishears some short words ("Ou te taire" came out as "bout de terre" on take 1 and "haut de terre" on take 2). Close homophones across takes suggest a whisper error, but only a human ear can confirm it.
- Nobody judges the emotion by ear in this pipeline. Say so when you report.

## 4. Montage (CPU, one film at a time)

```bash
python3 tools/render.py <film>                          # -> <film>/renders/<film>.mp4 and <film>/captions.ass
bash tools/upload.sh <film>                             # -> <film>/renders/<film>-upload.mp4 (< 10 MB, two-pass x264)
bash tools/check.sh <film> <lang>                       # numbers, contact sheet, whisper diff
```

`render.py` does the following:
- Cuts at each new shot, in the gap before the line. A shot held for more than 5.2 s is split into several framings of the same still (punch-ins), so a cut comes every 3 to 5 s.
- Gives each cut an eased Ken Burns move (zoom in, zoom out or pan) on a 1620x2880 lanczos-upscaled, lightly sharpened still.
- Burns in Montserrat ExtraBold captions, 1 to 3 words at a time, with the current word in yellow and a small pop. They sit at x 474 / y 1200, inside the safe box x 48..900, y 156..1476.
- Adds a light vignette.
- Mixes in the CC0 music bed (`thriller-doc.mp3` by default; `--music <mp3> --music-offset s --music-db -17`), ducked under the voice by a sidechain compressor.
- Normalizes to -14 LUFS with two-pass loudnorm (true peak -1.5 dB) and outputs 1080x1920, 30 fps, H.264 + AAC.

`check.sh` prints, for both the master and the upload, the duration, size, integrated loudness, true peak and decode-error count. It also writes:
- `contact-4s.png`: one frame every 4 s with the safe box in magenta. Look at it for caption overflow, text in the stills and drift.
- `asr-final.txt` and `asr-diff.txt`: whisper's transcript of the final audio compared with the script, word by word. Digits versus spelled-out numbers and small function words are usually whisper's mistakes, not the voice's. A missing or different content word means a bad take.

## Timings measured on the pilot (24 GB Mac)

- FLUX schnell 4-bit, 4 steps, 576x1024, GPU to itself: 228 to 242 s per image (316 s for the first one of a run). The same size with another session's mflux running alongside took 496 s. 768x1344 alone took 525 s, and 1123 s with `--low-ram` while contended. Peak MLX memory at 768x1344 was 18.6 GB of 24 GB, hence the smaller size. A story's 8 stills take about 32 min.
- Qwen3-TTS 1.7B VoiceDesign: about 4.4x real time alone (10 s of compute for 2.3 s of audio) and about 15x when another GPU job runs alongside. On the pilot, 18 lines (about 72 s of audio) took 881 s for FR (mostly contended) and 690 s for EN (partly contended). A 2-line redo took 199 s, including the 17 s model load.
- render.py takes about 6 min per 70 s film on CPU. upload.sh takes about 4 min. check.sh takes about 1 min.
- FLUX is about 60 s per step even alone, which points to memory pressure (24 GB plus other apps) rather than compute. `--mlx-cache-limit-gb` and `--low-ram` were not tested on a free GPU. Try them before scaling up.
- In total, about 1.5 h of machine time for one story in two languages if the GPU is free.

## Files per film

`STORY.md`, `job.json`, `voice/blocks.json`, `voice/block-N.wav`, `voice/voice.wav`, `timing.json`, `stills/*.png`, `captions.ass`, `contact-4s.png`, `renders/<film>.mp4`, `renders/<film>-upload.mp4`, `asr-final.txt`, `asr-diff.txt`.

