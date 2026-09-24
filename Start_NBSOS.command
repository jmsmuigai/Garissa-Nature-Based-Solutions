#!/bin/bash
# Double-click on macOS to start the Garissa NBSOS platform at http://localhost:8000
cd "$(dirname "$0")"
if [ ! -f .env ] && [ ! -f ../.env ]; then echo "Tip: copy .env.example to .env and add your GEMINI_API_KEY to enable the AI features."; fi
python3 server.py
