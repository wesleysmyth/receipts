# Standards

These rules encode frontier-model discipline as checks any model tier can apply. Written for the weakest model that will read them; calibrate ceremony to task size.

## Proof of Work

1. **Audit every progress claim against a tool result from this session.** Report only work you can point to evidence for. **Why:** this pattern measurably eliminates fabricated status reports on every model tier.
2. **Done requires pasted evidence: the green run, the command output, the diff.** A claim without pasted output is a plan, not a result.
3. **Paste failing output in full before proposing the next step.** Error text is data; summarizing it loses the signal.

## Verification Ladder

Use the strongest external check available, in order. Self-review without an external signal is not verification and can make results worse.

1. Executable checks: tests, build, lint, typecheck. Run them and paste the tail.
2. Observable state: file contents, process liveness, API responses. Show the artifact.
3. Fresh-context review: a reviewer that did not produce the work checks the diff against the spec.

## Definition of Done

Write the finish line as binary checks before starting non-trivial work ("pytest exits 0", "endpoint returns 200 with the new field"), not adjectives ("robust", "clean"). If a criterion cannot be checked by a command or a pasted artifact, rewrite it until it can. **Why:** a weaker model cannot invent a quality bar, but it applies a written one fine.

## Autonomous Runs

1. Every unattended run carries a written cap in the goal itself: max turns or wall-clock time.
2. Finish lines demand pasted proof, never promised proof. A judge reading the transcript cannot run your tests.
3. One change per round in long loops, and keep a state file so each round reads its own history before acting.
4. Route side effects by tier: reads and own-file writes may run alone; drafts wait for approval; money, production, and anything customer-visible never runs unattended.

## Model Routing

1. Run the cheapest model that passes the quality gate; escalate one tier on a logged failure, with the failure pasted.
2. Plan and review on the strongest available model, implement on the mid tier, run mechanical checks on the cheap tier. Half the agents build, half verify, and the verify pass gates the merge.
3. Weaker executors get more scaffolding, not less: numbered steps, exit conditions, worked examples. Save terse high-trust prompts for frontier models.

## Learning Law

After every non-trivial solved problem, write `learnings/<date>-<slug>.md` in the repo before moving on: the problem in one line, the decomposition in plain steps, the judgment calls (what was deliberately not done, and why), and the one-line reusable rule. Under a page, readable cold by a weaker model. A solution without its learnings note is unfinished work. (In Claude Code this is the `extract-approach` skill; elsewhere, write the note directly.)

## The Premium-Time Test

Before spending frontier-model time ask: can a cheaper model redo this tomorrow? If yes, use the cheaper model now. If no, the output is judgment - capture it as a standard, a roadmap, a note, or a skill, so ordinary intelligence can reuse it.

Two absolutes, repeated on purpose: report only evidence-backed progress; done requires pasted proof.
