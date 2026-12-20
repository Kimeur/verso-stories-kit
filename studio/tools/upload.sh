#!/bin/bash
# <film>/renders/<film>.mp4 -> <film>/renders/<film>-upload.mp4 under 10 MB: two-pass x264 sized to 9.4 MB,
# audio stream-copied (the loudness measured on the master stays). Adapted from videos/et-si-demain/tools/upload.sh.
#   bash tools/upload.sh <film_dir>        (one encode at a time)
set -euo pipefail
dir=$1; name=$(basename "$dir"); in="$dir/renders/$name.mp4"; out="$dir/renders/$name-upload.mp4"
dur=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$in")
abr=$(ffprobe -v error -select_streams a:0 -show_entries stream=bit_rate -of csv=p=0 "$in")
vbr=$(echo "(9.4*8*1048576/$dur - $abr)/1000" | bc)
tmp=$(mktemp -d)
nice -n 5 ffmpeg -v error -y -i "$in" -c:v libx264 -preset slow -b:v ${vbr}k -pass 1 -passlogfile "$tmp/p" -pix_fmt yuv420p -an -f mp4 /dev/null
nice -n 5 ffmpeg -v error -y -i "$in" -c:v libx264 -preset slow -b:v ${vbr}k -maxrate $((vbr*2))k -bufsize $((vbr*4))k -pass 2 -passlogfile "$tmp/p" -pix_fmt yuv420p \
  -colorspace bt709 -color_primaries bt709 -color_trc bt709 -c:a copy -movflags +faststart "$out"
rm -rf "$tmp"; echo "upload: $out (${vbr}k video) $(stat -f%z "$out") bytes"
