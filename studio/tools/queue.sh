#!/bin/bash
# Make several stories end to end: GPU work one story after another (plus still fixes from fixes.todo between
# stories), montage of each story as soon as its media is done, and again when a fix flags it.
#   nohup bash tools/queue.sh twin wrongtext parcel > queue.log 2>&1 &
# Each story needs <story>-fr/STORY.md and <story>-en/STORY.md. Stills are made in -fr and copied to -en.
# Review each story when "STORY DONE <story>" appears: stills, voice/asr-lines.txt, contact-4s.png, asr-diff.txt.
# To fix a still afterwards: edit prompt/seed in both STORY.md, then: echo "<story> <shot>" >> fixes.todo
cd "$(dirname "$0")/.."
rm -f .gpu-loop-done
( for st in "$@"; do
    bash tools/apply-fixes.sh
    bash tools/make-media.sh "$st" fr en || { echo "MEDIA FAILED $st"; touch "$st-fr/.media-failed"; }
  done
  bash tools/apply-fixes.sh; touch .gpu-loop-done ) &
while true; do
  busy=0
  for st in "$@"; do
    if [ -f "$st-fr/.media-done" ] && { [ ! -f "$st-fr/.montaged" ] || [ -f "$st-fr/.remontage" ]; }; then
      rm -f "$st-fr/.remontage"
      for l in fr en; do bash tools/montage.sh "$st-$l" "$l" || echo "MONTAGE FAILED $st-$l"; done
      touch "$st-fr/.montaged"; echo "STORY DONE $st"; busy=1
    fi
  done
  if [ $busy = 0 ] && [ -f .gpu-loop-done ]; then
    # one last pass for fixes applied at the very end
    ls ./*-fr/.remontage >/dev/null 2>&1 || break
  fi
  sleep 20
done
wait; echo "QUEUE DONE"
