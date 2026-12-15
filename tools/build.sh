#!/usr/bin/env bash
# Build one video: ./tools/build.sh videos/<name> [semitones]
# Requires: node + playwright (chromium), python3 + numpy + scipy, ffmpeg.
set -euo pipefail
DIR="$1"; KEY="${2:-0}"; NAME="$(basename "$DIR")"
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
B="$DIR/build"; mkdir -p "$B"
node "$ROOT/tools/render.js" "$DIR" events "$B/events.json"
python3 "$ROOT/tools/music.py" "$B/events.json" "$B/music.wav" "$KEY"
node "$ROOT/tools/render.js" "$DIR" video "$B/silent.mp4" 30
ffmpeg -y -v error -i "$B/silent.mp4" -i "$B/music.wav" -c:v copy -c:a aac -b:a 192k -shortest -movflags +faststart "$DIR/$NAME.mp4"
echo "OK -> $DIR/$NAME.mp4"
