"""plugins/proof-of-done is the version for Anthropic's plugin directory.

The directory takes scripts only from Verified organizations, and "receipts" is another plugin's name there.
So that folder holds Markdown copies of five skills under a name of their own. These tests keep the copies
the same as the originals, and keep out what the directory refuses.
"""
import json
import pathlib
import re
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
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
    def test_skills_are_copies_of_the_originals(self):
        for copy in (PLUGIN / "skills").rglob("*.md"):
            original = ROOT / copy.relative_to(PLUGIN)
            self.assertEqual(copy.read_bytes(), original.read_bytes(), f"copy {original} to {copy}")
        for skill in (PLUGIN / "skills").iterdir():
            names = {p.name for p in (ROOT / "skills" / skill.name / "references").glob("*.md")}
            self.assertEqual({p.name for p in (skill / "references").glob("*.md")}, names, f"references of {skill.name}")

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
