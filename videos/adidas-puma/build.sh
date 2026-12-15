#!/usr/bin/env bash
# Build the final video: visuals (canvas + Playwright) + synthesized soundtrack.
# Requires: node + playwright (chromium), python3 + numpy + scipy, ffmpeg.
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p build
node render.js events build/events.json
python3 music.py build/events.json build/music.wav
node render.js video build/silent.mp4 30
ffmpeg -y -v error -i build/silent.mp4 -i build/music.wav -c:v copy -c:a aac -b:a 192k -shortest -movflags +faststart adidas-puma.mp4
echo "OK -> adidas-puma.mp4"
