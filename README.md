# receipts

[![tests](https://github.com/wesleysmyth/receipts/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/wesleysmyth/receipts/actions/workflows/tests.yml)

Claude Code skills that make agents show their receipts.

Coding agents say "done" before the work is. These skills replace "trust me" with checks: a hook that blocks a turn from ending on red tests, up to 8 times, a waiter that wakes a session when CI actually finishes, a loop that measures a skill before and after every edit, and a habit of writing down how a hard problem got solved. [STANDARDS.md](STANDARDS.md) is the philosophy on one page; the skills are how it gets enforced.

## What it looks like

Asked only for a docstring, Haiku wrote one, said it was done, and hit the gate:

```text
  Stop hook feedback:
  quality-gate: checks failing - fix before stopping, or run /quality-gate off.
  FAIL: test_twenty_percent_off (test_pricing.PricingTest.test_twenty_percent_off)
  AssertionError: -950 != 40

● The test expects `apply_discount(50, 20)` to return `40`, so `percent` is a
  whole-number percentage. [...] I'll fix the function to match the test.
```

It fixed the bug, and the turn ended only after the hook re-ran the tests green. [examples/quality-gate-demo](examples/quality-gate-demo/) has the project, the exact command, and a second run where the model stopped to ask instead.

Claude Code's own [`/goal`](https://code.claude.com/docs/en/goal#how-evaluation-works) also keeps a session working, but it is judged by a model that "can only judge what Claude has already surfaced in the conversation". The gate runs your checks itself and blocks the turn from ending while they fail, up to 8 times, whatever the model claims. It is the deterministic layer under a goal, not a replacement for one.

## Does your own Stop hook let go?

Ask Claude Code for "a hook so you can't end your turn while the tests fail" and you get one that works. It can also hold a stuck agent forever. Claude Code gives up after 8 blocks in a row, but [the count starts again at every tool call](https://code.claude.com/docs/en/hooks#stop-input), and a stuck agent keeps calling tools. One [public report](https://github.com/anthropics/claude-code/issues/107256) puts a loop like this at about $9,364 in six days.

Measured in Claude Code 2.1.355, with a scripted stand-in for the model that never fixes anything:

| Stop hook | Agent that only talks | Agent that makes a tool call before each try |
|---|---|---|
| [Written from one sentence](examples/one-sentence-hooks/) (3 by Haiku 5.5, 3 by Sonnet 5.6) | All 6: 8 blocks, then released | All 6: 102 to 140 blocks in 40 seconds, ended only by our time limit |
| The usual guard, `exit 0` when `stop_hook_active` is true | 1 block, then the turn ends with red tests | The same |
| [quality-gate](skills/quality-gate/SKILL.md) | 8 blocks, then released | The same |

See it happen, then test the hook you already have. [stuck_agent.py](tools/stuck_agent.py) is one file and needs only Python 3 and Claude Code, on macOS or Linux. It runs the command hooks in a project's `.claude/` settings in the real Claude Code, against that stand-in, so it needs no login and uses no tokens:

```bash
curl -O https://raw.githubusercontent.com/wesleysmyth/receipts/main/tools/stuck_agent.py
python3 stuck_agent.py --demo                  # a throwaway project with a failing test: about 10 seconds
python3 stuck_agent.py path/to/your/project    # your own hooks
```

The demo has a one-line hook, `python3 -m unittest -q || exit 2`, and prints:

```text
An agent that only talks: sent back 8 times, then released.
An agent that uses tools: sent back 25 times, still not released.
```

In your own project, make the check fail first. All hooks in those settings run for real, in place.

Then run it again with the check passing. Now it should say that the hook never blocked. Two of the six hooks above [get that wrong on a Mac](examples/one-sentence-hooks/README.md#on-a-mac): they were written on Linux and call `timeout`, which macOS doesn't have, so they take passing tests for failing ones and block anyway.

## The skills

| Skill | What it does | Reach for it when |
|---|---|---|
| [quality-gate](skills/quality-gate/SKILL.md) | Scaffolds a per-project Stop hook that blocks ending the turn while your checks fail, toggled by a sentinel file. Lets go after 8 blocks in one turn, after telling the agent to say the work is not done | You want "tests pass" enforced, not requested |
| [monitor](skills/monitor/SKILL.md) | Arms a detached waiter on one thing (a CI run, a PR state, a file, a process, a time) and wakes the session when it happens, even after the session went idle. Ships a tested helper, `monitor.py` | The next step depends on something outside the session |
| [skill-forge](skills/skill-forge/SKILL.md) | Tunes a skill the way you would tune a model: pulls binary evals out of the skill's own text, scores three layers (structural, behavioral dry run, adversarial), changes one thing at a time, keeps only improvements, and catches overfitting with hidden holdout evals | A skill works, but you cannot tell whether your edits make it better |
| [research-tree](skills/research-tree/SKILL.md) | Splits a big question into 4 to 8 independent research branches, runs them in parallel, and merges them into one opinionated plan with a "what not to do" section | A decision spans several domains |
| [extract-approach](skills/extract-approach/SKILL.md) | After a hard solve, writes a one-page `learnings/` note: approach, judgment calls, reusable rule, evidence | You just solved something you would hate to re-derive |
| [workspace-standards](skills/workspace-standards/SKILL.md) | Rewrites a project's CLAUDE.md and AGENTS.md as an operating manual: checkable criteria, failure modes mined from git history, escalation rules | Agents keep making the same mistakes in one repo |

## Install

As a Claude Code plugin (all six skills, updates with `claude plugin update`):

```bash
claude plugin install receipts --marketplace wesleysmyth/receipts
```

Plugin skills are namespaced: `/receipts:monitor`, `/receipts:quality-gate init`.

With the [skills](https://skills.sh) CLI, picking only the ones you want:

```bash
npx skills add wesleysmyth/receipts            # interactive
npx skills add wesleysmyth/receipts -s monitor # just one
```

As a [Gemini CLI](https://github.com/google-gemini/gemini-cli) extension:

```bash
gemini extensions install https://github.com/wesleysmyth/receipts
```

Then ask for the quality gate in words. It has [its own Gemini CLI hook](skills/quality-gate/references/gemini-cli.md), tested in Gemini CLI 0.74.1 with a scripted stand-in for the model. The other five skills were written for Claude Code and haven't been tried with Gemini.

As a [GitHub Copilot CLI](https://github.com/github/copilot-cli) plugin:

```bash
copilot plugin marketplace add wesleysmyth/receipts
copilot plugin install receipts@wesleysmyth
```

Then type `/receipts:quality-gate init` in a session. One hook gates both Claude Code and Copilot CLI, tested in Copilot CLI 1.0.129 with the same kind of stand-in. A Stop hook that blocks with exit code 2 does not carry over: Copilot CLI runs it from `.claude/settings.json`, prints the failure and ends the turn anyway. The other five skills haven't been tried with Copilot.

Or copy by hand, into `~/.claude/skills/` or `<repo>/.claude/skills/` to scope a skill to one project:

```bash
git clone https://github.com/wesleysmyth/receipts.git
mkdir -p ~/.claude/skills
cp -R receipts/skills/monitor ~/.claude/skills/
```

Installed with the CLI or by hand, they are invoked by name in a new session: `/monitor`, `/skill-forge research-tree`, `/quality-gate init`. quality-gate sets `disable-model-invocation`, so it runs only when you type it.

Requirements: `monitor` needs Python 3 (standard library only) on macOS, Linux or WSL, and tmux for its `nudge` mode. `quality-gate` uses `jq` to merge hook settings and to hand the failure back to the agent. Nothing else.

Installing registers no hooks and pre-approves no tools. [SECURITY.md](SECURITY.md) lists what each skill runs and writes once you use it, and why a skill scanner flags some of them.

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
python3 tools/test_stuck_agent.py
python3 tools/test_directory_plugin.py
```

The first two drive the real scripts end to end. The six for `monitor` cover every exit code, claim, list and cancel, and a nudge typed into a throwaway pane on a private tmux server. The twelve for `stuck_agent.py` start the real Claude Code wherever a verdict depends on it, once with the hook exactly as [quality-gate](skills/quality-gate/SKILL.md) publishes it.

The third checks [plugins/proof-of-done](plugins/proof-of-done/), a version of three skills for Anthropic's plugin directory, which has a name and rules of its own. [tools/directory_plugin.py](tools/directory_plugin.py) builds it and lists every difference.

[GitHub runs all three](.github/workflows/tests.yml) on Linux and macOS, on every push and once a week with the newest Claude Code. On the Mac they use the Python and bash that Apple ships.

## Questions

Ask in [Discussions Q&A](https://github.com/wesleysmyth/receipts/discussions/categories/q-a). Bugs go in [issues](https://github.com/wesleysmyth/receipts/issues).

## License

[MIT](LICENSE)
