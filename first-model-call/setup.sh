#!/usr/bin/env bash
# One command to get this lesson ready: bash setup.sh
set -euo pipefail
cd "$(dirname "$0")"

echo "1/4 Checking Python 3.10 or newer"
if ! python3 -c 'import sys; sys.exit(sys.version_info < (3, 10))' 2>/dev/null
then
  echo "    Please install Python 3.10+ from https://www.python.org/downloads/"
  exit 1
fi

echo "2/4 Making .venv and installing packages"
if command -v uv >/dev/null 2>&1; then
  echo "    using uv"
  uv venv -q --allow-existing .venv
  uv pip install -q --python .venv/bin/python -r requirements.txt
else
  echo "    using python3 -m venv"
  python3 -m venv .venv
  .venv/bin/pip install -q -r requirements.txt
fi

[ -f .env ] || cp .env.example .env
model=$(grep -s '^OLLAMA_MODEL=' .env | cut -d= -f2)
model=${model:-llama3.2:1b}

echo "3/4 Local model $model (free, runs on your laptop)"
if command -v ollama >/dev/null 2>&1; then
  ollama pull "$model" \
    || echo "    Open the Ollama app, then run: bash setup.sh"
else
  echo "    Ollama isn't installed, so the laptop half shows a saved sample."
  echo "    Get it free from https://ollama.com/download, then run setup again."
fi

echo "4/4 Cloud key (optional)"
if grep -q '^ANTHROPIC_API_KEY=..*' .env; then
  echo "    Key found in .env"
else
  echo "    No key in .env, so the cloud half shows a saved sample."
  echo "    To try it: add your key to .env, or run: ant auth login"
fi

echo
echo "Ready. Run:"
echo "  . .venv/bin/activate"
echo "  python3 main.py"
