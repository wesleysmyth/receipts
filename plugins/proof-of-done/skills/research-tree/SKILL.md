---
name: research-tree
description: Use when a problem requires deep multi-domain research before implementation — decomposes the domain into orthogonal branches, spawns parallel specialized research agents, allows recursive sub-delegation, then aggregates all branches into a unified synthesis document
---

# Research Tree

Parallel multi-domain research with tree-structured delegation and bottom-up aggregation.

## Overview

**Core principle:** No complex problem fits in one agent's context window. Decompose, parallelize, aggregate.

```dot
digraph tree {
    rankdir=TB;
    node [shape=box];

    problem [label="DECOMPOSE\nParse problem into\northogonal domains" shape=oval];
    branch1 [label="Branch 1\nSpecialized Agent"];
    branch2 [label="Branch 2\nSpecialized Agent"];
    branch3 [label="Branch N\nSpecialized Agent"];
    sub1 [label="Sub-branch\n(recursive)" style=dashed];
    sub2 [label="Sub-branch\n(recursive)" style=dashed];
    monitor [label="MONITOR\nWait for all branches"];
    aggregate [label="AGGREGATE\nCollapse tree into\nunified synthesis" shape=oval];
    output [label="OUTPUT\nExecution-ready document" shape=doubleoctagon];

    problem -> branch1;
    problem -> branch2;
    problem -> branch3;
    branch1 -> sub1 [style=dashed];
    branch2 -> sub2 [style=dashed];
    branch1 -> monitor;
    branch2 -> monitor;
    branch3 -> monitor;
    sub1 -> monitor [style=dashed];
    sub2 -> monitor [style=dashed];
    monitor -> aggregate;
    aggregate -> output;
}
```

## Workflow

### Step 1: DECOMPOSE

**Scope gate:** Before decomposing, assess whether the problem genuinely requires multi-domain research. If the task is a single-step action (fixing a typo, renaming a variable, adding a config line) or has only one domain of investigation, do NOT decompose — state that research-tree is not the right tool for this task and suggest handling it directly. Only proceed with decomposition if the problem has at least 2 distinct domains that benefit from parallel investigation.

Parse the user's problem into **orthogonal research domains** — areas that can be investigated independently without overlap.

**Decomposition rules:**
1. Each branch covers a distinct domain of expertise
2. Branches should NOT duplicate each other's work
3. Aim for 4-8 branches (fewer = underexplored, more = coordination overhead)
4. Each branch should be answerable by a single focused investigation
5. Name branches by their domain expertise, not by task

**Example decompositions:**

| Problem | Branches |
|---------|----------|
| "Build a 3D system visualizer" | System topology, 3D rendering tech, UX/interaction, visual design, physics/animation, architecture |
| "Design a distributed cache" | Consistency models, eviction strategies, network partitioning, serialization formats, monitoring |
| "Build a recommendation engine" | Collaborative filtering, content-based methods, cold start, A/B testing, data pipeline |

### Step 2: SPAWN

Tell the user how many agents you want to start and what each one looks into, and wait for their OK. Then launch all research agents **in parallel** using `run_in_background=true`.

**Agent selection:**
- Use `subagent_type=Explore` for codebase investigation
- Use `subagent_type=general-purpose` for web research + codebase hybrid
- Use domain-specific agents when available (e.g., `backend-development:backend-architect` for architecture questions)

**Prompt template for each branch:**

```
You are a world-class expert in [DOMAIN]. Research the following thoroughly:

## Problem Context
[Brief description of the overall problem]

## Your Research Focus
[Specific domain this branch covers]

## What to Investigate
1. [Specific question 1]
2. [Specific question 2]
3. [Specific question 3]

## Deliverable
Produce a comprehensive research report covering:
- Current state of the art
- Available tools/libraries with comparison tables
- Concrete recommendations with exact parameters/values
- Prior art and references
- Trade-offs and what NOT to do

## Constraints
- [Project-specific constraints]
- Include sources/citations for all claims
- Be opinionated — recommend the best option, don't just list alternatives

You may spawn sub-agents for deeper investigation of specific topics within your domain.
```

**Key:** Tell each agent to be opinionated. A research report that lists 10 options without recommending one is useless.

### Step 3: MONITOR

Wait for all branches to complete. Track progress:

```python
research_state = {
    "branches": [
        {"name": "System Topology", "agent_id": "abc123", "status": "completed"},
        {"name": "3D Rendering", "agent_id": "def456", "status": "running", "tools_used": 15},
        # ...
    ],
    "completed": 4,
    "total": 6,
}
```

Use `TaskOutput` with `block=false` to check status without waiting.

**If a branch fails or times out:** Re-dispatch the failed branch once with the same prompt. If it fails again, mark it as failed and proceed with the remaining branches — partial results from N-1 branches are more valuable than blocking on one failure. Note the failed branch in the synthesis as a gap that may need manual follow-up.

### Step 4: AGGREGATE

Once all branches complete, **collapse the tree** into a single synthesis document:

1. **Read all outputs** — Pull full results from each agent
2. **Resolve conflicts** — When branches disagree, use domain expertise to pick the winner
3. **Identify consensus** — Note where multiple branches independently reached the same conclusion (strong signal)
4. **Synthesize** — Write a unified document that:
   - Opens with an executive summary
   - States the unanimous findings
   - Provides a concrete recommendation with exact parameters
   - Includes a "What NOT to do" section
   - Is execution-ready (an implementation team could start building from it)

### Step 5: OUTPUT

Write the final synthesis to a file (typically `tasks/<project>-plan.md`) and present a summary to the user.

## Branch Design Principles

| Principle | Why |
|-----------|-----|
| **Orthogonal domains** | Overlapping branches waste compute and create conflicting advice |
| **Expert framing** | Tell each agent they are a "world-class expert in X" — it activates deeper reasoning |
| **Opinionated output** | "Recommend the best option" beats "list all options" |
| **Concrete parameters** | "Use repulsion strength -400" beats "tune the repulsion strength" |
| **Recursive delegation** | Let branches spawn sub-agents for deep dives — the tree grows organically |
| **4-8 branches** | Sweet spot between thoroughness and coordination cost |

## Fresh Context per Agent

Each research agent should operate with maximum context clarity:

1. **Worktree isolation** (when codebase research is needed):
   - Create a worktree per research branch in a folder inside the project, use it only for reading, and remove it when the branch is done
   - Agent's prompt includes only the relevant file paths
   - No cross-contamination from other branches

2. **Context scoping:**
   - Each agent receives ONLY the context relevant to its domain
   - Do NOT include the full conversation history
   - Include: problem statement + domain-specific file list + constraints
   - Exclude: other domains' findings, previous session context

3. **Sub-delegation with isolation:**
   - When an agent spawns sub-agents, each sub-agent gets its OWN prompt
   - Sub-agents should NOT reference the parent agent's other findings
   - This prevents context window pollution and confirmation bias

## Common Mistakes

| Mistake | Fix |
|---------|-----|
| Branches that overlap | Redraw domain boundaries until each is distinct |
| Too many branches (>10) | Merge related domains into composite branches |
| Generic prompts | Include project-specific context, constraints, and code paths |
| Not reading all outputs | Every branch might contain a critical insight — read them all |
| Aggregating by concatenation | Synthesize, don't concatenate. Resolve conflicts. State consensus. |
| Skipping "What NOT to do" | Knowing what to avoid is as valuable as knowing what to build |

## State Tracking

```python
tree_state = {
    "problem": "description",
    "branches": [],      # List of {name, agent_id, status, output_file}
    "synthesis_file": "", # Path to final aggregated document
    "consensus": [],      # Points where multiple branches agreed
    "conflicts": [],      # Points where branches disagreed + resolution
}
```

## Integration

**Complements:** an implementation phase — research-tree discovers WHAT to build; hand the synthesis to whatever builds it.
**Uses:** `Explore` agents for codebase investigation, `general-purpose` agents for web research.
