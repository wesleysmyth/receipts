# Proof of Done

Coding agents say "done" before the work is. These five skills replace "trust me" with checks: a gate that blocks a turn from ending while your tests fail, up to 8 times, a loop that measures a skill before and after every edit, and a habit of writing down how a hard problem got solved.

## The skills

| Skill | What it does | Reach for it when |
|---|---|---|
| quality-gate | Sets up a Stop hook in one project that blocks ending the turn while your checks fail. You switch it on and off. It lets go after 8 blocks in one turn, after telling the agent to say that the work is not done | You want "tests pass" enforced, not requested |
| skill-forge | Tunes a skill the way you would tune a model: turns the skill's own text into yes or no checks, scores it, changes one thing at a time, and keeps only improvements | A skill works, but you cannot tell whether your edits make it better |
| research-tree | Splits a big question into 4 to 8 independent research branches, runs them in parallel, and merges them into one plan with a "what not to do" section | A decision spans several domains |
| extract-approach | After a hard solve, writes a one-page note: approach, judgment calls, reusable rule, evidence | You just solved something you would hate to work out again |
| workspace-standards | Rewrites a project's CLAUDE.md and AGENTS.md as an operating manual: checkable criteria, failure modes taken from git history, escalation rules | Agents keep making the same mistakes in one repository |

## Use it

In Claude Code, type `/proof-of-done:quality-gate init` in a project. Claude finds your check command, writes the hook, and shows you what it does on failing checks, armed and disarmed. Then `/proof-of-done:quality-gate on` arms it and `/proof-of-done:quality-gate off` disarms it. The skill's own text uses the short form `/quality-gate`.

quality-gate runs only when you type it. Claude can pick up the other four when they fit the task.

quality-gate needs Claude Code, or another coding agent that supports project hooks. The other four are written for Claude Code too: they work with the files, the git history and the subagents of your session.

## What it runs and writes

The plugin contains only Markdown instructions, this manifest and an icon. Installing it registers no hooks and no servers, and pre-approves no tools. It has no service of its own and collects nothing; research-tree's subagents can search the web if your session's tools allow it. Your usual permission prompts apply when a skill does something:

| Skill | What it runs | What it writes |
|---|---|---|
| quality-gate | After you set it up: your project's own check command, each time a turn ends and without asking, like every hook. While it is switched off, the hook exits before it runs anything | In that project only: the hook script, a Stop entry in `.claude/settings.json`, the `.claude/gate-on` switch, and a line in `.gitignore` |
| skill-forge | Scoring subagents, and git commits and reverts on a branch of its own | The skill you point it at, with a baseline copy, checks, a log and a summary next to it |
| research-tree | Research subagents, with the tools your session gives them | The finished plan, and git worktrees when a branch needs to read your code |
| extract-approach | Nothing | One note in `learnings/`, and a copy in your cross-project notes, if you keep them, when the rule is general |
| workspace-standards | Reads files and the git log | `CLAUDE.md` and `AGENTS.md`, rewriting what is there, files in `.claude/rules/` for detail, and project skills you approve |

The gate catches forgetting, not sabotage: an agent that can edit the project can also switch the gate off.

## Source and support

The skills are maintained in [wesleysmyth/receipts](https://github.com/wesleysmyth/receipts), with the tests, an example project, and measurements of how Stop hooks treat a stuck agent. Ask questions in [Discussions](https://github.com/wesleysmyth/receipts/discussions), and report problems in [issues](https://github.com/wesleysmyth/receipts/issues).

[MIT](LICENSE)
