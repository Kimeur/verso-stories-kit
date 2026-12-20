# Prompt to paste into Claude Code (on a Mac with Apple Silicon)

Clone the repo (`git clone https://github.com/Kimeur/verso-stories-kit ~/verso-stories-kit`), open Claude Code in that folder, and paste everything below the line.

---

You are setting up, on this Mac, a fully local pipeline that makes illustrated story shorts (9:16, 55–70 s) with a voice-over, burned-in word-by-word captions and a music bed. Nothing is paid and nothing goes to the cloud: images with FLUX.1-schnell (mflux, Apple GPU), voice with Qwen3-TTS, word timing with whisper.cpp, montage with ffmpeg. The code is already in this folder; your job is to install the dependencies, wire the paths, test it end to end on the example story, then help me write and produce new stories.

## What is in this folder

- `studio/tools/`: the pipeline (Python 3 + bash). Read `studio/tools/README.md` first: it explains every step, the STORY.md format, the review checks and the measured timings.
- `studio/example/lift-fr/STORY.md` and `lift-en/STORY.md`: one complete story in French and English. Copy their structure for every new story.
- `studio/music/`: 8 CC0 music beds (public domain, sources in `SOURCES.md`). Default: `thriller-doc.mp3`.
- `studio/tools/fonts/`: Montserrat ExtraBold (OFL licence) for the captions.
- `qwen-tts/`: `qwen-say` (runner), `gen.py` (generation), `guard.py` (safety limits so a run never freezes the Mac), `voices.json` (two named voices: Malik, French man; Jack, American man).

## 1. Install (check each step works before the next)

1. Homebrew tools: `brew install python@3.12 ffmpeg whisper-cpp`. ffmpeg must have libass (captions) and libx264: check with `ffmpeg -filters | grep -E "ass|subtitles"`.
2. Whisper model: download `ggml-base.bin` (multilingual, not `.en`) from the whisper.cpp Hugging Face repo into `~/.cache/whisper-cpp/ggml-base.bin`. The tools call `/opt/homebrew/bin/whisper-cli`; if whisper-cli lives elsewhere, fix the `WHISPER` path at the top of `studio/tools/timing.py` and in `studio/tools/check.sh`.
3. mflux (FLUX on Apple GPU) in its own venv: `python3.12 -m venv ~/.venvs/mflux && ~/.venvs/mflux/bin/pip install mflux` (tested with mflux 0.24.0). Then download the 4-bit model once, online: `HF_HOME=~/.venvs/mflux/hf ~/.venvs/mflux/bin/mflux-generate --model dhairyashil/FLUX.1-schnell-mflux-4bit --base-model schnell --steps 4 --width 576 --height 1024 --prompt "a red door" --output /tmp/test.png`. `images.py` then runs offline (`HF_HUB_OFFLINE=1`) with `HF_HOME=~/.venvs/mflux/hf`.
4. Qwen3-TTS in its own venv: `mkdir -p ~/.venvs/qwen-tts && cp qwen-tts/* ~/.venvs/qwen-tts/ && python3.12 -m venv ~/.venvs/qwen-tts/venv && ~/.venvs/qwen-tts/venv/bin/pip install qwen-tts torch transformers soundfile psutil` (tested with qwen-tts 0.1.1, torch 2.15, transformers 4.57). `chmod +x ~/.venvs/qwen-tts/qwen-say`. The model `Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign` downloads on first run into `~/.venvs/qwen-tts/hf`. Test: write a job.json like `{"language":"English","out_dir":"/tmp/qt","device":"mps","items":[{"name":"t1","voice":"Jack","text":"Hello, this is a test.","instruct":"calm and friendly"}]}` and run `~/.venvs/qwen-tts/qwen-say job.json`.
5. Read `qwen-tts/guard.py` and adapt its limits to this Mac's memory (it was measured on a 24 GB M2: a run peaks at ~11.5 GB). Keep the one-run-at-a-time lock and the 500-character-per-item cap. Exit code 75 means "refused by a limit, wait and retry", not a bug: never bypass it.
6. Paths: the tools expect the story folders next to `tools/` (`studio/<story>-fr/`, `studio/<story>-en/`), and the music at `studio/music/`. `grep -rn "expanduser\|/opt/homebrew" studio/tools` and check every path exists on this Mac.

## 2. Test on the example

Copy `studio/example/lift-fr` and `lift-en` to `studio/lift-fr` and `studio/lift-en`, then:
```bash
cd ~/verso-stories-kit/studio
nohup bash tools/queue.sh lift > queue.log 2>&1 &
```
Wait for `STORY DONE lift` in queue.log (about 1.5 h if the GPU is free: ~4 min per still, voice ~5x real time). Then show me: every still in `lift-fr/stills/`, `lift-fr/contact-4s.png`, `lift-fr/voice/asr-lines.txt`, `lift-fr/asr-diff.txt`, and the final files `lift-fr/renders/lift-fr-upload.mp4` and `lift-en/renders/lift-en-upload.mp4`. Fix anything broken before going further.

## 3. Making new stories (how I want you to work)

- Format: second person ("you…"), present tense, a hook in the first 3 seconds, one new fact per line, an open loop, a twist, and a final question to the viewer ("Tell me in the comments"). 140–170 words, 55–70 s. Three kinds alternate: dilemmas (impossible choice), twist stories (the ending reverses everything) and "What if tomorrow…" episodes (one day without X, built on real, sourced figures; list the sources in a FACTS.md and check them).
- Each story = one `<story>-fr/STORY.md` and one `<story>-en/STORY.md` with the same 6–8 shots (`## Shots` table: shot, seed, prompt) and their own `## Lines` table (number, shot, emotion, text). Numbers spelled out in the text. Add a `## Post` section with the caption (title + 2 hashtags max, no sources).
- Image rules (FLUX schnell): no stable faces between shots, so use POV, hands, backs, silhouettes, objects, places, and repeat the same character description word for word in every prompt. Never ask for text, signs, screens or labels. Never name an object you don't want, even with "no" in front ("no bottles" draws a bottle): describe the scene you want instead. FLUX adds wine to tables by itself: name the drinks. `tools/style.txt` is the channel look, appended to every prompt.
- Content rules: family-safe. No alcohol, drugs or cigarettes, no nudity or sexualised people, modest everyday clothes, no politics. Check every contact sheet for this before posting.
- Review every story before posting: look at each still (garbled text, extra fingers, broken faces), read `voice/asr-lines.txt` (a block that says something else is a bad take: redo it with `python3 tools/voice.py <film> <lang> --only N`, then rerun `timing.py`), and check `contact-4s.png` for captions leaving the safe box. To redo a still: change its seed/prompt in both STORY.md files, `echo "<story> <shot>" >> fixes.todo`, and the queue regenerates it between stories. Tell me plainly that nobody has judged the voice emotion by ear.
- Run several stories in one go: `nohup bash tools/queue.sh story1 story2 story3 > queue.log 2>&1 &`. Never start two GPU jobs at once. Watch free disk space (each story in two languages takes ~70 MB, ffmpeg fails at 0).
- Posting: label every video as AI-generated on each platform (TikTok "AI-generated content", YouTube "Altered or synthetic content: Yes", Instagram "AI info"). Never clone or imitate a real person's voice.

When the example works, ask me for the channel name, languages and how many stories a day I want, then propose 10 story ideas (mix of the three kinds) for me to pick from.
