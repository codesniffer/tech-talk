#!/bin/sh
set -eu
cd "$(dirname "$0")"
export PATH="$HOME/.local/bin:/opt/homebrew/bin:/usr/local/bin:$PATH"
if ! command -v uv >/dev/null; then
  if ! command -v python3 >/dev/null; then
    echo "Install uv at https://docs.astral.sh/uv/getting-started/installation/ then reopen this launcher."
    read -r answer
    exit 1
  fi
  if [ ! -x .bootstrap/bin/uv ]; then
    echo "Installing uv in this lab folder…"
    python3 -m venv .bootstrap
    .bootstrap/bin/python -m pip install uv
  fi
  export PATH="$PWD/.bootstrap/bin:$PATH"
fi
exec uv run --locked bridge.py "$@"
