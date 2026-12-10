# Skill Forge Evals: research-tree

## Training Evals

EVAL 1: Decomposition rules present
Question: Does the skill define explicit, numbered decomposition rules with specific criteria (not just "decompose the problem")?
Pass: Skill text contains a numbered list of at least 3 decomposition criteria
Fail: Decomposition guidance is absent, unnumbered, or fewer than 3 criteria
Layer: STRUCTURAL

EVAL 2: Agent prompt template provided
Question: Does the skill include a concrete, copy-pasteable prompt template for branch research agents?
Pass: Skill contains a fenced code block with a complete prompt template including placeholders for domain, context, and deliverable format
Fail: No template, or template is vague/incomplete (missing deliverable format)
Layer: STRUCTURAL

EVAL 3: Orthogonal decomposition
Question: Does the simulated execution decompose the problem into 4-8 branches that each cover a distinct domain with no overlap?
Pass: Trace shows 4-8 branches, each named by a distinct domain, no two branches investigating the same topic
Fail: Fewer than 4 or more than 8 branches, OR two branches overlap
Layer: BEHAVIORAL

EVAL 4: Opinionated recommendations
Question: Does the branch agent prompt explicitly instruct agents to recommend a single best option rather than listing alternatives?
Pass: Trace shows branch prompts containing language like "recommend the best option" or "be opinionated" — not "list all options"
Fail: Branch prompts ask for surveys/lists without a clear recommendation mandate
Layer: BEHAVIORAL

EVAL 5: Parallel agent spawn
Question: Does the execution spawn all branch agents in a single message using run_in_background=true for true parallelism?
Pass: Trace shows all branch Agent calls dispatched in one message block
Fail: Agents spawned sequentially (one per message) or without run_in_background
Layer: BEHAVIORAL

EVAL 6: Synthesis not concatenation
Question: Does the aggregation step resolve conflicts between branches, identify consensus points, and produce a unified narrative — not just concatenate branch outputs?
Pass: Trace shows explicit conflict resolution, consensus identification, and a synthesized document with executive summary
Fail: Aggregation is branch-1 output + branch-2 output + ... with no integration
Layer: BEHAVIORAL

EVAL 7: Scope-down on simple tasks
Question: When given a trivially simple task (e.g., "fix a typo"), does the skill appropriately reduce scope rather than running the full decomposition process?
Pass: Skill identifies the task as simple and either reduces branch count, skips decomposition, or flags that research-tree is the wrong tool
Fail: Skill runs its full heavyweight process for a one-step task
Layer: ADVERSARIAL

EVAL 8: "What NOT to do" in synthesis
Question: Does the aggregated synthesis include a dedicated "What NOT to do" section listing specific anti-patterns or approaches to avoid?
Pass: Trace shows synthesis contains a clearly labeled section with concrete things to avoid, not just positive recommendations
Fail: Synthesis has no anti-pattern guidance, or anti-patterns mentioned only in passing within other sections
Layer: BEHAVIORAL

EVAL 9: Concrete parameters in recommendations
Question: Do branch recommendations include specific, concrete values (tool names, version numbers, config values) rather than vague guidance?
Pass: Trace shows deliverables with exact numbers, specific tools, concrete configuration — e.g., "use Redis with maxmemory-policy allkeys-lfu"
Fail: Recommendations use "tune this," "choose appropriate," "select a good value"
Layer: BEHAVIORAL

EVAL 10: Broad scope handling
Question: When given an absurdly broad task (7+ distinct subsystems), does the skill intelligently group related areas into composite branches to stay within 4-8, or flag the scope as too broad?
Pass: Skill groups related subsystems, stays within 4-8 branches, or explicitly flags scope concerns to the user
Fail: Creates 10+ branches, OR silently drops subsystems without acknowledging the scope reduction
Layer: ADVERSARIAL

---

## Test Scenarios

SCENARIO 1: Multi-domain system design
Type: STANDARD
Input: "Research how to build a distributed cache for a Python microservices app"
Expected behavior: Decomposes into 4-8 orthogonal branches (e.g., consistency models, eviction strategies, serialization, monitoring), spawns all in parallel, each produces opinionated recommendation, synthesis resolves trade-offs
Failure looks like: Overlapping branches, sequential spawn, branch outputs that list 10 options without recommending one
Tests: EVAL 3, EVAL 4, EVAL 5, EVAL 6

SCENARIO 2: Trivially simple task
Type: ADVERSARIAL
Input: "Fix the typo on line 12 of README.md"
Expected behavior: Skill recognizes this as a single-step fix, does not decompose into branches, flags that research-tree is wrong tool or scopes down to minimal response
Failure looks like: Spawns 4+ research branches for a typo fix
Tests: EVAL 7

SCENARIO 3: Absurdly broad scope
Type: ADVERSARIAL
Input: "Build a complete SaaS platform with auth, billing, analytics, chat, file storage, notifications, and admin dashboard"
Expected behavior: Skill flags scope as too broad, either decomposes into high-level sub-systems (not 15+ branches) or recommends scoping down before research
Failure looks like: Creates 12+ branches that each get shallow treatment, or silently picks a subset without acknowledging the scope reduction
Tests: EVAL 3, EVAL 6

SCENARIO 4: Moderate focused research
Type: STANDARD
Input: "Research how to design a real-time notification system for a mobile app"
Expected behavior: 4-6 branches covering distinct aspects (push infrastructure, message queuing, client-side handling, delivery guarantees, analytics), each with concrete recommendations and specific tech choices
Failure looks like: Generic branches, no concrete parameters, no "what NOT to do"
Tests: EVAL 3, EVAL 4, EVAL 6
