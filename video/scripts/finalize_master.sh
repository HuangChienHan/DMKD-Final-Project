#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
file=output/ARGUS_5min.mp4
rate=$(ffprobe -v error -select_streams a:0 -show_entries stream=sample_rate -of csv=p=0 "$file")
if [[ -n "$rate" ]]; then
  # Cap only the final AAC packet duration. Preserve every encoded packet.
  ffmpeg -v error -y -i "$file" -c copy -bsf:a "setts=duration=min(DURATION\,$((rate*300))-PTS)" -movflags +faststart output/.master-timed.mp4
  [[ "$(ffprobe -v error -show_entries format=duration -of csv=p=0 output/.master-timed.mp4)" == "300.000000" ]]
  mv output/.master-timed.mp4 "$file"
fi
