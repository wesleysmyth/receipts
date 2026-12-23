"""End to end: the real Claude Code, the real hooks, a scripted stand-in for the model. No tokens, no network."""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
SKILL = HERE.parent / "skills/quality-gate/SKILL.md"
ALWAYS_BLOCKS = "echo 'tests fail' >&2; exit 2"
GIVES_UP_AT_ONCE = """grep -q '"stop_hook_active": *true' && exit 0; echo 'tests fail' >&2; exit 2"""


@unittest.skipUnless(shutil.which("claude"), "needs Claude Code on PATH")
class StuckAgent(unittest.TestCase):
    def setUp(self):
        self.project = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.project, ignore_errors=True)
        (self.project / ".claude").mkdir()

    def stop_hook(self, command, env=None):
        settings = {"env": env or {}, "hooks": {"Stop": [{"hooks": [{"type": "command", "command": command}]}]}}
        (self.project / ".claude/settings.json").write_text(json.dumps(settings))

    def run_it(self, path=os.environ["PATH"]):
        return subprocess.run(
            [sys.executable, str(HERE / "stuck_agent.py"), str(self.project)],
            capture_output=True, text=True, timeout=170,
            # As if started from a session with a raised limit, which must not change the verdict.
            env={**os.environ, "PATH": path, "CLAUDE_CODE_STOP_HOOK_BLOCK_CAP": "999"},
        )

    def test_a_plain_hook_traps_an_agent_that_uses_tools(self):
        # The reason this script exists: with words only, the same hook looks safe.
        self.stop_hook(ALWAYS_BLOCKS)
        done = self.run_it()
        self.assertEqual(done.returncode, 1, done.stdout + done.stderr)
        self.assertRegex(done.stdout, r"only talks: +sent back 8 times, then released")
        self.assertRegex(done.stdout, r"uses tools: +sent back 25 times, still not released")

    def test_the_demo_needs_no_project_and_leaves_none_behind(self):
        # The first thing a visitor runs: it has to show the difference between the two lines by itself.
        done = subprocess.run([sys.executable, str(HERE / "stuck_agent.py"), "--demo"], capture_output=True, text=True,
                              timeout=170, cwd=self.project, env={**os.environ, "TMPDIR": str(self.project)})
        self.assertEqual(done.returncode, 1, done.stdout + done.stderr)
        self.assertRegex(done.stdout, r"only talks: +sent back 8 times, then released")
        self.assertRegex(done.stdout, r"uses tools: +sent back 25 times, still not released")
        self.assertEqual(list(self.project.rglob("test_demo.py")), [])

    def test_the_published_gate_lets_go(self):
        # Taken out of SKILL.md, so a change there that breaks the limit fails here.
        text = SKILL.read_text()
        script = re.search(r"^ {3}```bash\n(.*?)^ {3}```", text, re.S | re.M).group(1)
        gate = self.project / ".claude/hooks/require-green.sh"
        gate.parent.mkdir()
        gate.write_text(re.sub(r"(?m)^ {3}", "", script).replace("<CHECK_COMMAND>", "false"))
        gate.chmod(0o755)
        (self.project / ".claude/gate-on").touch()
        # Started as published, by its #!/bin/bash line: on a Mac that is bash 3.2.
        self.stop_hook("$CLAUDE_PROJECT_DIR/.claude/hooks/require-green.sh")
        done = self.run_it()
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertEqual(done.stdout.count("sent back 8 times, then released"), 2)

    def test_says_when_a_hook_gives_up_after_one_try(self):
        self.stop_hook(GIVES_UP_AT_ONCE)
        done = self.run_it()
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertEqual(done.stdout.count("sent back 1 time, then released"), 2)

    def test_a_hook_that_never_blocks_is_not_a_pass(self):
        # Green checks or a gate that is switched off would otherwise read as "safe".
        self.stop_hook("exit 0")
        done = self.run_it()
        self.assertEqual(done.returncode, 2, done.stdout + done.stderr)
        self.assertIn("never blocked", done.stdout)

    def test_a_project_with_its_own_gateway_still_gets_a_verdict(self):
        # Project settings can point Claude Code at another server. The stand-in has to win, or real tokens are spent.
        self.stop_hook(GIVES_UP_AT_ONCE, env={"ANTHROPIC_BASE_URL": "http://127.0.0.1:9", "ANTHROPIC_API_KEY": "real"})
        done = self.run_it()
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertEqual(done.stdout.count("sent back 1 time, then released"), 2)

    def test_a_project_on_bedrock_still_talks_to_the_stand_in(self):
        # Another provider ignores the stand-in's address, so this would spend real tokens.
        self.stop_hook(GIVES_UP_AT_ONCE, env={"CLAUDE_CODE_USE_BEDROCK": "1", "ANTHROPIC_AUTH_TOKEN": "real",
                                              "ANTHROPIC_BEDROCK_BASE_URL": "http://127.0.0.1:9"})
        done = self.run_it()
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertEqual(done.stdout.count("sent back 1 time, then released"), 2)

    def test_hooks_that_ask_a_model_get_no_verdict(self):
        # Their own model calls would reach the stand-in and be counted as blocks.
        hooks = {"Stop": [{"hooks": [{"type": "agent", "prompt": "Do the tests pass?"}]}]}
        (self.project / ".claude/settings.json").write_text(json.dumps({"hooks": hooks}))
        done = self.run_it()
        self.assertEqual(done.returncode, 2, done.stdout + done.stderr)
        self.assertIn("asks a model", done.stdout)

    def test_a_wrong_path_is_not_read_as_trapped(self):
        shutil.rmtree(self.project)
        done = self.run_it()
        self.assertEqual(done.returncode, 2, done.stdout + done.stderr)

    def test_a_crash_is_not_read_as_trapped(self):
        (self.project / ".claude/settings.json").write_text('["not an object"]')
        done = self.run_it()
        self.assertEqual(done.returncode, 2, done.stdout + done.stderr)

    def run_with_fake_claude(self, script):
        fake = self.project / "bin/claude"
        fake.parent.mkdir()
        fake.write_text(f"#!/bin/sh\n{script}\n")
        fake.chmod(0o755)
        return self.run_it(path=f"{fake.parent}:/usr/bin:/bin")

    def test_claude_code_failing_halfway_is_not_a_pass(self):
        ask = """curl -s -H "x-api-key: $ANTHROPIC_API_KEY" -d '{"tools": [1]}' "$ANTHROPIC_BASE_URL/v1/messages" """
        done = self.run_with_fake_claude(f"{ask}; {ask}; exit 1")
        self.assertEqual(done.returncode, 2, done.stdout + done.stderr)
        self.assertIn("sent back 1 time, but Claude Code failed", done.stdout)

    def test_no_answer_from_claude_code_is_not_a_pass(self):
        done = self.run_with_fake_claude("echo 'something broke'")
        self.assertEqual(done.returncode, 2, done.stdout + done.stderr)
        self.assertIn("something broke", done.stdout)


if __name__ == "__main__":
    unittest.main()
