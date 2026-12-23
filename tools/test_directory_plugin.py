"""plugins/proof-of-done is the version for Anthropic's plugin directory.

The directory takes scripts only from Verified organizations, "receipts" is another plugin's name there, and it
refuses a plugin that makes lasting changes without a person's approval (it refused 1.0.0, which installed a hook
and rewrote CLAUDE.md). So that folder holds three of the skills under a name of their own, built by
directory_plugin.py. These tests keep it the same as what that script builds, and keep out what the directory refuses.
"""
import json
import pathlib
import re
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import directory_plugin  # noqa: E402

PLUGIN = ROOT / "plugins" / "proof-of-done"
FILES = sorted(p for p in PLUGIN.rglob("*") if not p.is_dir())
TEXTS = [p for p in FILES if p.suffix != ".png"]


def outside_fences(text):
    fence = None
    for number, line in enumerate(text.splitlines(), 1):
        mark = re.match(r"\s*(`{3,})(.*)", line)
        if mark and fence is None:
            fence = mark[1]
        elif mark and mark[1].startswith(fence or "") and not mark[2].strip():
            fence = None
        elif fence is None:
            yield number, line


class DirectoryPlugin(unittest.TestCase):
    def test_skills_are_what_the_script_builds(self):
        files = {p.relative_to(PLUGIN / "skills").as_posix(): p.read_text("utf-8") for p in FILES if PLUGIN / "skills" in p.parents}
        self.assertEqual(files, directory_plugin.build(), "run python3 tools/directory_plugin.py")

    def test_no_lasting_change_without_a_person(self):
        for path in TEXTS:
            for number, line in enumerate(path.read_text("utf-8").splitlines(), 1):
                if path.name == "README.md" and ("no hooks" in line or "changes no settings" in line):
                    continue
                self.assertNotRegex(line, r"(?i)~/|settings\.json|\bhooks?\b|CLAUDE\.md|AGENTS\.md|\bplugin install|marketplace|fully autonomous|no-checkpoint",
                                    f"{path}:{number}")
        for skill in ("skill-forge", "extract-approach"):  # these write files, so only a person starts them
            front = (PLUGIN / "skills" / skill / "SKILL.md").read_text("utf-8").split("---")[1]
            self.assertIn("\ndisable-model-invocation: true\n", front, skill)
        self.assertIn("wait for their OK", (PLUGIN / "skills" / "research-tree" / "SKILL.md").read_text("utf-8"))

    def test_only_files_the_directory_accepts(self):
        for path in FILES:
            name = str(path.relative_to(PLUGIN))
            self.assertFalse(path.is_symlink(), name)
            self.assertTrue(name in ("LICENSE", ".claude-plugin/plugin.json", ".claude-plugin/icon.png") or path.suffix == ".md", name)
            self.assertNotIn(path.name.lower(), ("claude.md", "claude.local.md", "agents.md"))
        for path in TEXTS:
            self.assertFalse(path.read_text("utf-8").startswith("#!"), path)
        self.assertLess(sum(p.stat().st_size for p in TEXTS), 500 * 1024)

    def test_no_line_that_reads_as_a_command_or_a_mention(self):
        code = re.compile(r"^\s*(#!|\$ |sudo |npm |npx |pip3? |uvx? |git clone |python3? |ba?sh |curl |wget |import |from \w+ import |def |const |function )")
        for path in TEXTS:
            text = path.read_text("utf-8")
            self.assertNotIn("!`", text, path)
            self.assertNotRegex(text, r"(curl|wget)\b[^\n]*(\||>|-O)", path)
            self.assertNotRegex(text, r"\$\{?[A-Z_]*(KEY|TOKEN|SECRET|PASSWORD)", path)
            for number, line in outside_fences(text):
                self.assertNotRegex(line, code, f"{path}:{number}")
                self.assertNotRegex(re.sub(r"`[^`]*`", "", line), r"(?<!\w)@\w", f"{path}:{number}")

    def test_manifest_has_its_own_name_and_no_components(self):
        manifest = json.loads((PLUGIN / ".claude-plugin" / "plugin.json").read_text())
        self.assertNotIn("receipts", manifest["name"])
        self.assertFalse({"hooks", "mcpServers", "lspServers", "commands", "agents", "experimental"} & manifest.keys())


if __name__ == "__main__":
    unittest.main()
