#!/usr/bin/env bash
# Visible variant: the agent Firefox opens as a normal window on an existing
# Wayland session, with its own profile. Marionette port comes from that
# profile's user.js (set marionette.port, e.g. 2829, to run next to the
# headless seat).
#   start-visible.sh [url]   start        start-visible.sh stop   stop
# Environment: SEAT_DIR, SEAT_WAYLAND_DISPLAY (default wayland-0),
#              XDG_RUNTIME_DIR (default /run/user/$UID), SEAT_VISIBLE_URL
D="${SEAT_DIR:-$HOME/.local/share/llm-seat}"; PIDF="$D/visible.pid"
if [ "$1" = stop ]; then [ -f "$PIDF" ] && kill "$(cat "$PIDF")" 2>/dev/null; rm -f "$PIDF"; exit 0; fi
if [ -f "$PIDF" ] && kill -0 "$(cat "$PIDF")" 2>/dev/null; then echo "already running (pid $(cat "$PIDF"))"; exit 0; fi
mkdir -p "$D"
WAYLAND_DISPLAY="${SEAT_WAYLAND_DISPLAY:-wayland-0}" XDG_RUNTIME_DIR="${XDG_RUNTIME_DIR:-/run/user/$(id -u)}" \
  MOZ_ENABLE_WAYLAND=1 nohup firefox --no-remote --new-instance \
  --profile "$D/profile-visible" --marionette "${1:-${SEAT_VISIBLE_URL:-about:blank}}" >"$D/visible.log" 2>&1 &
echo $! >"$PIDF"; echo "started (pid $!)"
