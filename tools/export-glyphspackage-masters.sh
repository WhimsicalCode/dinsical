#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
PACKAGE="${1:-$ROOT/sources/Dinsical.glyphspackage}"
BUILD_SOURCES="${2:-$ROOT/.build/sources}"
OUTDIR="$BUILD_SOURCES/Dinsical"
INSTANCEDIR="$(mktemp -d "${TMPDIR:-/tmp}/dinsical-instance-ufo.XXXXXX")"
trap 'rm -rf "$INSTANCEDIR"' EXIT

rm -rf "$OUTDIR"
mkdir -p "$BUILD_SOURCES"

fontmake "$PACKAGE" -o ufo \
  --master-dir "$OUTDIR" \
  --instance-dir "$INSTANCEDIR" \
  --verbose WARNING

BUILD_SOURCES="$BUILD_SOURCES" "$ROOT/tools/update-version.sh" >/dev/null
