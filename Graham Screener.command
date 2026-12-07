#!/bin/zsh
# Double-click to start the Graham Screener dashboard (macOS).
# Close this window, or press Ctrl+C, to stop it.
cd "${0:A:h}" || exit 1

# Finder may not load your shell PATH; add the usual places uv is installed.
export PATH="$HOME/.local/bin:$HOME/.cargo/bin:/opt/homebrew/bin:/usr/local/bin:$PATH"

if ! command -v uv >/dev/null 2>&1; then
  echo "uv isn't installed. Install it from https://docs.astral.sh/uv/ and double-click this file again."
  read -s -k 1 "?Press any key to close this window."
  exit 1
fi

uv run python -m src.web --open
echo
read -s -k 1 "?The dashboard has stopped. Press any key to close this window."
