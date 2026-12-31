#!/usr/bin/env bash
set -euo pipefail
python3 ml/download_models.py --embeddings --whisper --print-ollama
