---
name: extract-approach
description: Writes up a hard solve - debugging that took real reasoning, architecture decisions, tricky builds, gnarly migrations - as one learnings note in the project that a less capable model can replicate cold.
disable-model-invocation: true
---

# Extract Approach

Record the reasoning while it is still in context. The solve evaporates when the session ends, the note stays with the code.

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
4. Show the user the note and its path. Write nothing outside the project.

## When NOT to use

- Mid-problem. Finish and verify the solve first; the note records what worked, not what might.
- For incidents with real user impact - write a post-mortem instead.
- For research findings - those belong in the research document itself.

## Why repo-local

The note is an ordinary file in the repo: anyone who works there can read it, review it in a pull request, or delete it. Nothing loads it by itself.

## Quick Reference

- Non-trivial solve → learnings note
- One page max, one problem per note
- Evidence pasted, reusable rule stated once
- One file, inside the project
