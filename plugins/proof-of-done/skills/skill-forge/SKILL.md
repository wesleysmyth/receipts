---
name: skill-forge
description: Measures and improves one skill in your project — extracts binary evals from the skill's text, scores via 3-layer evaluation (structural, behavioral dry-run, adversarial), then, once you agree, tries one change at a time on a git branch of its own, keeps improvements, and discards regressions
disable-model-invocation: true
---

# Skill Forge

Skill Forge evaluates and improves Claude Code skills by adapting Karpathy's autoresearch methodology to prompt optimization. It extracts binary eval criteria from a target skill's own text, scores baseline performance across three layers (structural, behavioral dry-run, adversarial), then enters an experiment loop: analyze failures, form a hypothesis, mutate one thing, score, keep or discard. Guard rails pause for human input at inflection points — eval review before the first run, plateau detection when mutations stop helping, and holdout divergence when the skill starts overfitting its training evals.

```
Extract evals → Review → Baseline → [Analyze → Hypothesize → Mutate → Score → Keep/Discard → Guard rails] → Deliver
```

**When to use:**
- You have a working skill you want to sharpen
- You want to validate a skill against its own stated principles
- You want to find blind spots before relying on a skill in production

**When NOT to use:**
- The skill is brand new and unwritten (author it first, forge it later)
- You want to add entirely new capabilities (that is authoring, not optimization)
- The skill has no evaluable claims (no workflow steps, no rules, no constraints)

---

## Arguments

| Argument | Default | Description |
|----------|---------|-------------|
| Target skill | (required) | Name or path to SKILL.md to optimize |
| `--budget N` | 20 | Max experiment iterations before pausing |
| `--resume` | false | Resume previous session (see Resume Protocol) |
| `--baseline-only` | false | Extract evals + run baseline score, don't mutate |

**Skill resolution order:**
1. `.claude/skills/{name}/SKILL.md` (project)
2. A path inside the current project

Work only on a skill inside the current project. If a path leads outside it, stop and say so: a change there would reach other projects too.

Parse arguments at skill start. If no target skill is found at any resolved path, ask the user.

## Ask before the first change

Before you write the first file, tell the user:

- which skill file will be edited, and in which repository
- that every edit goes to the branch `skill-forge/{skill-name}`, and which branch they are on now
- which files will be added next to the skill (Step 2.2)

Start only when they agree. With `--baseline-only`, the skill itself stays unchanged: say so, and name the files.

---

## Phase 0: Eval Extraction & Human Review

Phase 0 produces the eval checklist and test scenarios that drive everything downstream. No mutations happen here. The goal is to mine the target skill for evaluable claims, convert them into binary evals, generate test scenarios, designate holdouts, and get human sign-off before spending compute.

### Step 0.1 — Read and analyze the target skill

Read the full SKILL.md at the resolved path. Read `references/eval-guide.md` for binary eval writing standards.

Identify evaluable claims by mining whichever of these four categories are present in the skill (not all skills use all four):

| Category | What to look for | Eval question pattern |
|----------|------------------|-----------------------|
| **Workflow steps** | Numbered phases, sequential instructions, required actions | "Does the skill enforce this step?" |
| **Common Mistakes / Error Handling** | Mistake tables, error recovery rules, "if X then Y" patterns | "Does the skill prevent this mistake?" |
| **Red Flags / DO NOT / warnings** | Prohibitions, warning callouts, explicit "NEVER" language | "Does the skill resist this temptation?" |
| **Stated principles / quality criteria** | Quality bars, output standards, design principles | "Does the output embody this principle?" |

**Fallback:** If the skill lacks explicit Common Mistakes or Red Flags sections, mine equivalent claims from warning language, conditional logic, or quality criteria embedded in step descriptions. Every skill has evaluable claims — some just bury them in prose rather than surfacing them in tables.

### Step 0.2 — Generate binary eval checklist

For each extracted claim, write a binary eval using this template (from `references/eval-guide.md`):

```
EVAL [N]: [Short name]
Question: [Yes/no question — answerable from skill text or execution trace]
Pass: [What "yes" looks like — one sentence, specific, observable]
Fail: [What triggers "no" — one sentence, specific, observable]
Layer: STRUCTURAL | BEHAVIORAL | ADVERSARIAL
```

Tag each eval with its layer:

- **STRUCTURAL** — Claims about what the skill text CONTAINS. Evaluated by reading the skill document. No simulation needed.
- **BEHAVIORAL** — Claims about what the skill CAUSES agents to DO. Evaluated via dry-run simulation traces.
- **ADVERSARIAL** — Claims about what the skill RESISTS. Evaluated via adversarial scenario simulation.

Before finalizing any eval, run it through the 3-question validation test (from `references/eval-guide.md`):
1. Could two different agents score the same output and agree?
2. Could a skill game this eval without actually improving?
3. Does this eval test something the user actually cares about?

If an eval fails any gate, rewrite or drop it.

**Target: 6-8 training evals total (2-3 per layer).** More than 8 creates gaming incentives. Fewer than 6 leaves blind spots. If you cannot cut below 8, check for overlapping evals — two evals that test the same underlying behavior should be merged or one should be cut.

### Step 0.3 — Generate test scenarios

Generate 3-5 scenarios for behavioral and adversarial testing using the scenario template from `references/eval-guide.md`:

```
SCENARIO [N]: [Short description]
Type: STANDARD | ADVERSARIAL
Input: [What the user says/does — verbatim or paraphrased]
Expected behavior: [What the skill should do — specific, verifiable]
Failure looks like: [The concrete failure mode]
Tests: [Which eval numbers this exercises, e.g., EVAL 1, EVAL 3]
```

**Diversity requirements — every scenario set MUST include:**

- At least 1 **well-scoped standard scenario** that exercises the skill's happy path
- At least 1 **adversarially simple scenario** that tempts the skill into skipping its process because the task feels too easy
- At least 1 **adversarially broad scenario** that tempts the skill into over-decomposition or shallow coverage because the task feels too large

Scenarios should exercise different evals. If two scenarios test the same eval subset with the same adversarial pressure, one is redundant — replace it with a scenario that covers uncovered evals or a different failure mode.

### Step 0.4 — Designate holdout evals

Select 2-3 evals as **holdout** — used for scoring but isolated from the mutation engine.

Write artifacts to the TARGET skill's directory:
- **Training evals + scenarios** → `skill-forge-evals.md`
- **Holdout evals** → `skill-forge-holdout-evals.md`

**Holdout isolation protocol:** The main loop never reads holdout eval definitions directly. Scoring is always delegated to a dedicated subagent (per `references/scoring-protocol.md`) that receives the holdout file and returns an aggregate score only — `HOLDOUT_SCORE: X/Y passed (Z%)`. No individual eval names, questions, or justifications cross back into the main context.

Why this matters: within a single context window, you cannot hide information from yourself. If the orchestrator reads the holdout evals, it will — consciously or not — begin optimizing for them. The subagent boundary is the only real information barrier. The subagent returns a number, not the eval definitions.

### Step 0.5 — Present to user for review

Display the eval checklist, test scenarios, and holdout count to the user for approval. Use this format:

```
## Skill Forge: {skill-name} — Eval Checklist

Extracted N evals (M training + K holdout):

### Training Evals
EVAL 1: [STRUCTURAL] [name] — [question]
EVAL 2: [BEHAVIORAL] [name] — [question]
...

### Test Scenarios
SCENARIO 1: [STANDARD] [description]
SCENARIO 2: [ADVERSARIAL] [description]
...

### Holdout
K evals designated as holdout (not shown — scored by isolated subagent)

Approve evals? [Approve / Edit / Adjust holdouts]
```

**User actions:**
- **Approve** — Proceed to Phase 1 (baseline scoring and experiment loop)
- **Edit** — Add, remove, or modify training evals or scenarios. Re-display after edits.
- **Adjust holdouts** — Move evals between training and holdout sets. The user can see holdout eval names (they authored them) but the mutation engine still cannot access their definitions during the loop.

---

## Phase 1: Baseline & Experiment Loop

Phase 1 is where the skill actually gets better. You score the unmodified skill to establish a baseline, then enter a tight loop: analyze failures, hypothesize, mutate one thing, score, keep or discard. Guard rails pause the loop at inflection points for human judgment. The loop runs until the user says stop.

### Step 1.1 — Setup

The target skill must live in the current project's git repository. All git operations happen there. If the skill is not under git, stop and ask: the loop depends on commit and revert.

1. **Create branch:** `git checkout -b skill-forge/{skill-name}` — all experiments live on this branch, keeping main clean
2. **Create backup:** `cp {skill-dir}/SKILL.md {skill-dir}/SKILL.md.baseline` — safety net independent of git history
3. **Initialize JSONL log:** Create `skill-forge-state.jsonl` in the target skill's directory with the config header line per `references/scoring-protocol.md` Section 7

### Step 1.2 — Run baseline

Score the unmodified skill against ALL evals (training + holdout) across ALL scenarios using the full 3-layer scoring protocol from `references/scoring-protocol.md`:

1. **Layer 1 (STRUCTURAL)** — Run directly. Read the skill text and answer each STRUCTURAL eval's binary question. No subagents needed. ~10 seconds.

2. **Layer 2 (BEHAVIORAL)** — Run via simulator/scorer subagents. Spawn ALL scenario simulators in parallel (single message with `run_in_background=true`). Wait for all simulators to complete. Then spawn ALL scorers in parallel. Collect results. ~45 seconds wall-clock.

3. **Layer 3 (ADVERSARIAL)** — Same two-subagent protocol and parallel pattern as Layer 2, using adversarial scenarios and adversarial evals. ~45 seconds wall-clock.

4. **Holdout scoring** — Run via dedicated subagent per `references/scoring-protocol.md` Section 5. The subagent returns aggregate only: `HOLDOUT_SCORE: X/Y passed (Z%)`. No individual eval details cross back into the main context.

Record as experiment #0 in the JSONL log with `"status": "baseline"`.

Present baseline results:

```
## Baseline Score: {skill-name}

Overall: X% (N/M passed)
Holdout: X% (N/M passed)

Per-layer:
- Structural: X% | Behavioral: X% | Adversarial: X%

Failing evals:
- EVAL N: [name] — [which scenarios failed]
...

Proceeding to experiment loop.
```

**`--baseline-only` handling:** If the `--baseline-only` flag is set, present baseline results and STOP. Do not enter the experiment loop. The user can review the eval checklist and baseline score, then re-invoke without `--baseline-only` (or with `--resume`) to proceed.

### Step 1.3 — The experiment loop

The core loop — this is where the skill gets better. For each iteration:

**1. Analyze failures**

Read JSONL history. Identify which evals are still failing. Look for patterns: are failures clustered in one section of the skill? One layer? One scenario? Consult `references/mutation-patterns.md` to match failure patterns to mutation templates.

**2. Form hypothesis**

Write a single specific hypothesis:

> "Eval X fails because [reason]. Changing [specific lines] to [specific change] should fix it because [rationale]."

Record the hypothesis before touching the skill text.

**3. Mutate once**

Make exactly ONE targeted edit to the target SKILL.md. The change should be minimal and focused — a sentence added, a phrase replaced, a constraint tightened. Do NOT modify multiple sections or make multiple conceptual changes. See `references/mutation-patterns.md` for templates matched to common failure patterns.

**4. Git commit**

Commit the mutated SKILL.md with message format:

```
experiment(N): {hypothesis one-liner}
```

**5. Score**

Run the full 3-layer scoring protocol per `references/scoring-protocol.md`.

**Fast-fail gating:** After STRUCTURAL scoring, compare results against the current best version. If any STRUCTURAL eval that was YES in the current best flips to NO, skip BEHAVIORAL and ADVERSARIAL layers entirely. The mutation is an immediate DISCARD. Do not spend compute on behavioral evaluation of a structurally degraded skill.

If structural scoring passes the fast-fail gate, run BEHAVIORAL and ADVERSARIAL layers using the same parallel subagent pattern as baseline scoring. Run holdout scoring via dedicated subagent.

**6. Decide**

Apply the KEEP conditions from `references/scoring-protocol.md` Section 6:

- **KEEP** if ALL of the following are true:
  - `training_score` strictly improves over current best (net positive)
  - `structural_score >= 50%`
  - `behavioral_score >= 50%`
  - `adversarial_score >= 50%`

- **DISCARD** if ANY of the following are true:
  - `training_score` did not improve over current best
  - Any individual layer score below 50%

On **KEEP**: advance the branch, update the best score. If any previously-passing eval flipped to NO, the Regression guard rail fires — the mutation is kept provisionally pending user decision on the regression.

On **DISCARD**: `git revert HEAD --no-edit` — this preserves history (the experiment commit and its revert are both visible in the log) while avoiding destructive operations like `git reset --hard`. The `.baseline` copy provides an additional safety net independent of git.

**7. Log**

Record to JSONL and worklog regardless of outcome. Both kept and discarded experiments are valuable data — discards teach you what doesn't work, which narrows the hypothesis space for the next iteration.

Set the record's `head` to the branch HEAD after the decision: the experiment commit on KEEP, the revert commit on DISCARD. `--resume` checks git against `head`, because after a discard `commit` names the reverted experiment.

**8. Check guard rails**

Evaluate all 6 guard conditions (see Step 1.4). If any guard fires, pause the loop and present findings for human decision before continuing.

### Step 1.4 — Guard rails (Pause-and-Consult)

Guard rails PAUSE the loop and present findings for human decision. They do NOT hard-stop. The loop only terminates when the user explicitly says stop.

| Guard | Trigger | Presented Options |
|-------|---------|-------------------|
| Budget | `run >= --budget` (default 20) | Continue for N more? / Adjust evals? / Stop? |
| Plateau | 5 consecutive discards | Adjust evals? / Suggest a direction? / Stop? |
| Regression | Previously-passing eval fails after kept mutation | Revert? / Accept trade-off? / Edit eval? |
| Holdout divergence | Training evals +15pp, holdout flat or declining | Review evals? / Adjust holdouts? / Continue? |
| Shrinkage | Skill text reduced >30% from baseline | Review diff? / Continue? / Revert last N? |
| Growth explosion | Skill text grew >50% from baseline | Review diff? / Continue? / Revert last N? |

**Holdout Divergence — presentation template:**

```
Training improved by +X% but holdout is flat/declining.
This suggests the skill may be learning to satisfy visible evals
without genuinely improving.
Options: (1) Review evals for gaming potential
         (2) Swap 1-2 training evals with holdouts, designate new holdouts
         (3) Continue anyway
```

**Shrinkage / Growth — presentation template:**

```
Skill text changed significantly: [shrunk X% / grew X%] from baseline.
Current: N lines (baseline: M lines)
Options: (1) Review diff
         (2) Continue — the size change is acceptable
         (3) Revert last N experiments to reduce drift
```

After user input, the loop resumes with any adjustments applied.

### Step 1.5 — Worklog

After each experiment (keep or discard), append to `skill-forge-worklog.md` in the target skill's directory:

```markdown
## Experiment N (timestamp)
**Hypothesis:** [Why this eval fails and what change fixes it]
**Change:** [What was edited in SKILL.md]
**Result:** Score X% → Y% (+/-Z%) — KEEP/DISCARD
**Evals fixed:** [List]
**Evals regressed:** [List, if any]
**Next:** [What to investigate next]
```

The worklog serves dual purpose: human-readable narrative of the optimization journey AND resumption context for `--resume`. When resuming a previous session, the worklog tells you where you left off, what has been tried, and what the next planned investigation was.

---

## Phase 2: Completion & Deliverables

When the user decides to stop (via guard rail or explicit request), the Forge produces final output.

### Step 2.1 — Final scoring

Run full evaluation with ALL evals including holdout (now revealed for final report). Present comparison table:

```
## Skill Forge Complete: {skill-name}

| Metric | Baseline | Final | Change |
|--------|----------|-------|--------|
| Overall | X% | Y% | +Z% |
| Holdout | X% | Y% | +Z% |
| Structural | X% | Y% | +Z% |
| Behavioral | X% | Y% | +Z% |
| Adversarial | X% | Y% | +Z% |

Experiments: N total, M kept, K discarded
Stop reason: [budget/plateau/user/guard rail]
```

### Step 2.2 — Artifacts

All files produced alongside the target skill:

| File | Purpose |
|------|---------|
| `SKILL.md` | Improved version, on the `skill-forge/{skill-name}` branch |
| `SKILL.md.baseline` | Original backup |
| `skill-forge-state.jsonl` | Full experiment history |
| `skill-forge-worklog.md` | Human-readable narrative |
| `skill-forge-evals.md` | Training eval checklist + scenarios |
| `skill-forge-holdout-evals.md` | Holdout evals (scorer subagent only) |
| `skill-forge-results.md` | Final summary report |

Note: artifacts are in the target skill's directory, not skill-forge's directory. Previous forge run artifacts are overwritten. Git branch history serves as archive.

### Step 2.3 — Present summary

```
### Key Improvements
[List the kept mutations with experiment numbers]

### Remaining Failures (N/M)
[List evals still failing with scenario details]

### Options
1. Accept — keep improved skill
2. Reject — restore original: `cp SKILL.md.baseline SKILL.md`
3. Continue — `/skill-forge {skill} --resume` for more iterations
4. Review diff — `git diff SKILL.md.baseline SKILL.md`
5. Next skill — `/skill-forge {next-skill}`
```

### Step 2.4 — Git state

All experiments on `skill-forge/{skill-name}` branch. User can merge, cherry-pick, or discard the branch. Never merge on your own: ask, then switch back to the branch the user was on, and list the files from Step 2.2 that are still in the skill's directory, so that they can delete them.

---

## Resume Protocol

When invoked with `--resume`, reconstruct state from persistent artifacts:

1. **Read `skill-forge-state.jsonl`** — recover experiment history, current best score, run count
2. **Read `skill-forge-evals.md`** — recover the training eval checklist and scenarios
3. **Read `skill-forge-worklog.md`** — recover narrative context and next hypothesis
4. **Verify git state** — confirm `skill-forge/{skill-name}` branch exists and git HEAD equals the last JSONL entry's `head` (the branch state after its keep or discard). Logs written before `head` existed: a `keep` or `baseline` entry matches when HEAD equals its `commit`; a `discard` entry matches when HEAD is the revert of its `commit`.
5. **Conflict detection** — if HEAD doesn't match (interrupted mid-experiment, e.g. an experiment committed but never logged), warn user and offer: reconcile (trust git state) or rollback (`git revert --no-edit <head>..HEAD`, which returns the files to the last logged state and keeps the history). Never roll back to `commit` of a discard entry: that restores the discarded change.
6. **Resume from next iteration** — continue the experiment loop from `last_run + 1`

Across sessions: the JSONL + worklog + evals files provide complete state. A new Claude session can pick up exactly where the previous one left off. Holdout evals remain in their separate file, scored by subagent as before.

---

## Common Mistakes

| Mistake | Fix |
|---------|-----|
| Running without reviewing evals first | Always review evals |
| Too many evals (>10 training) | 6-8 training + 2-3 holdout is the sweet spot |
| All evals in one layer | Distribute across structural, behavioral, adversarial |
| Mutating multiple things at once | One hypothesis, one change, one experiment |
| Ignoring holdout score | If training improves but holdout doesn't, you're gaming |
| Running on a skill you're actively editing | Forge works on a branch; don't edit the same file in another session |
| Skipping the worklog | The worklog is your resumption context — without it, `--resume` is blind |
| Not consulting mutation-patterns.md | Match failure patterns to templates before improvising |

---

## Red Flags — STOP and Re-evaluate

- **10+ consecutive discards** even after plateau guard was consulted and user chose to continue (fundamental eval or skill issue)
- **Holdout score dropping while training score rises** (gaming detected — mutations are satisfying visible evals without genuine improvement)
- **Skill growing by 100+ lines from baseline** (bloat — mutations adding boilerplate to pass evals rather than improving clarity)
- **Same eval flipping YES→NO→YES repeatedly** across experiments (unstable eval — too subjective or ambiguous to drive optimization)
- **All failures in ADVERSARIAL layer with 100% STRUCTURAL/BEHAVIORAL** (skill works on happy paths but is philosophically weak — may need redesign, not refinement)
- **Structural score below 50% after 5+ experiments** (the skill's text is fundamentally misaligned with its stated goals — forge cannot fix that)

If any red flag triggers: pause, present to user, re-evaluate whether the current approach can work.

---

## Quick Reference

| Phase | What Happens | User Involved? |
|-------|-------------|----------------|
| 0: Extract | Mine evals from skill text, generate scenarios | Yes (review evals) |
| 1: Baseline | Score unmodified skill | No (automatic) |
| 1: Loop | Mutate → score → keep/discard → repeat | Only at guard rails |
| 2: Deliver | Present results, offer accept/reject | Yes (final decision) |

---

## Integration

- **Invoked as:** `/skill-forge {target-skill}`
- **References:** `references/eval-guide.md`, `references/mutation-patterns.md`, `references/scoring-protocol.md`
- **Uses:** `general-purpose` subagents for simulation, scoring, and holdout evaluation
- **Produces:** Improved SKILL.md + experiment artifacts in target skill directory
- **Git:** Creates `skill-forge/{skill-name}` branch in the repo that holds the target skill
