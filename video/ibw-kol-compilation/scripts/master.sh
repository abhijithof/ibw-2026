#!/bin/sh
# raw render -> -14 LUFS / -1 dBTP social master
set -e
cd "$(dirname "$0")/.."
IN=video/out/raw.mkv
OUTDIR="$HOME/Downloads/IBW2026_KOL_Compilation"
NAME=${1:-IBW2026_KOL_Compilation.mp4}
mkdir -p "$OUTDIR"
J=$(ffmpeg -hide_banner -i $IN -vn -af loudnorm=I=-14:TP=-1:LRA=11:print_format=json -f null - 2>&1 | sed -n '/^{/,/^}/p')
g() { echo "$J" | python -c "import json,sys;print(json.load(sys.stdin)['$1'])"; }
LN="loudnorm=I=-14:TP=-1:LRA=11:measured_I=$(g input_i):measured_TP=$(g input_tp):measured_LRA=$(g input_lra):measured_thresh=$(g input_thresh):offset=$(g target_offset):linear=true"
ffmpeg -v error -y -i $IN -c:v libx264 -crf 16 -preset slow -profile:v high -pix_fmt yuv420p -movflags +faststart \
  -af "$LN,aresample=48000" -c:a aac -b:a 320k "$OUTDIR/$NAME"
ffmpeg -hide_banner -i "$OUTDIR/$NAME" -vn -af ebur128=peak=true -f null - 2>&1 | grep -E "^\s+(I|Peak):"
