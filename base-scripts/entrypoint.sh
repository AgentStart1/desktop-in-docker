#!/bin/bash
set -eu

cd "$HOME"
bash ./bin/check-directories.sh "$HOME" log/supervisor run \
    .desktop-in-docker .cache/mozilla/firefox .mozilla/firefox "$@"
exec ./bin/start-supervisord.sh
