#!/bin/bash
set -eu

base=$1
shift
for path in "$@"; do
    directory="$base/$path"
    if [[ ! -d "$directory" || ! -w "$directory" || ! -x "$directory" ]]; then
        echo "Directory missing or not writable by UID $(id -u), GID $(id -g): $directory. Check the mount and its permissions." >&2
        exit 1
    fi
done
