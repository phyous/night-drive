#!/bin/bash
# render.sh <blend> <total_frames> [workers] [step]  → parallel EEVEE render; step=2 renders every other frame (animation on twos)
BLEND="$1"; TOTAL="$2"; W="${3:-2}"; STEP="${4:-1}"; DIR="$(cd "$(dirname "$0")" && pwd)"
LOG="/tmp/render_$(basename "$BLEND" .blend)"
CH=$(( (TOTAL + W - 1) / W ))
for i in $(seq 0 $((W-1))); do
  S=$(( i * CH + 1 )); E=$(( (i+1) * CH )); [ $E -gt $TOTAL ] && E=$TOTAL
  if [ "$STEP" -gt 1 ]; then S=$(( S + ( (S - 1) % STEP == 0 ? 0 : STEP - (S - 1) % STEP ) )); fi
  nohup "$DIR/blender.sh" "$BLEND" -s $S -e $E -j $STEP -a > "${LOG}_$i.log" 2>&1 &
done
wait
echo "DONE $(basename "$BLEND")" >> "${LOG}_done"
