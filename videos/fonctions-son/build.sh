#!/usr/bin/env bash
# "10 fonctions = 1 son": the functions are evaluated as audio AND drawn.
set -euo pipefail
cd "$(dirname "$0")"
python3 functions.py build
node ../../tools/render.js . video build/silent.mp4 30
ffmpeg -y -v error -i build/silent.mp4 -i build/audio.wav -c:v copy -c:a aac -b:a 192k -shortest -movflags +faststart fonctions-son.mp4
echo "OK -> fonctions-son.mp4"
