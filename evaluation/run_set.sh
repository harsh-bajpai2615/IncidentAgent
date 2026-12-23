#!/bin/sh
# usage: evaluation/run_set.sh <results folder> <incident>...   runs a frozen copy of the agent, so edits made meanwhile do not mix in
set -e
root="$(cd "$(dirname "$0")/.." && pwd)"
out="$root/$1"; shift
copy="$(mktemp -d)"
cp -R "$root/agent" "$copy/"
mkdir -p "$out"
cd "$copy"
for name in "$@"; do python3 -m agent "$root/workspaces/$name" --out "$out" || echo "$name FAILED"; done
