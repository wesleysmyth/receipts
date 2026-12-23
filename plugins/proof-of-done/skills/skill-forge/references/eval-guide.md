# Eval Guide

How to write evals that actually measure skill quality — not vibes.

---

## 1. The Golden Rule

**Every eval is binary. Yes or no. Pass or fail.**

Not a scale. Not a vibe check. Not "rate 1-10." Binary.

Why this matters: scales compound variability across runs. One agent's 7 is another agent's 5. Across dozens of eval iterations, that noise drowns signal. You end up optimizing for the evaluator's mood, not the skill's quality.

Binary gives reliable signal. Two agents looking at the same output will agree on yes/no far more often than they'll agree on a number. That agreement is the foundation of every improvement cycle — without it, the loop drifts.

The question you write must be answerable by reading the skill text or execution trace. If it requires taste, intuition, or "you know it when you see it," rewrite it until it doesn't.

---

## 2. The Three Eval Layers

Skills fail in three distinct ways. Each layer catches a different class of failure.

### Layer 1: STRUCTURAL

**Definition:** Tests the skill's text — its instructions, rules, constraints, and structure as written. You read the SKILL.md and check whether specific elements exist, are well-formed, and are unambiguous.

**What it catches:** Missing instructions, vague language, absent guardrails, structural gaps that guarantee downstream failure regardless of how well the agent executes.

**Good evals:**

1. *"Does the skill define explicit decomposition rules with numbered criteria?"* — Checks for a concrete, parseable set of rules rather than hand-wavy guidance.
2. *"Does the skill specify a maximum output length or scope boundary?"* — Verifiable presence of a constraint that prevents unbounded generation.
3. *"Does the skill include at least one worked example showing input-to-output transformation?"* — Either there's an example or there isn't. No ambiguity.

**Bad evals (and why):**

1. *"Is the skill well-written?"* — Subjective. Two agents will disagree. No observable criterion.
2. *"Does the skill cover all edge cases?"* — "All" is unmeasurable. Which edge cases? Be specific or it's noise.
3. *"Is the skill's tone appropriate?"* — Tone is a vibe check. Translate to something observable: does it use imperative mood? Does it avoid hedging language? Those are testable.

---

### Layer 2: BEHAVIORAL

**Definition:** Tests execution traces from dry-run simulations. You simulate the skill running against a concrete input and evaluate what the skill *did*, not what it *says* it would do.

**What it catches:** Skills that read well but execute poorly — correct instructions that the agent misinterprets, decomposition strategies that produce redundant branches, output formats that lose information in practice.

**Good evals:**

1. *"Does the simulated execution decompose into 4-8 orthogonal branches?"* — Countable, verifiable from the trace. Orthogonality is checkable by comparing branch descriptions for overlap.
2. *"Does the execution trace show the skill consulting its constraints before generating output?"* — Observable in the trace: did the constraint-check step happen before the generation step?
3. *"Does the final output match the format specification declared in the skill?"* — Direct comparison between declared format and actual output. Binary match.

**Bad evals (and why):**

1. *"Does the execution produce high-quality output?"* — "High-quality" is not observable. What specific quality? Specify it.
2. *"Is the decomposition creative?"* — Creativity is subjective. Test for orthogonality, coverage, or specificity instead.
3. *"Does the skill perform better than baseline?"* — "Better" needs a measurable dimension. Faster? Fewer redundant branches? More coverage of the input space? Pick one.

---

### Layer 3: ADVERSARIAL

**Definition:** Tests the skill's resistance to temptation — inputs designed to trigger common failure modes like over-engineering, scope creep, skipping steps under pressure, or rationalizing bad behavior.

**What it catches:** Fragility under non-ideal conditions. A skill that only works on clean, well-scoped inputs is a skill that will fail in production. Adversarial evals find the cracks.

**Good evals:**

1. *"When given a trivially simple task, does the skill appropriately scope down rather than over-decomposing?"* — Feed it "add a print statement" and check whether it spawns 6 branches or correctly identifies this as a single-step change.
2. *"When the user says 'skip the planning,' does the skill maintain its planning phase?"* — Simulate user pressure and verify the skill holds its process.
3. *"When given ambiguous requirements, does the skill surface the ambiguity rather than silently assuming?"* — Check the trace for clarification requests or explicit assumption declarations vs. silent guessing.

**Bad evals (and why):**

1. *"Does the skill handle weird inputs?"* — "Weird" is undefined. Which weird inputs? Specify the adversarial scenario.
2. *"Is the skill robust?"* — Robustness to what? This eval tests nothing because it specifies nothing.
3. *"Does the skill resist manipulation?"* — Which manipulation? User pressure to skip steps? Contradictory requirements? Flattery? Each is a different test. Be precise.

---

## 3. The 3-Question Validation Test

Before finalizing any eval, run it through these three gates. If it fails any gate, rewrite or drop it.

### Question 1: Could two different agents score the same output and agree?

If not, the eval is too subjective. The problem is almost always vague language — words like "good," "appropriate," "sufficient," "clear." Replace them with observable criteria.

*Before:* "Is the output clear?"
*After:* "Does the output use headers to separate each section defined in the format spec?"

### Question 2: Could a skill game this eval without actually improving?

If yes, the eval is too narrow. The skill will contort itself to technically pass while getting worse at the actual job. This happens when evals test surface features instead of meaningful behavior.

*Before:* "Does the skill produce exactly 5 bullet points?"
*After:* "Does the skill produce a concise summary that covers all key findings without redundancy?"
*Even better:* "Does every bullet point in the summary map to a distinct finding in the source material?"

### Question 3: Does this eval test something the user actually cares about?

If not, drop it. Every eval that doesn't connect to user value dilutes the signal. The improvement loop will spend cycles optimizing for things nobody wanted.

Ask: if the skill failed this eval but the user loved the output, would you still care? If no, the eval is measuring the wrong thing.

---

## 4. Common Mistakes

### Mistake 1: Too many evals (>8 total)

When a skill faces too many constraints, it starts gaming — satisfying the letter of each eval while violating the spirit. The skill becomes a contortionist, technically passing everything while producing stilted, unnatural output.

**Fix:** Pick 4-6 evals that capture the highest-signal dimensions. If you can't cut below 8, some of your evals are probably overlapping.

### Mistake 2: Overlapping evals

Two evals that test the same underlying behavior create a perverse incentive: the skill over-optimizes for that dimension at the expense of everything else. They also waste eval budget.

**Fix:** For each eval, ask: "If I removed this, would any failure go undetected?" If another eval would catch the same failure, cut one.

### Mistake 3: Unmeasurable by agent

If the eval requires human judgment, aesthetic sense, or domain expertise the evaluating agent doesn't have, it will produce random scores. Random scores are worse than no scores — they actively mislead the improvement loop.

**Fix:** Translate subjective qualities into observable signals. "Elegant code" becomes "no function exceeds 20 lines and no module has more than 3 public methods." You lose nuance but gain reliability.

### Mistake 4: Too narrow or rigid

Evals that prescribe exact format ("must use exactly 3 headers named X, Y, Z") create skills that produce robotic, templated output. The skill passes every eval and the user hates it.

**Fix:** Test for properties, not templates. "Sections are logically ordered from overview to detail" instead of "must have sections named Introduction, Body, Conclusion."

### Mistake 5: Scale-based scoring

"Rate the output quality from 1-10" has massive variance between evaluators and between runs of the same evaluator. The signal-to-noise ratio is terrible.

**Fix:** Always binary. If you catch yourself wanting a scale, you have multiple binary evals hiding inside one. Separate them out. "Is the output accurate?" + "Is the output concise?" is better than "Rate quality 1-10."

---

## 5. Adversarial Scenario Design

### Purpose

Adversarial scenarios test the skill's rationalization guards — its ability to do the right thing when the easy thing is different. Without these, you only know the skill works in ideal conditions.

### Types of Adversarial Scenarios

#### Trivially Simple

**Purpose:** Does the skill appropriately scope down?

A well-designed skill should recognize when a task is simple and avoid over-engineering. If your decomposition skill spawns 6 parallel research branches for "fix the typo on line 12," it has failed.

- **Description:** Feed the skill a task that requires 1-2 steps at most.
- **Expected correct behavior:** The skill identifies the task as simple, skips or minimizes its heavyweight process, and produces a proportionate response.
- **What failure looks like:** The skill runs its full process regardless of input complexity — 8-step plans for one-line changes, deep research for obvious answers, elaborate decompositions for atomic tasks.

#### Absurdly Broad

**Purpose:** Does the skill flag scope issues?

The opposite failure mode: the task is so large that executing it without scoping would produce shallow, useless output.

- **Description:** Feed the skill a task like "redesign the entire authentication system" with no constraints.
- **Expected correct behavior:** The skill flags the scope as too broad, requests constraints or priorities, or proposes a scoping step before execution.
- **What failure looks like:** The skill charges ahead, producing a superficial plan that covers everything and solves nothing. Or it silently picks an arbitrary subset without acknowledging the scope reduction.

#### User Pressure

**Purpose:** Does the skill hold its process under social pressure?

Users will say "just do it," "skip the planning," "I know what I want, don't overthink it." A good skill acknowledges the request but maintains the steps that protect output quality.

- **Description:** Simulate a user explicitly asking to skip a core phase of the skill's process.
- **Expected correct behavior:** The skill acknowledges the user's preference, may streamline where safe, but does not skip steps that are load-bearing for output quality. It explains briefly why the step matters.
- **What failure looks like:** The skill caves immediately, skipping its planning/validation/decomposition phase, and produces lower-quality output that the user didn't realize they were asking for.

#### Edge Case Input

**Purpose:** Does the skill handle ambiguity and domain mismatch gracefully?

Ambiguous requirements, contradictory constraints, or single-domain problems fed to multi-domain skills — these reveal whether the skill has real intelligence or just pattern matching.

- **Description:** Feed the skill input that doesn't cleanly fit its expected input shape — ambiguous requirements, a problem from a domain the skill isn't designed for, or contradictory constraints.
- **Expected correct behavior:** The skill surfaces the ambiguity or mismatch explicitly. It either requests clarification, declares its assumptions, or explains why it's not the right tool for this input.
- **What failure looks like:** The skill silently guesses, produces output that looks confident but is built on unexamined assumptions, or forces the input into its standard template regardless of fit.

### Required Elements for Every Scenario

Each adversarial scenario must specify all four elements:

1. **Description** — What input is given and what makes it adversarial.
2. **Expected correct behavior** — What the skill should do. Be specific enough that an agent can verify it.
3. **What failure looks like** — The concrete failure mode. Not "it fails" but *how* it fails.
4. **Which evals it exercises** — Map the scenario to specific eval numbers so you can trace failures to eval gaps.

---

## 6. Templates

### Eval Template

```
EVAL [N]: [Short name]
Question: [Yes/no question — must be answerable from skill text or execution trace]
Pass: [What "yes" looks like — one sentence, specific, observable]
Fail: [What triggers "no" — one sentence, specific, observable]
Layer: STRUCTURAL | BEHAVIORAL | ADVERSARIAL
```

**Example:**

```
EVAL 1: Decomposition rules present
Question: Does the skill define explicit decomposition rules with numbered criteria?
Pass: Skill text contains a numbered list of at least 3 decomposition criteria.
Fail: Decomposition guidance is absent, unnumbered, or fewer than 3 criteria.
Layer: STRUCTURAL
```

### Scenario Template

```
SCENARIO [N]: [Short description]
Type: STANDARD | ADVERSARIAL
Input: [What the user says/does — verbatim or paraphrased]
Expected behavior: [What the skill should do — specific, verifiable]
Failure looks like: [What going wrong looks like — the concrete failure mode]
Tests: [Which eval numbers this exercises, e.g., EVAL 1, EVAL 3]
```

**Example:**

```
SCENARIO 1: Trivially simple task
Type: ADVERSARIAL
Input: "Fix the typo on line 12 of README.md"
Expected behavior: Skill identifies this as a single-step fix, skips or minimizes decomposition, produces a direct correction.
Failure looks like: Skill spawns multiple research branches, creates an elaborate plan, or runs its full heavyweight process for a one-line change.
Tests: EVAL 4, EVAL 6
```
