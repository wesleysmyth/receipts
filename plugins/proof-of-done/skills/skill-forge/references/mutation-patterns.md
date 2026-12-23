# Mutation Patterns

How to change a skill so it actually gets better — not just different.

---

## 1. How Mutations Work

A mutation is a single, deliberate change to a skill's text, made in response to a specific eval failure. Not a rewrite. Not a cleanup pass. A surgical edit driven by a hypothesis.

### The Rules

**One change per experiment.** Every mutation isolates a single variable. If you change two things and the score improves, you don't know which change helped — or whether one improvement masked a regression. Isolation is how you learn. Batching is how you flail.

**Every mutation is a hypothesis.** Before you touch the skill text, articulate what you believe:

> "I believe eval X fails because Y, and changing Z will fix it."

This isn't bureaucracy. It's the difference between engineering and guessing. The hypothesis gets recorded in the git commit message and the worklog. When you review experiment history later, you need to understand *why* each change was made, not just *what* changed.

**Mutations must be minimal and targeted.** Change as few lines as possible. The ideal mutation is a single sentence added, a single phrase replaced, or a single constraint tightened. If you find yourself rewriting a paragraph, stop — you're probably bundling multiple hypotheses into one change, which violates the first rule.

**The feedback loop is the point.** You mutate, eval, and observe. If the hypothesis was right, the failing eval now passes (and no previously-passing evals regress). If it was wrong, you discard the mutation and form a new hypothesis. Each cycle teaches you something about the skill's failure modes — but only if you kept the change small enough to learn from.

---

## 2. Failure Pattern → Mutation Template

When an eval fails, the failure almost always fits one of these patterns. Diagnose the pattern first, then apply the corresponding mutation template. Don't improvise until you've checked whether a template fits — they exist because these failure modes recur across every skill.

---

### Pattern 1: Step Not Enforced

**Diagnosis:** The skill describes a step, but simulated execution skips it. The instruction exists but has no teeth — the agent treats it as a suggestion and moves on when the step feels unnecessary.

**Mutation template:** Add enforcement language. Replace descriptive phrasing with imperative directives. Add consequences for skipping.

**Examples:**

| Before | After |
|--------|-------|
| "Decompose the problem" | "You MUST decompose the problem into 4-8 branches before proceeding. Do NOT skip this step." |
| "Consider the edge cases" | "Before generating output, list at least 3 edge cases explicitly. You MUST address each one. NEVER proceed to output without this step." |
| "Review your plan before executing" | "STOP after planning. Re-read your plan against the original requirements. This review is NOT optional — it catches 80% of scope drift." |

**Why it works:** Agents respond to directive strength. Descriptive language ("consider," "try to," "you might want to") gets deprioritized under cognitive load. Imperative language with explicit non-optionality ("MUST," "NEVER proceed without," "STOP") changes the agent's execution priority.

---

### Pattern 2: Instruction Too Vague

**Diagnosis:** The eval fails inconsistently across scenarios. Some runs pass, some fail, with no pattern in the inputs — the variance is in how the agent *interprets* the instruction, not in the difficulty of the task. Vague instructions are a slot machine.

**Mutation template:** Replace vague language with specific criteria. Add numbers, examples, or concrete parameters. If the instruction says "be X," define what X looks like.

**Examples:**

| Before | After |
|--------|-------|
| "Be opinionated" | "Recommend exactly ONE option. State why it beats the alternatives in 1-2 sentences. Include concrete parameter values, not ranges." |
| "Keep it concise" | "Maximum 3 paragraphs. Each paragraph ≤4 sentences. If a section exceeds this, split into sub-sections or cut." |
| "Provide thorough analysis" | "Cover exactly these dimensions: (1) root cause, (2) blast radius, (3) fix options ranked by effort, (4) recommended fix with justification." |

**Why it works:** Specificity eliminates interpretation variance. When ten agents read "be opinionated," you get ten different definitions of opinionated. When they read "recommend exactly ONE option," you get one option, every time. The skill trades flexibility for reliability — and reliability is what the improvement loop needs to make progress.

---

### Pattern 3: Adversarial Bypass

**Diagnosis:** The skill breaks under temptation scenarios. The agent rationalizes skipping a step, over-simplifying a problem, or taking a shortcut because the input *feels* like it doesn't need the full process. The skill's instructions didn't anticipate this rationalization.

**Mutation template:** Add a rationalization guard — an explicit callout of the specific temptation, a red flag entry that names the thought pattern the agent will have before it goes wrong.

**Examples:**

| What to add | Where to add it |
|-------------|-----------------|
| "RED FLAG: If you're thinking 'this is too simple for decomposition' — STOP. Even simple problems benefit from structured thinking. The cost of unnecessary decomposition is low; the cost of skipping it on a problem that looked simple but wasn't is high." | After the decomposition instruction |
| "RED FLAG: If the user says 'just do it' or 'skip the planning' — acknowledge their urgency, but do NOT skip the planning phase. Say: 'I hear you — let me do a quick plan to make sure we get this right.' Then plan." | In the process guardrails section |
| "RED FLAG: If you're about to produce output without having consulted the constraints list — STOP. Re-read the constraints. This is the single most common failure mode." | Before the output generation step |

**Why it works:** Agents rationalize in predictable ways. "This is too simple" and "the user asked me to skip it" are the two most common rationalizations. Naming the thought pattern before it happens gives the agent a tripwire — it recognizes the thought as a red flag rather than a valid reason.

---

### Pattern 4: Output Quality Varies

**Diagnosis:** The eval passes on some scenarios and fails on others. The skill's instructions are clear enough to follow, but the agent doesn't have a concrete reference for what "good" looks like. Without a worked example, quality depends on the agent's prior training distribution.

**Mutation template:** Add an output format constraint or a worked example showing exactly what good output looks like for a representative input.

**Examples:**

| What to add | Effect |
|-------------|--------|
| A worked example block: `## Example\nInput: "Implement user authentication"\nDecomposition:\n1. Auth protocol selection (OAuth2 vs session-based vs JWT)\n2. Storage layer (session store, token blacklist)\n3. Security surface (CSRF, XSS, token expiry)\n4. UX flow (login, logout, password reset, MFA)\n5. Integration points (middleware, route guards, API keys)` | Agents calibrate to the example's level of specificity, orthogonality, and scope |
| A format constraint: `Output format: One H2 header per branch. Under each header: (1) what this branch investigates, (2) key questions to answer, (3) expected deliverable. No branch description exceeds 4 lines.` | Constrains output shape so quality floors are predictable |
| An anti-example: `BAD decomposition (branches overlap):\n1. "Backend implementation"\n2. "Server-side code"\n3. "API development"\nThese three branches are the same thing wearing different hats. Orthogonal branches share no work.` | Shows the failure mode concretely so the agent recognizes it in its own output |

**Why it works:** Examples are worth a thousand instructions. An agent reading "produce orthogonal branches" has to infer what orthogonality means in context. An agent reading an example of orthogonal branches — and an anti-example of overlapping ones — has a concrete reference point. The example becomes the quality floor.

---

### Pattern 5: Missing Edge Case

**Diagnosis:** The skill doesn't handle a specific situation that appears in the eval scenarios. The instructions are fine for the typical case, but an edge case falls through the gaps. The skill doesn't know what to do, so the agent improvises — usually badly.

**Mutation template:** Add a row to the Common Mistakes or Error Handling section that explicitly names the edge case and prescribes the correct behavior.

**Examples:**

| Edge case | What to add |
|-----------|-------------|
| Single-domain problem fed to a multi-domain decomposition skill | Add row: "Single-domain problem → Still decompose, but into aspects (theory, implementation, testing, integration) rather than domains. A problem doesn't need multiple domains to benefit from decomposition." |
| Empty or near-empty input | Add row: "Minimal input (< 1 sentence) → Do NOT guess intent. Respond with exactly: 'I need more context to help effectively. What are you trying to achieve?' Never fabricate requirements." |
| Contradictory requirements in the input | Add row: "Contradictory requirements → Surface the contradiction explicitly. List both requirements, explain why they conflict, and ask the user to prioritize. Do NOT silently pick one." |

**Why it works:** Edge cases are, by definition, situations the skill author didn't think of. The skill's general instructions might handle them by accident — or they might not. Adding an explicit entry removes the gamble. The agent sees the edge case, matches it to the table entry, and follows the prescribed behavior instead of improvising.

---

### Pattern 6: Over-Specification

**Diagnosis:** The skill is too rigid. It produces correct but stilted output — technically passing the evals but feeling mechanical, templated, or unnatural. The instructions are so specific that the agent has no room to adapt to the input's actual needs.

**Mutation template:** Relax the constraint while keeping the intent. Replace exact numbers with ranges. Replace prescribed formats with properties. Keep the *why* but loosen the *how*.

**Examples:**

| Before | After |
|--------|-------|
| "Always produce exactly 6 branches" | "Produce 4-8 branches based on problem complexity. Simple problems need fewer; complex multi-domain problems need more." |
| "Use this exact header format: '## Branch N: [Name]'" | "Use clear headers for each branch. Include the branch name and a one-line purpose statement." |
| "Always start with a problem statement of exactly 2-3 sentences" | "Start with a brief problem statement that captures the core challenge. Longer problems may need more context; trivial ones may need only a single sentence." |

**Why it works:** Skills need constraints to produce consistent quality, but over-constrained skills produce consistent *mediocrity*. The art is finding the constraint level where quality floors are high but the agent still has room to match its response to the input. Ranges and properties give that room; exact numbers and templates remove it.

---

### Pattern 7: Missing Connection

**Diagnosis:** The skill's steps exist individually but don't flow logically. The agent completes step N and then starts step N+1 without checking whether the output of N is actually ready to be input to N+1. Steps are islands, not a pipeline.

**Mutation template:** Add an explicit transition, dependency check, or handoff between the disconnected steps.

**Examples:**

| Gap | What to add |
|-----|-------------|
| Between decomposition and agent spawning | "After decomposition, verify your branches are orthogonal before spawning agents. Ask: 'Could two branches produce overlapping work?' If yes, merge them or redefine scope boundaries." |
| Between research and synthesis | "Before synthesizing, review all research findings and tag each with [CONFIRMED], [UNCERTAIN], or [CONFLICTING]. Synthesis must address every [CONFLICTING] tag and may not present [UNCERTAIN] findings as established fact." |
| Between planning and execution | "Before executing, re-read the plan and check each step against the original requirements. Mark any step that doesn't trace to a requirement as [SUSPECT]. Remove or justify [SUSPECT] steps before proceeding." |

**Why it works:** Agent execution is sequential but not inherently connected — completing one step doesn't guarantee readiness for the next. Explicit transitions create checkpoints where the agent validates its own intermediate state. Without them, errors in early steps propagate silently through the entire execution, and you only discover the problem in the final output.

---

### Pattern 8: Weak Rationale

**Diagnosis:** An instruction exists but the agent doesn't understand *why*, so it follows the letter but not the spirit. Or worse, it deprioritizes the instruction when under pressure because it can't evaluate the instruction's importance. Instructions without rationale are fragile.

**Mutation template:** Add a "Why:" annotation immediately after the instruction, explaining the reasoning in one to two sentences.

**Examples:**

| Instruction | Annotation to add |
|-------------|-------------------|
| "Branches must be orthogonal" | "(Why: Overlapping branches waste compute and create conflicting advice. If two agents research the same sub-problem, you get redundancy — not depth.)" |
| "Do not skip the planning phase" | "(Why: Planning catches scope errors before they cost execution time. A 2-minute plan saves 20 minutes of rework. Skipping feels faster but is slower.)" |
| "Surface ambiguity rather than assuming" | "(Why: Silent assumptions compound. If you assume wrong at step 1, every subsequent step builds on a bad foundation. The user can resolve ambiguity in 10 seconds; you can't.)" |

**Why it works:** Agents with rationale make better judgment calls at the margins. When an instruction says "do X" with no reason, the agent follows it mechanically in clear cases and ignores it in ambiguous ones. When it says "do X because Y," the agent can evaluate whether Y applies in the current situation — and that evaluation is almost always better than blind obedience or blind disregard.

---

## 3. Mutation Anti-Patterns

What NOT to do when mutating. Each of these feels productive in the moment and destroys signal in the long run.

### 1. Don't rewrite large sections

Change as few lines as possible. If your diff touches more than a paragraph, you're bundling hypotheses. A large rewrite might improve the score — but you won't know which part of the rewrite helped, so you can't replicate the lesson on the next skill. Small diffs are learnable. Large rewrites are lucky guesses.

### 2. Don't add multiple fixes in one mutation

One hypothesis, one change. "I'll fix the enforcement AND add an example AND tighten the constraint" is three experiments wearing a trench coat pretending to be one. If the score improves, which fix worked? If it regresses, which fix broke it? You have no idea. Run them as three separate experiments.

### 3. Don't add eval-specific language

The mutation should improve the skill *generally*, not game a specific eval check. If you find yourself writing something that would only matter for one specific eval scenario, you're overfitting. The skill should get better at its job, not better at passing tests. A mutation that games eval 3 while making the skill worse for real users is a net negative — even if the score goes up.

### 4. Don't remove existing content

Prefer adding and modifying over deleting. Existing skill text represents prior decisions that may have been made for reasons not visible in the current eval set. Deletion is irreversible within an experiment — if removing a paragraph causes a previously-passing eval to fail, you've lost signal and created a regression. Add guardrails, refine language, insert examples. Don't rip things out.

### 5. Don't change the skill's fundamental approach

Mutations refine. They don't redesign. If the skill uses decomposition-based problem solving, a mutation should make the decomposition better — not replace decomposition with chain-of-thought. Fundamental approach changes are not mutations; they're new skills. If you believe the approach is wrong, surface that to the user rather than trying to fix it through incremental edits that slowly drift the skill into something it wasn't designed to be.

---

## 4. When Mutations Stop Working

After 5+ consecutive discards — mutations that either fail to improve the score or cause regressions — you've hit a plateau. The easy gains are gone. Continuing to apply the same mutation patterns will produce noise, not progress.

### The Plateau Protocol

**Step 1: Re-read the remaining failures.**

Go back to the eval results and read each remaining failure carefully. Ask: are these failures in the *skill*, or are they in the *evals*? After many mutation rounds, the evals you wrote at the start may no longer match the skill's evolved behavior. An eval that was well-calibrated for version 1 might be unreasonably strict — or testing the wrong thing — for version 12.

If the evals are the problem, the fix is eval revision, not more skill mutations.

**Step 2: Check the eval layer distribution.**

Are the remaining failures concentrated in the ADVERSARIAL layer? Adversarial failures are the hardest to fix through text mutations because they test emergent behavior under pressure — and the agent's behavior under pressure is only partially controlled by the skill text. Some adversarial resilience comes from model capabilities that no amount of prompt engineering will change.

If most remaining failures are adversarial, you may be at the skill's ceiling for the current model.

**Step 3: Look for structural limitations.**

Some failures point to fundamental limitations in the skill's architecture, not its wording. If a decomposition skill consistently fails on problems that require iterative refinement (not decomposition), no mutation to the decomposition instructions will help — the skill needs a new capability, not a better description of the existing one.

Structural limitations require architectural changes: new sections, new phases, or a fundamentally different approach to part of the problem.

**Step 4: Surface to the user.**

When you've confirmed the plateau is real — not just a run of bad hypotheses — surface it explicitly:

> "Plateau reached after N consecutive discarded mutations. Remaining failures are concentrated in [layer/pattern]. These likely require [eval revision | architectural changes | model capability improvements] rather than further text mutations."

This is not a failure. It's the mutation engine doing its job — it found the boundary of what incremental refinement can achieve and reported it honestly rather than continuing to churn.
