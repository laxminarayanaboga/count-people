#!/bin/bash
# ─────────────────────────────────────────────
#  install.sh — set up dependencies on Mac
# ─────────────────────────────────────────────
set -e

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
VENV="$SCRIPT_DIR/.venv"

echo "============================================"
echo "  House People Counter — Setup"
echo "============================================"

# Check Python 3
if ! command -v python3 &>/dev/null; then
  echo "Python 3 not found. Install it from https://www.python.org/"
  exit 1
fi
echo "Python: $(python3 --version)"

# Create virtual environment if it doesn't exist
if [ ! -d "$VENV" ]; then
  echo ""
  echo "Creating virtual environment at .venv …"
  python3 -m venv "$VENV"
fi

# Install packages into the venv
echo ""
echo "Installing Python packages…"
"$VENV/bin/pip" install --upgrade pip --quiet
"$VENV/bin/pip" install ultralytics opencv-python matplotlib --quiet

echo ""
echo "All dependencies installed!"
echo ""
echo "Next steps:"
echo "  1. Find your camera's RTSP URL:"
echo "        bash run.sh --find"
echo "     or: .venv/bin/python find_camera.py"
echo ""
echo "  2. Edit run.sh and set your RTSP_URL, then:"
echo "        bash run.sh"
echo ""
echo "  Or run directly:"
echo "        .venv/bin/python people_counter.py \"rtsp://admin:password@<ip>:554/stream1\""
echo "============================================"
