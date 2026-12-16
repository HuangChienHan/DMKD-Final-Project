#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
src=output/ARGUS_5min.mp4
mix=output/music/argus-master-mix.wav
test "$(ffprobe -v error -select_streams v:0 -show_entries stream=nb_frames -of csv=p=0 "$src")" = 9000
test "$(ffprobe -v error -show_entries stream=duration -of csv=p=0 "$mix")" = 300.000000
ffmpeg -v error -y -i "$src" -i "$mix" -map 0:v:0 -map 1:a:0 -c:v copy -c:a aac -b:a 256k -movflags +faststart output/.score-updated.mp4
test "$(ffprobe -v error -show_entries format=duration -of csv=p=0 output/.score-updated.mp4)" = 300.000000
mv output/.score-updated.mp4 "$src"
