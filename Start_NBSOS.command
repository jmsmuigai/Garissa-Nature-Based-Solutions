#!/bin/bash
cd "$(dirname "$0")"
PY="/Users/james/local-ai-workspace/.venv/bin/python"
if [ ! -x "$PY" ]; then PY="python3"; fi
echo "Starting County Government of Garissa — NBSOS Portal (FastAPI)..."
"$PY" server.py
