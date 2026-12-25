#!/bin/sh
STAMP="$HOME/.config/.j716f-kscreen-200pct-done"
[ -f "$STAMP" ] && exit 0
sleep 2
if command -v kscreen-doctor >/dev/null 2>&1; then
  kscreen-doctor output.DSI-1.mode.2560x1600@90 output.DSI-1.scale.2 output.DSI-1.rotation.normal >/dev/null 2>&1 || \
  kscreen-doctor output.DSI-1.scale.2 output.DSI-1.rotation.normal >/dev/null 2>&1 || true
  touch "$STAMP"
fi
