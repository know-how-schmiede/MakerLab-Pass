#!/usr/bin/env bash
set -Eeuo pipefail
source /etc/makerlab-pass-kiosk/kiosk.env
child=''
cleanup() {
  trap - EXIT TERM INT
  if [[ -n $child ]]; then
    kill "$child" 2>/dev/null || true
    wait "$child" 2>/dev/null || true
  fi
}
trap cleanup EXIT
trap 'exit 0' TERM INT
reachable() {
  local options=(--silent --fail --output /dev/null --max-time 3)
  if [[ -n ${KIOSK_CLIENT_CERT:-} && -n ${KIOSK_CLIENT_KEY:-} && -n ${KIOSK_CA_BUNDLE:-} ]]; then
    options+=(--cert "$KIOSK_CLIENT_CERT" --key "$KIOSK_CLIENT_KEY" --cacert "$KIOSK_CA_BUNDLE")
  fi
  curl "${options[@]}" "$KIOSK_URL"
}
while true; do
  previous=down
  if reachable; then previous=up; fi
  # Keep Chromium's sandbox enabled, including in an unprivileged LXC.
  chromium --kiosk --no-first-run --no-default-browser-check --noerrdialogs \
    --disable-session-crashed-bubble --user-data-dir=/var/lib/makerlab-pass-kiosk/chromium "$KIOSK_URL" &
  child=$!
  while kill -0 "$child" 2>/dev/null; do
    sleep 5 &
    wait $! || true
    current=down
    if reachable; then current=up; fi
    if [[ $current != "$previous" ]]; then
      # On outage show Chromium's connection error; on recovery load the page again.
      kill "$child" 2>/dev/null || true
      break
    fi
  done
  wait "$child" 2>/dev/null || true
  child=''
  sleep 2 &
  wait $! || true
done
