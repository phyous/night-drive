#!/bin/bash
# queue.sh <wait_marker|-> <blend> <frames> [step] : wait for a previous render's done-marker, then render this one
DIR="$(cd "$(dirname "$0")" && pwd)"
[ "$1" != "-" ] && while [ ! -f "$1" ]; do sleep 20; done
"$DIR/render.sh" "$2" "$3" 2 "${4:-1}"
