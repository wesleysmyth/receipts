---
name: workspace-standards
description: Use when setting up or upgrading a project's CLAUDE.md/AGENTS.md, when a project keeps producing quality drift, or when standards need to be executable by weaker models. Rewrites the project instruction layer as an operating manual with checkable criteria, named failure modes, and escalation rules - judgment to author, ordinary intelligence to apply.
---

# Workspace Standards

The highest-value artifact a strong model leaves behind is a standard: an answer helps once, a standard upgrades every answer after it. This skill (re)writes a project's instruction layer at a level a less capable model can follow but could not author.

## Scope Gate

Requires a real project with history to learn from (code, commits, existing instructions, learnings notes). On an empty scaffold, stop and say the project needs work history first; a standard invented without evidence is adjectives.

## Arguments

| Argument | Default | Description |
|----------|---------|-------------|
| `path` | cwd | Project root to analyze |
| `--claude-only` | off | Skip the portable AGENTS.md emit; only write CLAUDE.md |

## Phase 1: Read the project and how its owner works

1. Existing `CLAUDE.md`, `AGENTS.md`, `.claude/rules/`, `learnings/`, README, CI config.
2. `git log --oneline -50` plus recent diffs: what actually changes, what gets reverted, what gets fixed twice.
3. Build, test, and lint commands that are actually used (package scripts, Makefile, CI steps).
4. Recurring corrections: grep learnings/ and any memory notes for repeated mistakes.

## Phase 2: Write the operating manual

Rewrite the project `CLAUDE.md` with exactly these sections, in this order:

1. **What this is** - two lines, no more.
2. **Commands** - the ones actually used: build, test, lint, run, deploy.
3. **Conventions** - the ones followed today plus the ones the evidence says to add. One pattern per decision; when two conflict, pick one and state why.
4. **Failure modes** - the mistakes a weaker model will make in THIS codebase, each named, each with the rule that prevents it. Source these from git history and learnings, not imagination.
5. **Quality bar** - per deliverable type, as checkable criteria, not adjectives. "Endpoint returns the standard error shape; handler under 60 lines; test covers the failure path" beats "write robust handlers". If a criterion cannot be checked by a command or an artifact, rewrite it until it can.
6. **Escalation** - the exact conditions to stop and ask versus proceed: what is reversible, what is not, who owns which decision.
7. **Knowledge** - pointers, not content: "before starting, read the relevant pages from <the team's docs path or URL>; ground business claims in a cited page; read learnings/ before repeating old mistakes."

Keep it under 200 lines. Detail that only matters sometimes goes to path-scoped `.claude/rules/*.md` (frontmatter `paths:` globs) so it loads only when relevant files are touched.

## Phase 3: Portability emit (default on)

1. Write the harness-agnostic subset (sections 1-6, plain markdown, no Claude-only tool names) to the project `AGENTS.md`.
2. Reduce `CLAUDE.md` to `@AGENTS.md` on line 1 plus the Claude-only extras (skills, hooks, MCP pointers) below. **Why:** Claude Code does not read AGENTS.md natively (anthropics/claude-code#6235); the import is the documented coexistence pattern, and every other major harness reads AGENTS.md directly.

## Phase 4: Propose the three skills

Name the 3 project skills that would save the most hours, one line each: trigger, procedure, proof-of-done. Write any of them in full on approval. Wire enforcement candidates to `/quality-gate` instead of prose.

## Common Mistakes

- Adjective standards ("clean", "robust", "high quality"). Every bar must be checkable.
- Inventing failure modes instead of mining git history and learnings for real ones.
- Bloating always-on context: over 200 lines, move detail to path-scoped rules or skills.
- Writing for the authoring model. The reader is the weakest model that will ever open this repo.

## Quick Reference

- Mine evidence first: git log, CI, learnings, corrections
- Manual sections: what/commands/conventions/failure modes/quality bar/escalation/knowledge
- Criteria, not adjectives; one pattern per decision
- AGENTS.md portable core + CLAUDE.md `@import` wrapper
- Under 200 lines always-on; path-scoped rules for the rest
