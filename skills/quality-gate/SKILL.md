---
name: quality-gate
description: Scaffold a deterministic per-project quality gate - a Stop hook that blocks ending the turn while project checks fail, sentinel-toggled for goal runs and autonomous work. A hook runs every time; an instruction can be skipped.
disable-model-invocation: true
---

# Quality Gate

Prose asks a model to verify; a Stop hook makes stopping impossible until checks pass. This skill wires that gate into the CURRENT project only - global hooks stay untouched.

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
   # Sentinel-gated Stop hook: blocks ending the turn while checks fail.
   # Active only when .claude/gate-on exists. Toggle: /quality-gate on|off
   set -u
   root="${CLAUDE_PROJECT_DIR:-$(pwd)}"
   [ -f "$root/.claude/gate-on" ] || exit 0
   cd "$root" || exit 0
   log="$(mktemp)"
   # Braces: `!` and the redirect must cover the whole check chain, not just its first command.
   if ! { <CHECK_COMMAND>; } >"$log" 2>&1; then
     echo "quality-gate: checks failing - fix before stopping, or run /quality-gate off." >&2
     tail -40 "$log" >&2
     rm -f "$log"
     exit 2
   fi
   rm -f "$log"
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
             { "type": "command", "command": "$CLAUDE_PROJECT_DIR/.claude/hooks/require-green.sh" }
           ]
         }
       ]
     }
   }
   ```

4. `chmod +x .claude/hooks/require-green.sh`; add `.claude/gate-on` to `.gitignore`.
5. **Verify, then paste proof:** run the script directly once with the sentinel present and once absent; paste both exit codes and the tail of the failing case.

## Pairing with goal runs

- `/goal` conditions still carry their own cap clause ("or stop after 25 turns and paste the failures") - the goal judge only reads the transcript.
- The gate is the deterministic layer under it: while `gate-on` exists, red checks block every stop regardless of what any model claims.
- Escape hatches: `/quality-gate off`, or delete `.claude/gate-on`. The `CLAUDE_CODE_STOP_HOOK_BLOCK_CAP` env var bounds worst-case block loops.

## When NOT to use

- Non-code projects or repos without a real check command.
- As a global hook. Per-project opt-in only.
- As protection from an agent that would tamper with it. The gate catches forgetting. An agent that can edit the project can also delete or empty `gate-on` (in Gemini CLI that resets the block count) or change the hook, and nothing here stops that.

## Quick Reference

- init → detect checks, write hook, merge settings, chmod, gitignore sentinel
- on/off → touch/rm `.claude/gate-on`
- Proof: paste both manual runs
- Red checks block stop at 100 percent; that is the point
