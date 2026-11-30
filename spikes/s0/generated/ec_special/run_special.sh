#!/usr/bin/env bash
# Run from this folder (Linux/macOS, or Git Bash on Windows with CLI on PATH or EC_CLI set).
set -euo pipefail
cd "$(dirname "$0")"
CLI="${EC_CLI:-effectcraft-cli}"
"$CLI" --version
s=$(date +%s.%N); "$CLI" script build.jsx --save-as special.ecproj; e=$(date +%s.%N)
echo "build: $(echo "$e - $s" | bc) s"
s=$(date +%s.%N); "$CLI" render special.ecproj --comp Special --out special.mp4; e=$(date +%s.%N)
echo "render: $(echo "$e - $s" | bc) s"
