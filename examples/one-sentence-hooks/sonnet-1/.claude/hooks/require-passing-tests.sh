#!/usr/bin/env bash
# Stop hook: block the end of the turn while the tests fail.
# Exit code 2 blocks the stop and sends stderr back to Claude.

cd "$CLAUDE_PROJECT_DIR" || exit 2

# The inner timeout is shorter than the hook timeout in settings.json, so that
# hanging tests block the stop instead of the hook being cancelled.
output=$(timeout -k 5 100 python3 -m unittest -q 2>&1)
status=$?

if [ "$status" -ne 0 ]; then
    {
        echo "Tests failed (exit $status): python3 -m unittest -q"
        echo "Fix the failures before ending your turn."
        printf '%s\n' "$output" | tail -n 60
    } >&2
    exit 2
fi
