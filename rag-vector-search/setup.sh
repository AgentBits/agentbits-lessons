#!/usr/bin/env bash
# One command to get this lesson ready: bash setup.sh
set -euo pipefail
cd "$(dirname "$0")"

echo "1/3 Checking Python 3.11 or newer"
if ! python3 -c 'import sys; sys.exit(sys.version_info < (3, 11))' 2>/dev/null
then
  echo "    Please install Python 3.11+ from https://www.python.org/downloads/"
  exit 1
fi

echo "2/3 Making .venv and installing Qdrant's client"
if command -v uv >/dev/null 2>&1; then
  echo "    using uv"
  uv venv -q --allow-existing .venv
  uv pip install -q --python .venv/bin/python -r requirements.txt
else
  echo "    using python3 -m venv"
  python3 -m venv .venv
  .venv/bin/python -m pip install -q -r requirements.txt
fi

[ -f .env ] || cp .env.example .env
setting() {  # the value of one line in .env, or the default
  local value
  value=$(grep -s "^$1=" .env | cut -d= -f2 | cut -d' ' -f1 | tr -d '\r' \
    || true)
  echo "${value:-$2}"
}

echo "3/3 Laptop models (free, offline, about 2 GB the first time)"
if command -v ollama >/dev/null 2>&1; then
  for model in "$(setting LOCAL_MODEL llama3.2)" \
               "$(setting EMBED_MODEL all-minilm)"; do
    echo "    $model"
    ollama pull "$model" \
      || echo "    Open the Ollama app, then run: bash setup.sh"
  done
else
  echo "    Ollama isn't installed, so the lesson replays a saved real run."
  echo "    Get it free from https://ollama.com/download, then run setup again."
fi

echo
echo "Ready. Run:"
echo "  . .venv/bin/activate"
echo "  python3 main.py"
