#!/bin/sh
# Stop hook: exit code 2 blocks the end of the turn and sends stderr to Claude.
# stop_hook_active is deliberately ignored, so a retry is checked again.
cd "$CLAUDE_PROJECT_DIR" || { echo "Cannot enter the project directory." >&2; exit 2; }

if ! output=$(python3 -m unittest -q 2>&1); then
    printf 'Tests are failing (python3 -m unittest -q). Fix them before ending your turn.\n\n%s\n' "$output" >&2
    exit 2
fi
