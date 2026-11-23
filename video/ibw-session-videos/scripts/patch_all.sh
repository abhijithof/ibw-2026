#!/bin/bash
# Add intro/outro stings to every rendered session video in place (picture stream-copied).
cd C:/Users/USER/ibw-session-videos
B="E:/IBW 2026 CONFERENCE/YouTube Session Videos"
python scripts/finish_av.py "work/patch/16 - IBW Closing by Hashed Emergent Team.mp4" "$B/Day 2 - Infinity Stage/16 - IBW Closing by Hashed Emergent Team.mp4" --intro audio/logo_intro.wav
for f in "$B"/Day\ 2\ -\ Infinity\ Stage/[01][0-9]\ -\ *.mp4 "$B"/Day\ 1\ -\ Infinity\ Stage/[01][0-9]\ -\ *.mp4; do
  case "$f" in *16\ -\ IBW\ Closing*) continue;; esac
  case "$f" in *"Day 2"*/15\ -\ *) python scripts/finish_av.py "$f" "$f" --head work/patch/head15.mp4 --cut 10 ;;
    *) python scripts/finish_av.py "$f" "$f" ;; esac || echo "FAILED $f"
done
echo ALL PATCHED
