#!/bin/bash
# Headless Blender. Set BLENDER to your Blender binary; otherwise a Blender.app next to this script is used if present,
# else /Applications/Blender.app.
# Optional macOS workaround for a hung CoreAudio daemon: build libnoaudio.dylib from noaudio.c next to this script and
# use an ad-hoc signed copy of Blender.app, so the OpenAL shim can be interposed via DYLD (see README).
DIR="$(cd "$(dirname "$0")" && pwd)"
if [ -z "$BLENDER" ]; then
  BLENDER="/Applications/Blender.app/Contents/MacOS/Blender"
  [ -x "$DIR/Blender.app/Contents/MacOS/Blender" ] && BLENDER="$DIR/Blender.app/Contents/MacOS/Blender"
fi
[ -f "$DIR/libnoaudio.dylib" ] && export DYLD_INSERT_LIBRARIES="$DIR/libnoaudio.dylib"
exec "$BLENDER" -b --factory-startup -noaudio "$@"
