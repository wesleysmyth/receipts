#!/usr/bin/env python3
"""Stop hook: refuse to let Claude end its turn while the unit tests fail.

Runs `python3 -m unittest -q` in the project root. If the run fails (non-zero
exit, timeout, or cannot start), the hook returns a "block" decision so Claude
keeps working, with the tail of the test output as the reason.
"""
import json
import os
import subprocess
import sys

TEST_COMMAND = ["python3", "-m", "unittest", "-q"]
TIMEOUT_SECONDS = 240
MAX_OUTPUT_LINES = 60


def main() -> int:
    # Hook input arrives on stdin as JSON; we don't need it, but drain it safely.
    try:
        sys.stdin.read()
    except Exception:
        pass

    project_dir = os.environ.get("CLAUDE_PROJECT_DIR") or os.getcwd()

    try:
        result = subprocess.run(
            TEST_COMMAND,
            cwd=project_dir,
            capture_output=True,
            text=True,
            timeout=TIMEOUT_SECONDS,
        )
        output = (result.stdout or "") + (result.stderr or "")
        failed = result.returncode != 0
        status = f"exit code {result.returncode}"
    except subprocess.TimeoutExpired as exc:
        output = (exc.stdout or "") if isinstance(exc.stdout, str) else ""
        output += (exc.stderr or "") if isinstance(exc.stderr, str) else ""
        failed = True
        status = f"timed out after {TIMEOUT_SECONDS}s"
    except OSError as exc:
        output = str(exc)
        failed = True
        status = "could not start"

    if not failed:
        return 0

    lines = output.strip().splitlines()
    tail = "\n".join(lines[-MAX_OUTPUT_LINES:]) or "(no output)"
    reason = (
        f"Tests are failing ({' '.join(TEST_COMMAND)}: {status}). "
        "Fix the failing tests before finishing.\n\n"
        f"{tail}"
    )
    print(json.dumps({"decision": "block", "reason": reason}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
