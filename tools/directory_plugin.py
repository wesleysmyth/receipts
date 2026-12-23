"""Builds plugins/proof-of-done, the version for Anthropic's plugin directory, from skills/.

    python3 tools/directory_plugin.py

The directory refuses a plugin that makes lasting changes without a person's approval. So quality-gate
(installs a hook) and workspace-standards (rewrites CLAUDE.md) are left out, and the other skills get the
changes below: a person starts them or agrees first, and they write only inside the project.
Everything else in the copies is the original text.
"""
import pathlib
import shutil

ROOT = pathlib.Path(__file__).resolve().parent.parent
TARGET = ROOT / "plugins" / "proof-of-done" / "skills"

CHANGES = {
    "research-tree/SKILL.md": [
        ("Launch all research agents **in parallel** using `run_in_background=true`.\n",
         "Tell the user how many agents you want to start and what each one looks into, and wait for their OK. "
         "Then launch all research agents **in parallel** using `run_in_background=true`.\n"),
        ("   - Create a read-only worktree per research branch\n",
         "   - Create a worktree per research branch in a folder inside the project, use it only for reading, and remove it when the branch is done\n"),
    ],
    "extract-approach/SKILL.md": [
        ("description: Use after solving any non-trivial problem - debugging that took real reasoning, architecture decisions, "
         "tricky builds, gnarly migrations. Documents the approach as a repo-local learnings note a less capable model can replicate "
         "cold. Also fires on \"write this up\", \"capture this approach\", \"how did we solve this\".\n",
         "description: Writes up a hard solve - debugging that took real reasoning, architecture decisions, tricky builds, gnarly "
         "migrations - as one learnings note in the project that a less capable model can replicate cold.\n"
         "disable-model-invocation: true\n"),
        ("A solution without its learnings note is unfinished work - the solve evaporates when the session ends, the note compounds forever.",
         "The solve evaporates when the session ends, the note stays with the code."),
        ("4. If the rule generalizes across projects, also copy it to wherever you keep cross-project notes. The repo note stays either way.\n",
         "4. Show the user the note and its path. Write nothing outside the project.\n"),
        ("The note travels with the repo: every future session, any model, any harness reads it from the working tree without a notes "
         "system, MCP servers, or memory. **Why:** repo files reach models that nothing else reaches.",
         "The note is an ordinary file in the repo: anyone who works there can read it, review it in a pull request, or delete it. "
         "Nothing loads it by itself."),
        ("- Non-trivial solve → learnings note before moving on\n", "- Non-trivial solve → learnings note\n"),
        ("- Cross-project rule → also copy it to your cross-project notes\n", "- One file, inside the project\n"),
    ],
    "skill-forge/SKILL.md": [
        ("description: Autonomous skill optimization using autoresearch-inspired loop — extracts binary evals from skill text, scores "
         "via 3-layer evaluation (structural, behavioral dry-run, adversarial), mutates one change at a time, keeps improvements, "
         "discards regressions, and loops until you say stop\n",
         "description: Measures and improves one skill in your project — extracts binary evals from the skill's text, scores via 3-layer "
         "evaluation (structural, behavioral dry-run, adversarial), then, once you agree, tries one change at a time on a git branch of "
         "its own, keeps improvements, and discards regressions\n"
         "disable-model-invocation: true\n"),
        ("Skill Forge autonomously evaluates and improves", "Skill Forge evaluates and improves"),
        ("| `--no-checkpoint` | false | Skip eval review checkpoint, run fully autonomous |\n", ""),
        ("2. `~/.claude/skills/{name}/SKILL.md`\n3. `~/.claude/commands/{name}.md`\n4. Treat as literal path\n",
         "2. A path inside the current project\n\n"
         "Work only on a skill inside the current project. If a path leads outside it, stop and say so: a change there would reach "
         "other projects too.\n"),
        ("If no target skill is found at any resolved path, ask the user.\n\n---\n",
         "If no target skill is found at any resolved path, ask the user.\n\n"
         "## Ask before the first change\n\n"
         "Before you write the first file, tell the user:\n\n"
         "- which skill file will be edited, and in which repository\n"
         "- that every edit goes to the branch `skill-forge/{skill-name}`, and which branch they are on now\n"
         "- which files will be added next to the skill (Step 2.2)\n\n"
         "Start only when they agree. With `--baseline-only`, the skill itself stays unchanged: say so, and name the files.\n\n---\n"),
        ("**If `--no-checkpoint`:** Skip this step entirely and proceed directly to baseline scoring. The evals and scenarios are used as-is.\n\n", ""),
        ("The target skill must live in a git repository (a dotfiles or skills repo). All git operations happen in that repo. "
         "If the skill is not under git, stop and ask",
         "The target skill must live in the current project's git repository. All git operations happen there. "
         "If the skill is not under git, stop and ask"),
        ("| `SKILL.md` | Improved version (in place) |\n", "| `SKILL.md` | Improved version, on the `skill-forge/{skill-name}` branch |\n"),
        ("User can merge, cherry-pick, or discard the branch.\n",
         "User can merge, cherry-pick, or discard the branch. Never merge on your own: ask, then switch back to the branch the user was on, "
         "and list the files from Step 2.2 that are still in the skill's directory, so that they can delete them.\n"),
        ("| Running without reviewing evals first | Always review evals unless `--no-checkpoint` |\n",
         "| Running without reviewing evals first | Always review evals |\n"),
        ("- **Worked example:** `skills/research-tree/` in this repo holds the artifacts of a real run (baseline, evals, worklog, state log)\n", ""),
    ],
}


def build():
    """{path below skills/: text} for every file of the directory version."""
    files = {}
    for skill in sorted({name.split("/")[0] for name in CHANGES}):
        folder = ROOT / "skills" / skill
        for source in [folder / "SKILL.md", *sorted((folder / "references").glob("*.md"))]:
            name = source.relative_to(ROOT / "skills").as_posix()
            text = source.read_text("utf-8")
            for old, new in CHANGES.get(name, []):
                if text.count(old) != 1:
                    raise SystemExit(f"{name}: expected this text once, found it {text.count(old)} times. Update CHANGES:\n{old}")
                text = text.replace(old, new)
            files[name] = text
    return files


if __name__ == "__main__":
    if TARGET.exists():
        shutil.rmtree(TARGET)
    for name, text in build().items():
        path = TARGET / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, "utf-8")
        print(path.relative_to(ROOT))
