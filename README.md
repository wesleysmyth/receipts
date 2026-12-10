# receipts

Claude Code skills that make agents show their receipts.

Coding agents say "done" before the work is. These skills replace "trust me" with checks: a hook that will not let a turn end on red tests, a waiter that wakes a session when CI actually finishes, a loop that measures a skill before and after every edit, and a habit of writing down how a hard problem got solved. [STANDARDS.md](STANDARDS.md) is the philosophy on one page; the skills are how it gets enforced.

## The skills

| Skill | What it does | Reach for it when |
|---|---|---|
| [quality-gate](skills/quality-gate/SKILL.md) | Scaffolds a per-project Stop hook that blocks ending the turn while your checks fail, toggled by a sentinel file | You want "tests pass" enforced, not requested |
| [monitor](skills/monitor/SKILL.md) | Arms a detached waiter on one thing (a CI run, a PR state, a file, a process, a time) and wakes the session when it happens, even after the session went idle. Ships a tested helper, `monitor.py` | The next step depends on something outside the session |
| [skill-forge](skills/skill-forge/SKILL.md) | Tunes a skill the way you would tune a model: pulls binary evals out of the skill's own text, scores three layers (structural, behavioral dry run, adversarial), changes one thing at a time, keeps only improvements, and catches overfitting with hidden holdout evals | A skill works, but you cannot tell whether your edits make it better |
| [research-tree](skills/research-tree/SKILL.md) | Splits a big question into 4 to 8 independent research branches, runs them in parallel, and merges them into one opinionated plan with a "what not to do" section | A decision spans several domains |
| [extract-approach](skills/extract-approach/SKILL.md) | After a hard solve, writes a one-page `learnings/` note: approach, judgment calls, reusable rule, evidence | You just solved something you would hate to re-derive |
| [workspace-standards](skills/workspace-standards/SKILL.md) | Rewrites a project's CLAUDE.md and AGENTS.md as an operating manual: checkable criteria, failure modes mined from git history, escalation rules | Agents keep making the same mistakes in one repo |

## Install

Copy (or symlink) the skills you want into your user skills folder, or into `<repo>/.claude/skills/` to scope them to one project:

```bash
git clone https://github.com/wesleysmyth/receipts.git
cp -R receipts/skills/monitor ~/.claude/skills/
```

Then invoke them by name in a new session: `/monitor`, `/skill-forge research-tree`, `/quality-gate init`. quality-gate sets `disable-model-invocation`, so it runs only when you type it.

Requirements: `monitor` needs Python 3 (standard library only) and tmux for its `nudge` mode. `quality-gate` uses `jq` to merge hook settings. Nothing else.

## A real run: skill-forge on research-tree

`skills/research-tree/` keeps the artifacts of an actual skill-forge run, so you can watch the loop work before pointing it at your own skills.

- **Baseline:** 91.7% of training checks passed, but the adversarial layer scored 0%. Asked to "fix the typo on line 12 of README.md", the skill would plan a multi-branch research tree.
- **Experiment 1** added a scope gate to the decompose step. Training and the adversarial layer both went to 100%.
- **Experiment 2** added retry-once-then-continue handling for failed branches. Training was already maxed, but the hidden holdout score rose from 67% to 100%: the change generalized instead of gaming the visible evals.

```bash
diff skills/research-tree/SKILL.md.baseline skills/research-tree/SKILL.md   # the two kept changes
cat skills/research-tree/skill-forge-worklog.md                              # why each one was kept
```

The holdout evals are published here for transparency. During a run, only the isolated scorer subagent reads that file, and it returns a single aggregate number.

## Tests

```bash
python3 -m unittest skills/monitor/test_monitor.py
```

Six end-to-end tests drive the real script: every exit code, claim, list and cancel, and a nudge typed into a throwaway pane on a private tmux server.

## Questions

Ask in [Discussions Q&A](https://github.com/wesleysmyth/receipts/discussions/categories/q-a). Bugs go in [issues](https://github.com/wesleysmyth/receipts/issues).

## License

[MIT](LICENSE)
