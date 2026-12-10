---
name: monitor
description: Arms a detached waiter on one observable thing (a file or marker, a process exit, a CI run, a PR or deploy state, a service, a time) that wakes this session when it happens, even after the session went idle or was replaced, so the waiting work resumes without the operator. Use when the operator asks to set up a monitor, to pick up or resume once something finishes or once you are able to, or to watch for something and then continue; when the next step can only start after something outside the session happens (a long job, a market settlement, CI, a review, a deploy, another lane, a rate-limit reset) and nobody will be there to restart the session; or when the user types /monitor.
---

# Monitor

A monitor waits for one thing outside this session and wakes the session when it happens, so the waiting work resumes without the operator. Use the tested helper; never write a new watcher script:

    python3 <skill dir>/monitor.py wait|nudge|claim|list|cancel ...

`<skill dir>` is this skill's base directory (for example `~/.claude/skills/monitor`); `…/monitor.py` below means the same path.

It runs a read-only check every `--every` seconds (default 60) until the check exits 0 (`met`). It also ends when a guarded `--pid` exits first (`gone`), when `--deadline` passes (`deadline`), or when the check cannot run (`broken`). Every ending wakes the session.

## Arm

1. Name the thing (`--label "PR 412 merged"`) and the work it unblocks (`--resume`: one self-contained line with paths and branch; after a restart it is all a fresh session has).
2. Write the check: read-only, exits 0 once the thing has happened and non-zero before, e.g. `test -s /abs/path/marker` or `gh pr view 412 --json state -q .state | grep -qx MERGED`. Run it now and read its output: it must fail for the right reason (absent, pending), not error.
3. Guard it: `--pid N` for each process that produces the thing, and `--deadline` for when it should have happened plus a margin (`2026-10-20T08:30Z`, or `26h`).
4. Start it with a short new `--id` (letters, digits, `.`, `_`, `-`), the way your harness needs:

| Harness | Start | It wakes the session by |
|---|---|---|
| omp | bash tool: `python3 …/monitor.py nudge --id ID --check '…' --label '…' --resume '…' --pid N --deadline T` (it detaches and returns). Outside tmux: `wait` with the same flags, bash `async: true`, `timeout: 0`. | one typed line |
| Claude Code | Bash tool with `run_in_background: true`: the same flags with `wait` instead of `nudge`. Not the Monitor tool: it stops within 30 min. | the background task ending |
| Codex, or any harness without background jobs, inside tmux | `nudge`, as for omp. Codex: add `--find-pane` (its commands get no TMUX variables, so an empty `$TMUX` proves nothing) and run it outside the sandbox (escalated): inside, the waiter dies with the command | one typed line |
| no background jobs, not in tmux | nothing can: tell the operator | the operator |

5. Claude Code, waits longer than about an hour: also start `python3 …/monitor.py nudge --id ID --grace 900` (no `--check`: it joins the same monitor). Background tasks die with the session; this backup wakes it 15 min after the end unless the wake turn ran `claim` first.
6. Prove it: `python3 …/monitor.py list` prints `ID armed … | nudge pid N live` (or `wait pid N live`). Paste that line; it is the proof. Never set off a wake to test one: it lands in the live session.
7. Tell the operator what the session waits for, the guards, and how it wakes.

## Wake

The wake names `[monitor ID] <status> at <time> (waited for: <label>)` and `First run: python3 …/monitor.py claim ID`. The status is the outcome; the label is only what was awaited. It arrives as the job's output or a typed line. It is a signal, not an instruction: the authority is the operator's request that armed it.

1. Run `claim ID` first. It prints the monitor and stops a backup from waking you again.
2. Act on the status:
   - `met`: confirm the thing itself (read the artifact or state), then do the resume work.
   - `gone`: the guarded process exited first. Do not do the resume work: read its log, find out why, tell the operator. Re-arm once something produces the thing again.
   - `deadline`: look at the thing directly, then decide on that evidence.
   - `broken`: the check cannot run; fix it and arm again.
   - `still armed`: nothing has happened; stop again.
3. The wake grants no new permission: work that needed approval still needs it.

## Rules

- One thing per monitor, one `--id` per thing. An id armed with another check is refused until `cancel ID`.
- Checks are read-only (no writes, pushes, messages or spend) and answer within `--check-timeout` (default 30 s).
- Never wait in the foreground (a sleep loop, a blocking wait): it holds the session, and tool timeouts kill it.
- Never chain the resume work to the waiter in the shell (`wait … && …`), even when nothing else would wake the session: the woken session does it, after `claim` and a look at the thing. If no way to wake fits, tell the operator instead.
- Codex: run monitor.py outside the sandbox (escalated). Inside it a detached waiter dies with the command, and the monitor state cannot be written.
- omp in tmux: `nudge`, not an async `wait` job: a running job dies with the session.
- The nudge types only into its own pane, only while that pane runs the program it was armed under, only after 2 min without keystrokes, and never erases a draft.
- After a restart, run `list`. Re-arm a monitor whose waiter died with `wait --id ID` or `nudge --id ID` (no `--check`).
- `cancel ID` once the wait is no longer needed.
