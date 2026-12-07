#!/usr/bin/env bash
# Rabies Tracker: download base models and build the project models.
#
# Run from the project root:   bash ollama/setup_models.sh
#
# To try the bite model under a different name first (so you do not overwrite
# an existing bite-llava on your PC):   BITE_NAME=bite-llava-test bash ollama/setup_models.sh
set -euo pipefail

BITE_NAME="${BITE_NAME:-bite-llava}"

if ! command -v ollama >/dev/null 2>&1; then
  echo "Ollama is not installed. Install the latest version from https://ollama.com/download first."
  exit 1
fi
echo "Ollama version: $(ollama --version)"

if ! ollama list >/dev/null 2>&1; then
  echo "Cannot reach the Ollama server."
  echo "Linux/WSL: sudo systemctl start ollama   (or run 'ollama serve' in another terminal)"
  echo "Windows/macOS: open the Ollama app."
  exit 1
fi

cd "$(dirname "$0")"

echo "==> 1/2  Downloading base models (several GB; safe to re-run if interrupted)"
ollama pull gemma3:4b
ollama pull llava:v1.6

echo "==> 2/2  Building the project models from the Modelfiles"
ollama create rabies-bot -f Modelfile.rabiesbot
ollama create rabies-ocr -f Modelfile.rabiesocr
ollama create "$BITE_NAME" -f Modelfile.bitellava

echo "==> Done. Installed models:"
ollama list
