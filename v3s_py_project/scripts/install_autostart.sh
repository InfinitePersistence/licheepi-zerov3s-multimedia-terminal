#!/bin/sh

set -e

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
INIT_SCRIPT="$SCRIPT_DIR/S99v3s-ui"
TARGET="/etc/init.d/S99v3s-ui"

if [ "$(id -u)" != "0" ]; then
	echo "please run as root"
	exit 1
fi

if [ ! -f "$INIT_SCRIPT" ]; then
	echo "$INIT_SCRIPT missing"
	exit 1
fi

cp "$INIT_SCRIPT" "$TARGET"
chmod 755 "$TARGET"

echo "installed: $TARGET"
echo "start now: $TARGET start"
echo "stop:      $TARGET stop"
echo "log:       /tmp/v3s-ui.log"
