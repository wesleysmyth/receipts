#!/bin/bash
# Sentinel-gated Stop hook: blocks ending the turn while checks fail.
# Active only when .claude/gate-on exists. Toggle: /quality-gate on|off
set -u
root="${CLAUDE_PROJECT_DIR:-$(pwd)}"
[ -f "$root/.claude/gate-on" ] || exit 0
cd "$root" || exit 0
log="$(mktemp)"
if ! python3 -m unittest -q >"$log" 2>&1; then
  echo "quality-gate: checks failing - fix before stopping, or run /quality-gate off." >&2
  tail -40 "$log" >&2
  rm -f "$log"
  exit 2
fi
rm -f "$log"
exit 0
