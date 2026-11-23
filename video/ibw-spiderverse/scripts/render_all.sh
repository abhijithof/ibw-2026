#!/bin/sh
# Render all output frames in 4 parallel workers.
cd "$(dirname "$0")"
N=1635; K=4; S=$(( (N + K - 1) / K ))
for w in 0 1 2 3; do
  a=$(( w * S )); b=$(( a + S - 1 )); [ $b -ge $N ] && b=$(( N - 1 ))
  OMP_NUM_THREADS=3 python render.py $a $b > ../work/render_$w.log 2>&1 &
done
wait
ls ../work/out | wc -l
