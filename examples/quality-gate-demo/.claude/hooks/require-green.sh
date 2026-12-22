#!/bin/bash
# Sentinel-gated Stop hook: blocks ending the turn while checks fail. Works in Claude Code and Copilot CLI.
# Active only when .claude/gate-on exists. That file also holds the count of blocked stops.
# Toggle: /quality-gate on|off
set -u
cap=8   # blocked stops per turn before it gives up
root="${CLAUDE_PROJECT_DIR:-$(pwd)}"
gate="$root/.claude/gate-on"
{ [ -f "$gate" ] && [ ! -L "$gate" ]; } || exit 0   # it gets written to, so never through a symlink
cd "$root" || exit 0
input=""; [ -t 0 ] || input="$(cat)"
log="$(mktemp)"
trap 'rm -f "$log"' EXIT
# Braces: `!` and the redirect must cover the whole check chain, not just its first command.
if ! { python3 -m unittest -q; } >"$log" 2>&1; then
  n="$(head -c 8 "$gate")"
  [[ "$n" =~ ^[1-9][0-9]{0,3}$ ]] || n=0   # never do arithmetic on unchecked text
  grep -q '"stop_hook_active": *true' <<<"$input" || n=0   # a new turn starts a new count
  n=$((n + 1))
  if [ "$n" -gt "$cap" ]; then
    : >"$gate"
    echo "{\"systemMessage\": \"quality-gate: checks still failing after $cap blocked stops. This work is NOT done.\"}"
    exit 0
  fi
  echo "$n" >"$gate"
  msg="quality-gate: checks failing - fix before stopping, or run /quality-gate off. (block $n of $cap)"
  [ "$n" -lt "$cap" ] || msg="$msg Last block: if you can't fix this, end by saying that the checks fail and the work is not done."
  # Both agents block on this JSON. Exit code 2 blocks only Claude Code: Copilot CLI prints it and lets the turn end.
  tail -40 "$log" | jq -Rs --arg msg "$msg" '{decision: "block", reason: ($msg + "\n" + .)}' && exit 0
  { echo "$msg"; tail -40 "$log"; } >&2   # no jq
  exit 2
fi
: >"$gate"
exit 0
