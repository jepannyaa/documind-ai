#!/usr/bin/env bash
# Dev helper: install system deps (Debian/Ubuntu) then run migrations.
set -euo pipefail
sudo apt-get update
sudo apt-get install -y tesseract-ocr tesseract-ocr-eng tesseract-ocr-ind
cd apps/api && uv sync --all-extras
cd ../.. && make migrate
echo "Ready. Run 'make api' and 'make web' in two terminals."
