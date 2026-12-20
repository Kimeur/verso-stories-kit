#!/bin/bash
# Regenerate stills listed in fixes.todo (one "<story> <shot>" per line; edit the prompt/seed in both STORY.md first),
# copy them to <story>-en, and flag the story for a new montage (<story>-fr/.remontage). Run by queue.sh between
# stories, so it never overlaps our other GPU jobs. Processed lines move to fixes.done.
cd "$(dirname "$0")/.."
[ -s fixes.todo ] || exit 0
mv fixes.todo fixes.running
while read -r st shot; do
  [ -n "$st" ] || continue
  python3 tools/images.py "$st-fr" --only "$shot" && cp "$st-fr/stills/$shot.png" "$st-en/stills/$shot.png" \
    && touch "$st-fr/.remontage" && echo "$st $shot $(date +%H:%M)" >> fixes.done || echo "FIX FAILED $st $shot"
done < fixes.running
rm -f fixes.running
