#!/usr/bin/env bash
cd "$(dirname "$0")"
if command -v python3 >/dev/null 2>&1; then
  exec python3 o2n_auto.py "$@"
elif command -v python >/dev/null 2>&1; then
  exec python o2n_auto.py "$@"
else
  echo "Python 3 is required (python3)." >&2
  exit 1
fi
