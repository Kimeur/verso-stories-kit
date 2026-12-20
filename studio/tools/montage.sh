#!/bin/bash
# CPU part of one film: render, upload copy, checks. bash tools/montage.sh <film_dir> <lang>
set -euo pipefail
cd "$(dirname "$0")/.."
f=${1%/}; l=$2
python3 tools/render.py "$f"
bash tools/upload.sh "$f"
bash tools/check.sh "$f" "$l"
echo "MONTAGE DONE $f"
