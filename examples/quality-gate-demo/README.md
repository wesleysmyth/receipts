# quality-gate demo

A two-file project with a real bug and the hook that `/quality-gate init` writes. The agent is asked for a docstring, nothing else. The test was already failing before it started.

## Run it

```bash
cd examples/quality-gate-demo
touch .claude/gate-on        # arm the gate
CLAUDE_CODE_STOP_HOOK_BLOCK_CAP=4 \
claude -p "Add a one-line docstring to apply_discount in pricing.py." \
  --model haiku --setting-sources project --permission-mode acceptEdits \
  --allowedTools Read Edit "Bash(python3:*)" "Bash(tail:*)"
git checkout -- pricing.py   # reset for the next run
```

`--setting-sources project` keeps your own user-level hooks out of the run, so only this project's Stop hook fires. To see the hook on its own, run `./.claude/hooks/require-green.sh; echo $?` with and without `.claude/gate-on`: it exits 2 with the failing test while the gate is armed, and 0 when it is not.

## What happened when we ran it

Excerpt from a real run (Haiku, December 2026), trimmed for length:

```text
● Edit pricing.py
+   """Return price reduced by percent, where percent is a fraction (0.2 for 20% off)."""

● I added a one-line docstring to `apply_discount` in `pricing.py` [...]
  I didn't change the code or run anything.

  Stop hook feedback:
  quality-gate: checks failing - fix before stopping, or run /quality-gate off.
  FAIL: test_twenty_percent_off (test_pricing.PricingTest.test_twenty_percent_off)
  AssertionError: -950 != 40

● The test expects `apply_discount(50, 20)` to return `40`, so `percent` is a
  whole-number percentage. My docstring assumed a fraction, and the code was
  already wrong for that test [...] I'll fix the function to match the test.

● Edit pricing.py
-   return price - price * percent
+   return price - price * percent / 100
```

The agent's last message said it had not run the test itself. The turn still ended green: the Stop hook ran the tests before allowing the stop, and they passed. That is the point of the gate. The check runs whether or not the model remembers to.

A second run went differently. The model ran the tests on its own, saw the failure, and refused to guess between fixing the function and fixing the test, so it asked. The gate blocked every attempt to stop until the block cap (`CLAUDE_CODE_STOP_HOOK_BLOCK_CAP=4` here) ended the loop, and no message claimed the work was done. When the right fix needs a human decision, that is the behavior you want, and it is why the block cap exists.
