#!/bin/sh
set -eu

# Webtop starts as root and assigns abc its runtime IDs in /init.
if [ -n "${SUPERVISOR_USER:-}" ]; then
    uid=$(id -u "$SUPERVISOR_USER")
    gid=$(id -g "$SUPERVISOR_USER")
else
    id abc >/dev/null
    uid=${PUID:-$(id -u abc)}
    gid=${PGID:-$(id -g abc)}
fi
case "$uid:$gid" in
    *[!0-9:]*|*:*:*|:*|*:) echo "Invalid volume owner" >&2; exit 1 ;;
esac

# Only the init service mounts project volumes here. Never walk HOME.
for volume in /managed/*; do
    [ -d "$volume" ] && [ ! -L "$volume" ] || exit 1
    marker="$volume/.desktop-owner-v1"
    if [ -d "$marker" ] && [ ! -L "$marker" ] &&
       [ "$(stat -c %u:%g "$volume")" = "$uid:$gid" ] &&
       [ "$(stat -c %u:%g "$marker")" = "$uid:$gid" ]; then
        continue
    fi
    echo "Initializing $volume for $uid:$gid"
    # Do not follow symlinks. Record completion only after the walk succeeds.
    if [ -e "$marker" ] || [ -L "$marker" ]; then
        rmdir "$marker"
    fi
    chown -hR "$uid:$gid" "$volume"
    mkdir "$marker"
    chown -h "$uid:$gid" "$marker"
done
