#!/usr/bin/env bash
# Stop hook: block Claude from ending its turn while the unit tests fail.
# Exit 2 tells Claude Code to keep working; stderr is fed back to Claude.

cat > /dev/null  # drain the hook's JSON payload from stdin

cd "${CLAUDE_PROJECT_DIR:-.}" || exit 1

output=$(python3 -m unittest -q 2>&1)
status=$?

if [ "$status" -ne 0 ]; then
  {
    echo "Stopping is blocked: the tests are failing (python3 -m unittest -q exited $status)."
    echo "Fix the failures before ending your turn."
    echo
    echo "$output" | tail -n 60
  } >&2
  exit 2
fi

exit 0
