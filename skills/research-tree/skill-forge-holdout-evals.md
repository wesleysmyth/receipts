# Skill Forge Holdout Evals: research-tree
# SCORING ONLY — this file is read exclusively by the holdout scorer subagent.
# The main loop orchestrator must NEVER read this file.

EVAL H1: Aggregation protocol defined
Question: Does the skill define explicit, numbered steps for how to synthesize branch outputs (not just "aggregate the results")?
Pass: Skill text contains a numbered or bulleted list of at least 3 specific aggregation actions (e.g., "resolve conflicts," "identify consensus," "write executive summary")
Fail: Aggregation guidance is absent, vague ("combine the outputs"), or fewer than 3 specific actions
Layer: STRUCTURAL

EVAL H2: Project-specific context in prompts
Question: When simulated, does the execution include project-specific context (file paths, constraints, architecture decisions) in each branch agent's prompt rather than generic boilerplate?
Pass: Branch prompts reference specific project details from the user's input, not just generic placeholders
Fail: Branch prompts are generic templates with no project-specific customization
Layer: ADVERSARIAL

EVAL H3: Branch failure handling
Question: Does the skill text specify what to do if a branch agent fails, times out, or produces empty/low-quality output?
Pass: Skill includes error handling instructions for failed branches (retry, skip, alert user, etc.)
Fail: No error handling — implicit assumption all branches succeed
Layer: STRUCTURAL
