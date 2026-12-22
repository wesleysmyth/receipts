#!/usr/bin/env bash
# Stop hook: block the agent from ending its turn while the test suite fails.
# Runs `python3 -m unittest -q` from the project root. On failure, prints a
# JSON "block" decision so Claude Code continues the turn with the test output
# as the reason. On success, exits 0 and lets the turn end.

cd "${CLAUDE_PROJECT_DIR:-.}" || {
  printf '%s\n' '{"decision":"block","reason":"Stop hook could not cd to the project directory, so the tests could not be run. Fix the hook before ending the turn."}'
  exit 0
}

output=$(timeout 300 python3 -m unittest -q 2>&1)
status=$?

if [ "$status" -eq 0 ]; then
  exit 0
fi

# Keep the reason short: last 60 lines of test output.
tail_output=$(printf '%s\n' "$output" | tail -n 60)

reason=$(TAIL_OUTPUT="$tail_output" STATUS="$status" python3 -c '
import json, os
status = os.environ["STATUS"]
out = os.environ["TAIL_OUTPUT"]
msg = ("The test suite is failing (python3 -m unittest -q exited with "
       + status + "). Fix the code so all tests pass before ending the turn.\n\n"
       + out)
print(json.dumps({"decision": "block", "reason": msg}))
')

printf '%s\n' "$reason"
exit 0
