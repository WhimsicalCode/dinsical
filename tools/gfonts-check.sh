#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")/.."
FONT="fonts/ttf/Dinsical[slnt,wght].ttf"

if [[ ! -f "$FONT" ]]; then
  echo "Error: font not found at $FONT"
  echo "Run make full first."
  exit 1
fi

fontspector --profile googlefonts --html .build/googlefonts.html "$FONT"
