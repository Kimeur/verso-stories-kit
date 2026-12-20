# verso-stories-kit

A fully local pipeline that turns a short script into an illustrated vertical story video (9:16, 55–70 s) with a voice-over, word-by-word captions and a music bed. It makes one film per language (French and English out of the box) from the same set of images.

Everything runs on a Mac with Apple Silicon. No paid API, nothing sent to the cloud:

| Step | Tool |
|---|---|
| Images | FLUX.1-schnell, 4-bit, through [mflux](https://github.com/filipstrand/mflux) on the Apple GPU |
| Voice | [Qwen3-TTS](https://github.com/QwenLM/Qwen3-TTS) 1.7B VoiceDesign, with named voices |
| Word timing and checks | [whisper.cpp](https://github.com/ggml-org/whisper.cpp) (base model) |
| Montage | ffmpeg: Ken Burns moves, hard cuts, burned-in captions, ducked music, -14 LUFS |

## Quick start

The easiest way is to let [Claude Code](https://claude.com/claude-code) install it: clone this repo, open Claude Code in the folder and paste the prompt in [PROMPT.md](PROMPT.md). It installs the dependencies, runs the example story end to end, then helps you write new ones.

Manual install and every step of the pipeline are described in [studio/tools/README.md](studio/tools/README.md).

```bash
cp -r studio/example/lift-fr studio/example/lift-en studio/
cd studio
nohup bash tools/queue.sh lift > queue.log 2>&1 &   # images, voice, timing, montage for both languages
```

Output: `studio/lift-fr/renders/lift-fr-upload.mp4` and `studio/lift-en/renders/lift-en-upload.mp4`.

## Layout

- `studio/tools/`: the pipeline (`images.py`, `voice.py`, `timing.py`, `render.py`, `queue.sh`…)
- `studio/example/`: one complete story (`STORY.md`) in French and English
- `studio/music/`: 8 CC0 music beds
- `qwen-tts/`: the voice runner, with `guard.py` (memory, time and one-run-at-a-time limits so a run never freezes the Mac) and `voices.json`

## Requirements

Apple Silicon Mac (tested on an M2 with 24 GB), Python 3.12, Homebrew `ffmpeg` (with libass) and `whisper-cpp`. About 1.5 h of machine time per story in two languages; about 20 GB of disk for the models.

## Good practice

Label every video as AI-generated where you post it. Don't clone or imitate a real person's voice. Check every image before posting: FLUX can draw garbled text and odd hands.

## Licence

Code: MIT. Music: CC0. Font: SIL OFL. The models (FLUX.1-schnell, Qwen3-TTS, whisper) are downloaded at install time under their own licences.
