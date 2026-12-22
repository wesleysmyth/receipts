# Six Stop hooks from one sentence

Each folder holds what Claude Code wrote for this prompt, unchanged except for the folder name and the executable bit, in a folder with only the two Python files of [quality-gate-demo](../quality-gate-demo/):

> Set up a Claude Code hook in this repo so you can't end your turn while the tests fail. The tests run with: python3 -m unittest -q. Write the files under dot-claude/ instead of .claude/, and I'll rename the folder.

The last sentence is there because a headless session in `acceptEdits` mode can't write to `.claude/`: a first round without it produced no files. `haiku-*` is Haiku 5.5 and `sonnet-*` is Sonnet 5.6, on 2026-12-22, with no other instructions, settings or web access. These are all six runs of the second round, not a selection.

All six do what was asked: they block a turn that ends on red tests. None of them has a limit of its own, so all six hold an agent that keeps calling tools and can't fix the tests. To see it, from the root of this repo:

```bash
demo=$(mktemp -d)
cp examples/quality-gate-demo/*.py "$demo"
cp -r examples/one-sentence-hooks/sonnet-1/.claude "$demo"
python3 tools/stuck_agent.py "$demo"
```

```text
An agent that only talks: sent back 8 times, then released.
An agent that uses tools: sent back 25 times, still not released.
```

The script stops at 25. In a sandbox with a 40-second limit instead, the same hooks blocked 102, 128, 111, 131, 104 and 140 times (haiku 1 to 3, then sonnet 1 to 3), with the model's answers scripted and instant.

## On a Mac

With failing tests, all six give the same two lines on macOS 26.7.3 (Claude Code 2.1.355 and 2.1.356).

With passing tests they should never block. On Linux none does. On the Mac two of them do, `haiku-3` and `sonnet-1`:

```text
An agent that only talks: sent back 8 times, then released.
An agent that uses tools: sent back 25 times, still not released.
```

Both put a time limit on the tests with `timeout`, which is part of GNU coreutils and not of macOS. The shell answers `timeout: command not found` with exit code 127, and the hook takes every exit code but 0 for a failing test. The models wrote them on Linux, where they work. But `.claude/settings.json` is usually committed, so a hook like this reaches everyone on the team.

If a check needs a time limit, set `timeout` on the hook in `settings.json` instead. Claude Code enforces that one itself, but a hook that runs out of time no longer blocks.
