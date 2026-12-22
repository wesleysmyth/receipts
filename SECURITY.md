# Security

## Report a problem

Use [Report a vulnerability](https://github.com/wesleysmyth/receipts/security/advisories/new), which is private. Name the skill and the commit, and give the steps.

## What it runs on your machine

Five of the six skills are Markdown instructions. `monitor` adds one Python script and its tests. The plugin and the Gemini CLI extension register no hooks and no MCP servers, and no skill sets `allowed-tools`, so none of them pre-approves a tool. Your usual permission prompts apply, with two things to know first:

- Once `quality-gate` is set up, its hook runs your checks without asking, like every Claude Code, Copilot CLI or Gemini CLI hook.
- Approving one `monitor` command approves every repeat of the check inside it, until the monitor ends.

| Skill | What it runs | What it writes |
|---|---|---|
| quality-gate | Your project's own check command, from a Stop hook (AfterAgent in Gemini CLI), each time a turn ends. Without its `gate-on` file the hook exits before running anything | This project only: `.claude/hooks/require-green.sh`, a Stop entry in `.claude/settings.json`, the `.claude/gate-on` switch (the hook keeps its block count in it), a `.gitignore` line. In Gemini CLI, the same files under `.gemini/`, with an AfterAgent entry |
| monitor | `monitor.py`, in the background: the check command your agent writes, through `/bin/sh` (every 60 seconds by default), and `ps`. In `nudge` mode it detaches, and uses `tmux` to type one line into its own pane | `~/.local/state/monitor/`, a directory only you can open: the check, its last line of output, the label, resume text, working directory, host name and the full command line of any process it guards, as plain JSON, plus a log per nudge. Records stay until you delete them |
| skill-forge | Scoring subagents, and `git` commits and reverts on a `skill-forge/<name>` branch | The skill you point it at, with a `.baseline` copy, evals, a JSONL log, a worklog and a summary next to it |
| research-tree | Research subagents, with whatever tools your session gives them | The finished plan, usually `tasks/<project>-plan.md`, and git worktrees when a branch needs to read your code |
| extract-approach | Nothing | One note in `learnings/`, and a copy in your cross-project notes, if you keep them, when the rule is general |
| workspace-standards | Reads files and `git log` | `CLAUDE.md` and `AGENTS.md`, rewriting what is there, `.claude/rules/` files for detail, and project skills you approve |

`monitor.py` makes no network calls of its own. Its tests pass with networking switched off (Linux):

```bash
unshare -rn python3 -m unittest skills/monitor/test_monitor.py
```

`tools/stuck_agent.py` is not part of any skill and runs only when you start it. It runs Claude Code in the project you name, with a scripted stand-in for the model on 127.0.0.1 and a random key in place of yours. Every hook in that project's settings runs for real, so use it only on a project you trust. It deletes the temporary config folder it makes; Claude Code may leave its usual temporary files. If a project selects another provider or gateway in its settings, the script blanks that for the run, but settings managed by your organization still win. Its tests also pass with networking switched off:

```bash
unshare -rn sh -c 'ip link set lo up && python3 tools/test_stuck_agent.py'
```

Your check can use the network, for example `gh pr view`. Monitor records are plain text, so keep secrets out of checks, the last line they print, labels, and the command lines of processes you guard.

## If you scan it

Pattern scanners flag some of these skills. [SkillSpector](https://github.com/NVIDIA/SkillSpector) 2.14.0, static analysis only, on a fresh clone on 2026-12-22:

| Skill | Risk score | Verdict | What it matched |
|---|---|---|---|
| quality-gate | 62 | DO NOT INSTALL | `rm` of its own switch file, three times; and it could not parse the hook's path in the Gemini CLI settings example |
| monitor | 57 | DO NOT INSTALL | It starts processes, writes its state files, passes the environment to its detached copy, and declares no tool scope. Its tests start processes and pass the environment on too. A background waiter needs the first three. The scope is left out because in Claude Code `allowed-tools` pre-approves tools |
| skill-forge | 37 | CAUTION | `git reset --hard`, in a sentence about avoiding it; the phrases "Resume previous session" and "without checking"; an example path to another skill |
| workspace-standards | 21 | CAUTION | A mention of `.claude/rules/` |
| research-tree, extract-approach | 0 | SAFE | Nothing |
| `tools/stuck_agent.py` and its tests (not a skill, scanned from a folder of their own) | 65 | DO NOT INSTALL | It starts Claude Code with your environment, minus Claude's own variables, and points it at the stand-in. Its tests start it the same way, read the gate out of quality-gate's `SKILL.md`, and send the stand-in two requests with `curl` |

To reproduce a row:

```bash
uvx --python 3.13 skillspector@2.14.0 scan skills/monitor --no-llm
```

Scan before you run the tests: the `__pycache__` they leave behind takes `monitor` to 100.

A score says which patterns appear, not what the code does. `monitor.py` is one file of standard-library Python; read it before you trust it.
