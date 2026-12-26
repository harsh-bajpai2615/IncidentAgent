#!/bin/sh
set -e
cd "$(dirname "$0")"
MODEL="${INCIDENT_MODEL:-qwen3.5:9b}"
command -v ollama >/dev/null || { echo "Install Ollama from https://ollama.com first"; exit 1; }
curl -sf http://127.0.0.1:11434/api/tags >/dev/null || { echo "Start Ollama first: ollama serve"; exit 1; }
ollama list | grep -q "$MODEL" || ollama pull "$MODEL"
python3 -m unittest -q
if [ "$1" = desk ]; then
  [ -d workspaces ] || python3 -m testbed
  exec python3 -m agent.desk
fi
[ $# -gt 0 ] && exec python3 -m agent "$@"
python3 -m testbed D06
python3 -m agent workspaces/D06
