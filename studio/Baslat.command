#!/bin/zsh
cd -- "${0:A:h}"
export TUTAR_PORT="${TUTAR_PORT:-8732}"
exec python3 -B studio.py
