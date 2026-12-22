#!/usr/bin/env python3
"""Stop hook: keep Claude from ending its turn while the tests fail.

Exit code 2 blocks the stop and sends stderr back to Claude.
"""
import os
import subprocess
import sys

# Must stay below the hook timeout in settings.json: a hook that times out
# there does not block the stop.
TEST_TIMEOUT_SECONDS = 100

project_dir = os.environ.get("CLAUDE_PROJECT_DIR") or os.getcwd()

try:
    result = subprocess.run(
        [sys.executable, "-m", "unittest", "-q"],
        cwd=project_dir,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        errors="replace",
        timeout=TEST_TIMEOUT_SECONDS,
    )
except subprocess.TimeoutExpired:
    print(f"Tests did not finish within {TEST_TIMEOUT_SECONDS}s.", file=sys.stderr)
    sys.exit(2)

if result.returncode != 0:
    print(
        "Tests are failing (python3 -m unittest -q). Fix them before ending your turn.\n\n"
        + result.stdout[-4000:],
        file=sys.stderr,
    )
    sys.exit(2)
