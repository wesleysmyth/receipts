# quality-gate in Gemini CLI

Same gate, different wiring. Gemini CLI's `AfterAgent` hook is the counterpart of Claude Code's `Stop` hook: exit code 2 rejects the turn and sends stderr back to the model. What differs:

- **No limit on blocked turns.** Gemini CLI keeps firing the hook for as long as it blocks (over 900 times in 50 seconds in one test), so the script counts blocks itself. At the cap it ends the turn and says the work is not done. With `-p` the exit code is still 0, so a pipeline must run the checks itself.
- **A hook that times out lets the turn end.** The default is 60 seconds, so set `timeout` well above what the checks take.
- **The folder must be trusted.** Otherwise project hooks don't load, and `-p` refuses to start. In automation, set `GEMINI_CLI_TRUST_WORKSPACE=true`.

There are no `/quality-gate` commands here. Ask for the gate in words: "set up the quality gate", "turn the gate on".

## init

1. Detect the check command as in step 1 of the main skill.
2. Write `.gemini/hooks/require-green.sh` (replace `<CHECK_COMMAND>`):

   ```bash
   #!/bin/bash
   # Sentinel-gated AfterAgent hook: blocks ending the turn while checks fail.
   # Active only when .gemini/gate-on exists. That file also holds the count of blocked turns.
   set -u
   root="${GEMINI_PROJECT_DIR:-$(pwd)}"
   gate="$root/.gemini/gate-on"
   cap=8
   { [ -f "$gate" ] && [ ! -L "$gate" ]; } || exit 0   # it gets written to, so never through a symlink
   cd "$root" || exit 0
   log="$(mktemp)"
   # Braces: the ! and the redirect must cover the whole check chain, not just its first command.
   if ! { <CHECK_COMMAND>; } >"$log" 2>&1; then
     n="$(cat "$gate")"
     [[ "$n" =~ ^[1-9][0-9]{0,3}$ ]] || n=0   # never do arithmetic on unchecked text
     n=$((n + 1))
     if [ "$n" -gt "$cap" ]; then
       rm -f "$log"
       : >"$gate"
       echo "{\"continue\": false, \"stopReason\": \"quality-gate: checks still failing after $cap blocked turns. This work is NOT done.\"}"
       exit 0
     fi
     echo "$n" >"$gate"
     echo "quality-gate: checks failing ($n of $cap) - fix before stopping, or remove .gemini/gate-on." >&2
     tail -40 "$log" >&2
     rm -f "$log"
     exit 2
   fi
   rm -f "$log"
   : >"$gate"
   exit 0
   ```

3. Merge into `.gemini/settings.json`, never overwrite (`timeout` is in milliseconds):

   ```json
   {
     "hooks": {
       "AfterAgent": [
         {
           "matcher": "*",
           "hooks": [
             { "name": "quality-gate", "type": "command", "timeout": 600000, "command": "$GEMINI_PROJECT_DIR/.gemini/hooks/require-green.sh" }
           ]
         }
       ]
     }
   }
   ```

4. `chmod +x .gemini/hooks/require-green.sh`; add `.gemini/gate-on` to `.gitignore`.
5. Verify as in the main skill: run the script with the sentinel present and absent, and paste both exit codes.

On: `: > .gemini/gate-on` (this also resets the count). Off: `rm -f .gemini/gate-on`.
