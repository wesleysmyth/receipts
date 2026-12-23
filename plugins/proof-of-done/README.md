# Proof of Done

Coding agents say "done" before the work is. These three skills ask for evidence instead: an edit to a skill counts only when its score goes up, a recommendation comes with its sources, and the write-up of a hard fix includes the output that proved it.

## The skills

| Skill | What it does | Reach for it when |
|---|---|---|
| skill-forge | Tunes a skill the way you would tune a model: turns the skill's own text into yes or no checks, scores it, changes one thing at a time, and keeps only improvements | A skill works, but you cannot tell whether your edits make it better |
| research-tree | Splits a big question into 4 to 8 independent research branches, runs them in parallel, and merges them into one plan with a "what not to do" section | A decision spans several domains |
| extract-approach | After a hard solve, writes a one-page note: approach, judgment calls, reusable rule, evidence | You just solved something you would hate to work out again |

## Use it

Three examples for Claude Code:

- `/proof-of-done:skill-forge review-pr --baseline-only` scores the skill in `.claude/skills/review-pr` and shows which checks it fails, without editing it. Leave out `--baseline-only` to try improvements on a branch.
- "Use research-tree: which queue should we use for our payment events, given what is already in this repository?"
- `/proof-of-done:extract-approach` right after a long debugging session writes the note.

skill-forge and extract-approach run only when you type them. Claude can suggest research-tree when a question spans several domains, and asks before it starts any agents. The skills' own texts use the short forms, such as `/skill-forge`.

## What it runs and writes

The plugin contains only Markdown instructions, a manifest and an icon. It has no hooks, servers, scripts or dependencies, pre-approves no tools, and collects nothing. It changes no settings and writes nothing outside your project. Your usual permission prompts apply when a skill does something:

| Skill | What it runs | What it writes |
|---|---|---|
| skill-forge | After you agree: scoring subagents, and git commits and reverts on a branch of its own. It never merges | The skill you name, on that branch, and next to it a baseline copy, checks, a log and a summary. At the end it lists those files so that you can delete them |
| research-tree | After you agree: research subagents, with the tools your session gives them, which can include web search | The finished plan, one file in your project. Git worktrees, when a branch needs to read your code, are removed again |
| extract-approach | Nothing | One note in `learnings/` in your project |

To remove everything, uninstall the plugin and delete the files listed above.

## If something goes wrong

- skill-forge stops at the start: the skill has to be inside the current project, and the project has to be a git repository.
- skill-forge was interrupted: run it again with `--resume`. To go back, switch to your own branch; the original text is also in `SKILL.md.baseline`.
- A research branch fails twice: the plan names it as a gap.

## Source and support

The source is in [wesleysmyth/receipts](https://github.com/wesleysmyth/receipts). Ask questions in [Discussions](https://github.com/wesleysmyth/receipts/discussions), and report problems in [issues](https://github.com/wesleysmyth/receipts/issues).

[MIT](LICENSE)
