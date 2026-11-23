#!/bin/sh
# Encode rendered frames + soundtrack into the deliverable.
# usage: encode.sh [audio.wav] [output.mp4]
cd "$(dirname "$0")/.."
AUDIO=${1:-work/mix_sunflower.wav}
OUT=${2:-IBW2026_SpiderVerse_Sunflower.mp4}
ffmpeg -v error -y -framerate 30 -i work/out/%05d.png -i "$AUDIO" \
  -c:v libx264 -preset slow -crf 15 -pix_fmt yuv420p -profile:v high -movflags +faststart \
  -c:a aac -b:a 320k -shortest "$OUT"
ls -la "$OUT"
