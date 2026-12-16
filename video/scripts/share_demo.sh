#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
ffmpeg -v error -y -ss 195 -i output/ARGUS_5min.mp4 -t 90 -map 0:v -map 0:a \
 -vf 'setpts=N/(30*TB),fps=30:round=up' -fps_mode cfr -r 30 \
 -c:v libx264 -pix_fmt yuv420p -profile:v high -preset fast -crf 16 -c:a aac -b:a 256k \
 -movflags +faststart output/ARGUS_90sec-share.mp4
