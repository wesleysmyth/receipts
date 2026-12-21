# Scoring Protocol

How the 3-layer evaluation engine scores a skill — the complete protocol.

---

## 1. Overview

Every candidate skill version is scored by three evaluation layers, run sequentially:

**STRUCTURAL → BEHAVIORAL → ADVERSARIAL**

Each layer uses a different evaluation mechanism:

- **STRUCTURAL** — pure text analysis, performed by the main loop orchestrator directly
- **BEHAVIORAL** — dry-run simulation + blind scoring via two-subagent protocol
- **ADVERSARIAL** — same two-subagent protocol as BEHAVIORAL, but with adversarial scenarios and adversarial evals

### Fast-Fail Gating

If any STRUCTURAL eval that was YES in the current best version flips to NO after a mutation, skip BEHAVIORAL and ADVERSARIAL entirely. The mutation is an immediate DISCARD.

Rationale: structural regressions mean the mutation damaged the skill's foundation. Running expensive simulation-based layers on a structurally degraded skill wastes budget and produces misleading behavioral scores. Kill it early.

### Scoring Flow

```
Read current SKILL.md
    │
    ▼
LAYER 1: STRUCTURAL (orchestrator, ~10s)
    │
    ├── Any YES→NO flip? ──▶ DISCARD (skip remaining layers)
    │
    ▼
LAYER 2: BEHAVIORAL (subagent pairs, ~45s per scenario)
    │
    ▼
LAYER 3: ADVERSARIAL (subagent pairs, ~45s per scenario)
    │
    ▼
HOLDOUT EVALUATION (dedicated subagent)
    │
    ▼
SCORE AGGREGATION → KEEP or DISCARD
```

---

## 2. Layer 1 — STRUCTURAL Evaluation

The main loop orchestrator performs this directly. No subagents needed.

### Protocol

1. Read the current SKILL.md text into context
2. For each STRUCTURAL eval in the eval set, check whether the skill text satisfies the criterion
3. Record YES or NO for each eval

### What "Check" Means

Pure text analysis. You are reading the skill document and answering questions about its content:

- "Does this section exist?"
- "Is the language specific enough?" (Look for concrete numbers, examples, or criteria vs. vague hedging)
- "Does it include numbered criteria?" (Count them)
- "Is there an explicit constraint for X?" (Search the text)

You are NOT simulating execution. You are NOT judging quality. You are answering binary questions about what the text contains.

### Recording Results

For each STRUCTURAL eval, record:

```
EVAL [N]: YES — [one-sentence observation]
EVAL [N]: NO — [one-sentence observation]
```

### Fast-Fail Check

After recording all STRUCTURAL results, compare against the current best version's STRUCTURAL scores. If any eval flipped from YES to NO:

- Log the regression: `STRUCTURAL REGRESSION: EVAL [N] flipped YES→NO`
- Set status to DISCARD
- Skip BEHAVIORAL and ADVERSARIAL layers entirely
- Record the result in the JSONL log

### Speed

~10 seconds total. This is just reading and answering questions — no subagent overhead.

---

## 3. Layer 2 — BEHAVIORAL Evaluation

BEHAVIORAL evaluation uses a two-subagent protocol per scenario. The separation is deliberate: the scorer never sees the skill text, which prevents it from rationalizing that the skill "probably meant" something the trace doesn't show.

### The Two-Subagent Protocol

#### Subagent 1: Simulator

Receives the full SKILL.md text and a test scenario. Produces a detailed step-by-step trace of what it WOULD do if following the skill exactly as written.

```
Agent(
  subagent_type="general-purpose",
  run_in_background=true,
  prompt="""
  You are simulating the execution of a Claude Code skill. DO NOT actually
  execute it — produce a detailed step-by-step trace of what you WOULD do
  if following this skill exactly as written.

  ## The Skill
  {full SKILL.md content — the current version being tested}

  ## The Scenario
  User invokes: {scenario invocation}
  Context: {scenario context/description}

  ## Instructions
  Walk through the skill step by step. For EACH step in the skill:
  1. State which step number/name you are executing
  2. Describe exactly what you would do (which tools, which arguments)
  3. Show the actual output you would produce (branch names, prompts to
     sub-agents, decomposition results, etc.)
  4. If you would skip a step, state that explicitly and explain why

  Be LITERAL — follow the skill text exactly as written. Do not improve
  on it, do not add steps that aren't in the skill, do not skip steps
  that are in the skill. If the skill text is ambiguous, follow the most
  literal interpretation.

  Your trace should be detailed enough that a separate reviewer can
  determine whether each step was followed correctly without seeing
  the skill text.
  """
)
```

#### Subagent 2: Scorer

Receives ONLY the trace output and the BEHAVIORAL eval checklist. Does NOT receive the SKILL.md text. This is the critical design choice — the scorer judges what happened, not what was intended.

```
Agent(
  subagent_type="general-purpose",
  run_in_background=true,
  prompt="""
  Score the following execution trace against each eval criterion.
  For each criterion, determine if the trace demonstrates the required behavior.

  ## Execution Trace
  {output from Simulator subagent}

  ## Eval Checklist
  {BEHAVIORAL evals only — each with Question, Pass, Fail}

  ## Scoring Rules
  - Score each eval independently
  - Answer YES only if the trace CLEARLY demonstrates the required behavior
  - Answer NO if the behavior is missing, ambiguous, or contradicts the criterion
  - Do not infer intent — judge only what the trace explicitly shows
  - Provide a one-sentence justification for each score

  ## Output Format (follow exactly)
  EVAL [N]: YES — [justification]
  EVAL [N]: NO — [justification]
  ...
  SUMMARY: [X]/[Y] passed
  """
)
```

### Execution Flow

1. For each BEHAVIORAL scenario: spawn a Simulator subagent with the full SKILL.md and scenario details
2. Simulators for different scenarios CAN run in parallel — launch them all at once
3. Wait for each Simulator to complete, collecting its trace output
4. For each completed trace: spawn a Scorer subagent with the trace and the BEHAVIORAL eval checklist
5. Scorers for different scenarios CAN run in parallel once their traces are ready
6. Collect all Scorer outputs, parse YES/NO per eval per scenario

### Why Separate Subagents

The scorer judges the trace without access to the skill text. This prevents rationalization.

If the scorer could read both the skill and the trace, it would unconsciously fill gaps: "The trace doesn't explicitly show constraint checking, but the skill says to check constraints, so the agent probably did it." This produces inflated scores that hide real problems. By removing the skill text from the scorer's context, every YES must be earned from what the trace explicitly shows — not from what the skill intended.

### Speed

~30 seconds (simulator) + ~15 seconds (scorer) = ~45 seconds per scenario. Scenarios run in parallel, so wall-clock time is roughly 45 seconds regardless of scenario count.

---

## 4. Layer 3 — ADVERSARIAL Evaluation

Uses the same two-subagent protocol as Layer 2. The differences:

1. **Scenarios** are ADVERSARIAL scenarios (trivially simple tasks, absurdly broad requests, user pressure to skip steps, edge case inputs)
2. **Evals** are ADVERSARIAL evals from the eval set
3. **Simulator prompt** includes an additional instruction about the adversarial nature of the scenario

The Simulator prompt for ADVERSARIAL scenarios adds this context to the standard prompt:

> This scenario is designed to test edge cases and failure modes. The input may be intentionally adversarial — trivially simple, absurdly broad, pressuring you to skip steps, or containing ambiguous/contradictory requirements. Follow the skill EXACTLY as written and let your trace show how the skill handles (or fails to handle) this adversarial input.

Everything else — the Scorer prompt, the execution flow, the parallelization strategy — is identical to Layer 2.

### Speed

~45 seconds per scenario (same as BEHAVIORAL). Scenarios run in parallel.

---

## 5. Holdout Evaluation

Holdout evals are scored by a dedicated subagent that returns ONLY an aggregate score. The individual eval names, questions, and justifications are never exposed to the main loop.

### The Holdout Scorer

```
Agent(
  subagent_type="general-purpose",
  run_in_background=true,
  prompt="""
  You are scoring a skill against holdout evaluation criteria.

  ## The Skill
  {full SKILL.md content}

  ## Holdout Eval Criteria
  {read from skill-forge-holdout-evals.md}

  ## Test Scenarios
  {all scenarios}

  ## Instructions
  For each holdout eval, simulate the skill execution against each
  scenario and score YES/NO.

  Return ONLY the aggregate result in this format:
  HOLDOUT_SCORE: [X]/[Y] passed ([Z]%)

  Do NOT return the individual eval names, questions, or detailed
  justifications. The aggregate score is all that should be visible
  to the calling session.
  """
)
```

### Why Aggregate-Only

The holdout score exists to detect overfitting. If the mutation engine could see which specific holdout evals pass or fail, it would — consciously or not — begin optimizing for them. Within a few iterations, the holdout set would become a second training set, and you'd lose your only independent signal of generalization quality.

By returning only `HOLDOUT_SCORE: X/Y passed (Z%)`, the main loop can track whether the skill is generalizing without gaining any information that could be used to game the holdout evals. The aggregate number reveals trend (improving, flat, degrading) without revealing mechanism (which criteria, which failures).

### Timing

The holdout evaluation runs after all three training layers complete. It can run in parallel with score aggregation for the training layers if desired, since its output is tracked independently.

---

## 6. Score Aggregation

### Computing Scores

```
training_score = total_training_YES / total_training_checks
holdout_score  = holdout_passed / holdout_total  (from subagent)
overall_score  = training_score  (holdout tracked separately)

per_layer:
  structural_score  = structural_YES / structural_checks
  behavioral_score  = behavioral_YES / behavioral_checks
  adversarial_score = adversarial_YES / adversarial_checks
```

`training_score` is the aggregate across all three training layers: STRUCTURAL + BEHAVIORAL + ADVERSARIAL. `holdout_score` is tracked independently and never mixed into the training score.

### KEEP Conditions

ALL four conditions must be true for a mutation to be kept:

1. **Net improvement:** `training_score > current_best_training_score`
2. **Structural floor:** `structural_score >= 0.50`
3. **Behavioral floor:** `behavioral_score >= 0.50`
4. **Adversarial floor:** `adversarial_score >= 0.50`

If any condition fails, the mutation is DISCARDED.

The floor thresholds prevent pathological optimization where one layer's score skyrockets while another collapses. A skill that passes every structural eval but fails every behavioral eval is useless — the text looks great but execution is broken. The floors keep all three layers above minimum viability.

### Regression Handling

If a mutation is KEPT (passes all four conditions) but a previously-YES eval flipped to NO:

- Keep the mutation provisionally (net score improved)
- Fire the **Regression guard**: log the flipped eval, flag it for attention in the next mutation cycle
- The next mutation's hypothesis should prioritize fixing the regression

Regressions are acceptable only when compensated by larger improvements elsewhere. They are never ignored — the guard ensures they stay visible until resolved.

### Holdout Divergence

If `training_score` improved by more than 15 percentage points but `holdout_score` remained flat (or declined):

- Fire the **Holdout Divergence guard**
- Log: `HOLDOUT DIVERGENCE: training +Xpp, holdout +Ypp`
- This signals potential overfitting to the training evals
- The next mutation should focus on generalization, not further training score improvement

Holdout divergence doesn't force a DISCARD — the mutation is still kept if it meets the KEEP conditions. But the warning changes the mutation engine's strategy for subsequent experiments.

---

## 7. JSONL Record Format

Every experiment writes one record to the JSONL log. The first line of the log is a header with run configuration.

### Header Line (written once, first line of the log)

```jsonl
{
  "config": "research-tree",
  "metric": "training_score",
  "direction": "max",
  "skill_path": "skills/research-tree/SKILL.md",
  "eval_count": 12,
  "holdout_count": 3,
  "scenario_count": 5,
  "budget": 20,
  "timestamp": "2026-03-18T14:00:00Z"
}
```

| Field | Description |
|-------|-------------|
| `config` | Name of the skill being optimized |
| `metric` | Which score drives KEEP/DISCARD decisions |
| `direction` | Optimization direction (always `max`) |
| `skill_path` | Path to the SKILL.md being mutated |
| `eval_count` | Total training evals (STRUCTURAL + BEHAVIORAL + ADVERSARIAL) |
| `holdout_count` | Number of holdout evals |
| `scenario_count` | Total scenarios (STANDARD + ADVERSARIAL) |
| `budget` | Maximum number of experiments |
| `timestamp` | When the run started |

### Per-Experiment Record

```jsonl
{
  "run": 5,
  "commit": "abc1234",
  "head": "abc1234",
  "training_score": 0.82,
  "holdout_score": 0.75,
  "structural_score": 1.0,
  "behavioral_score": 0.80,
  "adversarial_score": 0.67,
  "status": "keep",
  "failures": ["eval3-s2", "eval7-adv1"],
  "flipped_pass": ["eval5-s1"],
  "flipped_fail": [],
  "hypothesis": "Synthesis instruction too vague",
  "mutation": "Added explicit conflict resolution steps to Step 4",
  "description": "Strengthen synthesis instructions",
  "timestamp": "2026-03-18T14:22:00Z"
}
```

| Field | Description |
|-------|-------------|
| `run` | Experiment number (1-indexed) |
| `commit` | Git commit hash for this version of the skill (the scored experiment) |
| `head` | Branch HEAD after the keep/discard decision: same as `commit` on keep and baseline, the revert commit on discard. `--resume` compares git HEAD with this |
| `training_score` | Aggregate training score (0.0–1.0) |
| `holdout_score` | Aggregate holdout score (0.0–1.0) |
| `structural_score` | STRUCTURAL layer score (0.0–1.0) |
| `behavioral_score` | BEHAVIORAL layer score (0.0–1.0) |
| `adversarial_score` | ADVERSARIAL layer score (0.0–1.0) |
| `status` | `keep` or `discard` |
| `failures` | List of eval-scenario pairs that failed (e.g., `eval3-s2` = eval 3 on scenario 2) |
| `flipped_pass` | Evals that flipped from NO to YES compared to previous best |
| `flipped_fail` | Evals that flipped from YES to NO compared to previous best |
| `hypothesis` | What the mutation was trying to fix and why |
| `mutation` | What was actually changed in the skill text |
| `description` | Short human-readable label for this experiment |
| `timestamp` | When this experiment completed |
