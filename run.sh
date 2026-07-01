#!/bin/zsh
# Lanceur quotidien de l'agent de veille (appelé par le planificateur).
cd "$(dirname "$0")" || exit 1
mkdir -p logs
./.venv/bin/python watcher.py >> logs/cron.log 2>&1
