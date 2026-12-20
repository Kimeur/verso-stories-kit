#!/bin/bash
# All GPU work for one story, one job after another (FLUX stills once, then Qwen per language), in the background:
#   nohup bash tools/make-media.sh <story> fr en > <story>-media.log 2>&1 &
# <story> is the base name: films are <story>-fr/ and <story>-en/; the stills are made in the first language's
# folder and copied to the others.
set -euo pipefail
cd "$(dirname "$0")/.."
st=$1; shift; first=$1
python3 tools/images.py "$st-$first"
for l in "$@"; do
  [ "$l" = "$first" ] || python3 tools/images.py "$st-$l" --from "$st-$first"
  python3 tools/voice.py "$st-$l" "$l"
  python3 tools/timing.py "$st-$l" "$l" --fit 69.5 --tail 1.0
done
touch "$st-$first/.media-done"; echo "MEDIA DONE $st"
