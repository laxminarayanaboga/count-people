#!/bin/bash
# ─────────────────────────────────────────────
#  run.sh — quick launcher
#  Edit RTSP_URL below with your camera's URL,
#  then: bash run.sh
#
#  To find your camera first: bash run.sh --find
# ─────────────────────────────────────────────

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
VENV="$SCRIPT_DIR/.venv"
PYTHON="$VENV/bin/python"

# Auto-install if venv missing
if [ ! -f "$PYTHON" ]; then
  echo "Dependencies not installed. Running install.sh first…"
  bash "$SCRIPT_DIR/install.sh"
fi

# -- find mode: discover the camera's RTSP URL
if [ "$1" = "--find" ]; then
  shift
  exec "$PYTHON" "$SCRIPT_DIR/find_camera.py" "$@"
fi

# Load credentials from .env if it exists
if [ -f "$SCRIPT_DIR/.env" ]; then
  source "$SCRIPT_DIR/.env"
fi

# RTSP_URL can be set in .env, or override here
# Example: rtsp://user:password@192.168.0.37:554/live/ch0
if [ -z "$RTSP_URL" ]; then
  echo "Error: RTSP_URL is not set."
  echo "Create a .env file with: RTSP_URL=rtsp://user:pass@ip:554/live/ch0"
  echo "Or run: bash run.sh --find"
  exit 1
fi

# How often to record a data point (seconds)
INTERVAL=60

# Output folder
OUTPUT="output"

echo "Starting people counter…"
echo "   Source  : $RTSP_URL"
echo "   Interval: every ${INTERVAL}s"
echo "   Output  : ./$OUTPUT/"
echo ""
echo "Press Ctrl+C to stop."
echo ""

exec "$PYTHON" "$SCRIPT_DIR/people_counter.py" "$RTSP_URL" \
  --interval "$INTERVAL" \
  --output "$OUTPUT" \
  --sample 15
