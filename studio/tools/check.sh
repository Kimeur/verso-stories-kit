#!/bin/bash
# Check a story-flux film: bash tools/check.sh <film_dir> <lang>
# For master and upload: duration, size, loudness (ebur128), decode errors. Contact sheet of the master (one frame
# per 4 s, safe box x 48..900 / y 156..1476 in magenta) -> <film>/contact-4s.png. whisper.cpp of the final audio
# -> <film>/asr-final.txt, compared word by word with STORY.md (tools/asrdiff.py) -> <film>/asr-diff.txt.
set -euo pipefail
dir=${1%/}; lang=${2:-fr}; name=$(basename "$dir"); here=$(cd "$(dirname "$0")" && pwd)
for f in "$dir/renders/$name.mp4" "$dir/renders/$name-upload.mp4"; do
  [ -f "$f" ] || { echo "missing $f"; continue; }
  echo "== $(basename "$f")"
  ffprobe -v error -show_entries stream=codec_name,width,height,r_frame_rate,sample_rate,channels -show_entries format=duration -of default=nw=1 "$f" | tr '\n' ' '; echo
  echo "size: $(stat -f%z "$f") bytes = $(echo "scale=2; $(stat -f%z "$f")/1048576" | bc) MiB"
  ffmpeg -hide_banner -nostats -i "$f" -af ebur128=peak=true -f null - 2>&1 | grep -A20 "Summary" | grep -E "I:|LRA:|Peak:" | tr -s ' ' | tr '\n' ' '; echo
  errs=$(ffmpeg -v error -i "$f" -f null - 2>&1 | wc -l | tr -d ' '); echo "decode errors: $errs"
done
m="$dir/renders/$name.mp4"
ffmpeg -v error -y -i "$m" -vf "fps=1/4,drawbox=x=48:y=156:w=852:h=1320:color=magenta@0.8:t=4,scale=360:-1,drawtext=text='%{pts\:hms}':x=8:y=8:fontsize=22:fontcolor=white:box=1:boxcolor=black@0.6,tile=6x4:padding=4" -frames:v 1 "$dir/contact-4s.png"
tmp=$(mktemp -d); ffmpeg -v error -y -i "$m" -ar 16000 -ac 1 -c:a pcm_s16le "$tmp/a.wav"
ffmpeg -v error -i "$tmp/a.wav" -f segment -segment_time 20 -c copy "$tmp/seg%02d.wav"  # whisper.cpp skips long stretches of a 70 s mix: 20 s chunks
: > "$dir/asr-final.txt"; for sg in "$tmp"/seg*.wav; do /opt/homebrew/bin/whisper-cli -m ~/.cache/whisper-cpp/ggml-base.bin -l "$lang" -nt -np -f "$sg" 2>/dev/null >> "$dir/asr-final.txt" || true; done
rm -rf "$tmp"
python3 "$here/asrdiff.py" "$dir" | tee "$dir/asr-diff.txt"
echo "contact: $dir/contact-4s.png"
