---
name: quality-gate
description: Scaffold a deterministic per-project quality gate for Claude Code or Copilot CLI - a Stop hook that blocks ending the turn while project checks fail, sentinel-toggled for goal runs and autonomous work. A hook runs every time; an instruction can be skipped.
disable-model-invocation: true
---

# Quality Gate

Prose asks a model to verify; a Stop hook runs the checks itself and blocks the stop while they fail. This skill wires that gate into the CURRENT project only - global hooks stay untouched.

In Copilot CLI, follow the steps as written: it reads `.claude/settings.json` too, and the script blocks both agents. Copilot skips the hook in a folder it doesn't trust (with `-p`, add `--trust-folder`).

In Gemini CLI, follow [references/gemini-cli.md](references/gemini-cli.md) instead: the hook event, the paths and the limit on blocked turns are different.

## Modes

| Invocation | Effect |
|-----------|--------|
| `/quality-gate init` | Scaffold hook script + settings wiring for this project |
| `/quality-gate on` | Activate (`touch .claude/gate-on`) |
| `/quality-gate off` | Deactivate (`rm -f .claude/gate-on`) |
| `/quality-gate status` | Show sentinel state, wiring, and last check result |

## init procedure

1. **Detect the check command.** Priority: `package.json` scripts (`test`, then `lint`+`typecheck`), `Makefile` `test` target, `pyproject.toml`/`pytest.ini` (`pytest -q`), `Cargo.toml` (`cargo test -q`), `go.mod` (`go test ./...`). Multiple hits: chain with `&&`. Nothing found: stop and ask; a gate with no check is theater.
2. **Write `.claude/hooks/require-green.sh`** (replace `<CHECK_COMMAND>`):

   ```bash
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
   # Braces: the ! and the redirect must cover the whole check chain, not just its first command.
   if ! { <CHECK_COMMAND>; } >"$log" 2>&1; then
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
   ```

3. **Wire into project settings** - merge, never overwrite. If `.claude/settings.json` exists, use `jq` to append; otherwise create:

   ```json
   {
     "hooks": {
       "Stop": [
         {
           "matcher": "*",
           "hooks": [
             { "type": "command", "timeout": 600, "command": "$CLAUDE_PROJECT_DIR/.claude/hooks/require-green.sh" }
           ]
         }
       ]
     }
   }
   ```

   Keep `timeout` (seconds) well above what the checks take: a hook that times out lets the turn end. Copilot CLI's default is only 30.

4. `chmod +x .claude/hooks/require-green.sh`; add `.claude/gate-on` to `.gitignore`.
5. **Verify, then paste proof:** run the script directly on failing checks, once with the sentinel present and once absent; paste both outputs. Armed, it prints `"decision": "block"` and the failure; disarmed, it prints nothing. Both exit 0. An exit code of 2 when armed means `jq` is missing or the script has a syntax error, and Copilot CLI would not be blocked.

## Pairing with goal runs

- `/goal` conditions still carry their own cap clause ("or stop after 25 turns and paste the failures") - the goal judge only reads the transcript.
- The gate is the deterministic layer under it: while `gate-on` exists, red checks block the stop whatever the model claims, up to 8 times in one turn.
- **At the cap it lets go.** The last block tells the model to say the work is not done, and the gate stays armed for the next turn. With `-p` the exit code is still 0, so a pipeline must run the checks itself.
- The script counts for itself because Claude Code's own cap (`CLAUDE_CODE_STOP_HOOK_BLOCK_CAP`, 8) starts over whenever the model calls a tool: a stuck agent that keeps re-running the tests would never be released. To allow more than 8, raise `cap` and that variable together. Copilot CLI ends the turn after 8 on its own. If you change the script, [stuck_agent.py](https://github.com/wesleysmyth/receipts/blob/main/tools/stuck_agent.py) shows whether it still lets go in Claude Code; it uses no tokens.
- Escape hatches: `/quality-gate off`, or delete `.claude/gate-on`.

## When NOT to use

- Non-code projects or repos without a real check command.
- As a global hook. Per-project opt-in only.
- As protection from an agent that would tamper with it. The gate catches forgetting. An agent that can edit the project can also delete or empty `gate-on` (emptying it resets the block count) or change the hook, and nothing here stops that.

## Quick Reference

- init → detect checks, write hook, merge settings, chmod, gitignore sentinel
- on/off → touch/rm `.claude/gate-on`
- Proof: paste both manual runs
- Red checks block the stop, 8 times at most in one turn; that is the point
