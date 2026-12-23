---
name: extract-approach
description: Use after solving any non-trivial problem - debugging that took real reasoning, architecture decisions, tricky builds, gnarly migrations. Documents the approach as a repo-local learnings note a less capable model can replicate cold. Also fires on "write this up", "capture this approach", "how did we solve this".
---

# Extract Approach

Record the reasoning while it is still in context. A solution without its learnings note is unfinished work - the solve evaporates when the session ends, the note compounds forever.

## Scope Gate

Trivial fixes earn no note: typos, renames, one-liners, config toggles, anything solved on the first obvious attempt. If the solve required no real decomposition or judgment calls, stop here and say so.

## Steps

1. Write `learnings/<YYYY-MM-DD>-<slug>.md` at the repo root (create `learnings/` if missing). Outside a repo, write it in the project working directory.
2. Use exactly this shape, under one page:

   ```markdown
   # <the problem, in one line>

   ## Approach
   How the problem was decomposed, in plain numbered steps.

   ## Judgment calls
   What was deliberately NOT done, and why.

   ## Reusable rule
   The one-line principle a future model should apply when it smells a similar problem.

   ## Evidence
   The command or test output that proved the fix, pasted or referenced by path.
   ```

3. Write for a weaker model reading it cold: name the files, name the commands, no "as discussed above".
4. If the rule generalizes across projects, also copy it to wherever you keep cross-project notes. The repo note stays either way.

## When NOT to use

- Mid-problem. Finish and verify the solve first; the note records what worked, not what might.
- For incidents with real user impact - write a post-mortem instead.
- For research findings - those belong in the research document itself.

## Why repo-local

The note travels with the repo: every future session, any model, any harness reads it from the working tree without a notes system, MCP servers, or memory. **Why:** repo files reach models that nothing else reaches.

## Quick Reference

- Non-trivial solve → learnings note before moving on
- One page max, one problem per note
- Evidence pasted, reusable rule stated once
- Cross-project rule → also copy it to your cross-project notes
