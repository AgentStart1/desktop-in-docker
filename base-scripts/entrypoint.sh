#!/bin/bash
set -eu

# Bind mounts under HOME belong to the caller. Never repair ownership at startup.
cd "$HOME"
if [[ ! -d log/supervisor || ! -w log/supervisor || ! -x log/supervisor ]]; then
    echo "Make $HOME/log/supervisor writable by UID $(id -u) on the host before starting the desktop." >&2
    exit 1
fi
exec ./bin/start-supervisord.sh
