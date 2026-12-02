#!/usr/bin/env bash
set -Eeuo pipefail
if [[ -z ${DBUS_SESSION_BUS_ADDRESS:-} ]]; then
  exec dbus-run-session -- "$0"
fi
cd -- "$(dirname -- "$0")"
xset s off
xset -dpms || true
xset s noblank
wm='' browser=''
cleanup() {
  trap - EXIT TERM INT
  [[ -z $browser ]] || kill "$browser" 2>/dev/null || true
  [[ -z $wm ]] || kill "$wm" 2>/dev/null || true
  wait 2>/dev/null || true
}
trap cleanup EXIT
trap 'exit 0' TERM INT
# No desktop panel, file manager or terminal autostart.
openbox &
wm=$!
./browser.sh &
browser=$!
# A lost window manager or supervisor restarts the complete screen via systemd.
wait -n "$wm" "$browser"
exit 1
