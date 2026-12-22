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
