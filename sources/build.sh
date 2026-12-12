#!/usr/bin/env bash
set -eu

cd "$(dirname "$0")/.."
exec uv run --with-requirements requirements.txt make full
