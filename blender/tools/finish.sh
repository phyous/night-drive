#!/bin/bash
# finish.sh : as each render completes → encode (per-video look) → rebuild manifest → batched deploy
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"; T=$ROOT/blender/tools
for pair in "ninety_nine:ninety-nine-miles" "louder:louder-than-the-music" "last_time:last-time" "still_think:still-think-about-it"; do
  blend=${pair%%:*}; slug=${pair##*:}
  while [ ! -f /tmp/render_${blend}_done ]; do sleep 30; done
  echo "$(date +%T) encoding $slug"; "$T/encode.sh" $slug
  python3 "$ROOT/site/build_site.py"
  python3 "$ROOT/deploy/deploy.py" | tail -3
  echo "$(date +%T) LIVE $slug"
done
echo "$(date +%T) ALL DONE"
