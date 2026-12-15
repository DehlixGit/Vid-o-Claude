#!/usr/bin/env bash
# Build one video: ./tools/build.sh videos/<name> [semitones] [groove|intense]
# Requires: node + playwright (chromium), python3 + numpy + scipy, ffmpeg.
set -euo pipefail
DIR="$1"; KEY="${2:-0}"; STYLE="${3:-groove}"; NAME="$(basename "$DIR")"
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
B="$DIR/build"; mkdir -p "$B"
node "$ROOT/tools/render.js" "$DIR" events "$B/events.json"
# House rule: every video lasts between 1:00 and 1:10.
python3 -c "import json,sys; t=json.load(open(sys.argv[1]))['total']; print(f'duration {t:.1f}s'); sys.exit(0 if 60<=t<=70 else 'duration must be 60-70 s')" "$B/events.json"
python3 "$ROOT/tools/music.py" "$B/events.json" "$B/music.wav" "$KEY" "$STYLE"
node "$ROOT/tools/render.js" "$DIR" video "$B/silent.mp4" 30
ffmpeg -y -v error -i "$B/silent.mp4" -i "$B/music.wav" -c:v copy -c:a aac -b:a 192k -shortest -movflags +faststart "$DIR/$NAME.mp4"
echo "OK -> $DIR/$NAME.mp4"
