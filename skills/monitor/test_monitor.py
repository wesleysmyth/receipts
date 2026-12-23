#!/usr/bin/env python3
"""End-to-end tests for monitor.py. Each test drives the real script in a subprocess,
because the exit codes and the typed wake line are the contract a harness relies on.

Run: python3 -m unittest skills/monitor/test_monitor.py
"""
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest

SCRIPT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "monitor.py")


def wait_for(text, read, seconds=30):
    """Read again until the text is there. Returns the last reading, for the assertion."""
    deadline = time.time() + seconds
    while text not in (seen := read()) and time.time() < deadline:
        time.sleep(0.1)
    return seen


class MonitorTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.env = {**os.environ, "MONITOR_STATE_DIR": os.path.join(self.tmp, "state")}
        # Never reach the operator's own tmux server or pane.
        self.env.pop("TMUX", None)
        self.env.pop("TMUX_PANE", None)

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def monitor(self, *argv, env=None, timeout=60):
        return subprocess.run([sys.executable, SCRIPT, *argv], env=env or self.env,
                              capture_output=True, text=True, timeout=timeout)

    def test_met_exits_0_and_claim_stands_backups_down_once(self):
        # A harness wakes on the job ending; exit 0 must mean the thing happened.
        r = self.monitor("wait", "--id", "t-met", "--check", "true", "--label", "already true")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("t-met MET", r.stdout)
        self.assertIn("claimed", self.monitor("claim", "t-met").stdout)
        self.assertIn("already claimed", self.monitor("claim", "t-met").stdout)

    def test_deadline_exits_4(self):
        # A wait that never resolves must still wake the session.
        r = self.monitor("wait", "--id", "t-deadline", "--check", "false", "--every", "5", "--deadline", "2s")
        self.assertEqual(r.returncode, 4, r.stdout + r.stderr)
        self.assertIn("DEADLINE", r.stdout)

    def test_guarded_pid_exiting_first_is_gone_exit_3(self):
        # When the producer dies, the session must wake to investigate, not wait forever.
        sleeper = subprocess.Popen(["sleep", "1"])
        try:
            r = self.monitor("wait", "--id", "t-gone", "--check", "false", "--every", "5", "--pid", str(sleeper.pid))
        finally:
            sleeper.wait()
        self.assertEqual(r.returncode, 3, r.stdout + r.stderr)
        self.assertIn("GONE", r.stdout)

    def test_unrunnable_check_is_broken_exit_2(self):
        # A typo in the check must fail fast instead of polling a command that can never pass.
        r = self.monitor("wait", "--id", "t-broken", "--check", "no-such-command-for-monitor-test")
        self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
        self.assertIn("BROKEN", r.stdout)

    def test_live_waiter_is_listed_refuses_a_second_check_and_cancels(self):
        waiter = subprocess.Popen([sys.executable, SCRIPT, "wait", "--id", "t-live", "--check", "false", "--every", "5"],
                                  env=self.env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            listed = f"wait pid {waiter.pid} live"
            self.assertIn(listed, wait_for(listed, lambda: self.monitor("list").stdout))
            # One thing per id: arming the same id with another check is refused.
            self.assertEqual(self.monitor("wait", "--id", "t-live", "--check", "true").returncode, 5)
            self.assertIn("cancelled", self.monitor("cancel", "t-live").stdout)
            self.assertEqual(waiter.wait(timeout=20), 143)
        finally:
            if waiter.poll() is None:
                waiter.kill()

    @unittest.skipUnless(shutil.which("tmux"), "tmux not installed")
    def test_nudge_types_the_wake_line_into_its_own_pane(self):
        # Private tmux server: TMUX_TMPDIR moves the socket and TMUX is unset.
        self.env["TMUX_TMPDIR"] = self.tmp

        def tmux(*argv):
            return subprocess.run(["tmux", *argv], env=self.env, capture_output=True, text=True)

        self.assertEqual(tmux("new-session", "-d", "-s", "mt", "-x", "220", "-y", "20", "cat").returncode, 0)
        try:
            pane = tmux("display-message", "-p", "-t", "mt", "#{pane_id}").stdout.strip()
            # tmux starts cat through a shell. Armed before that is over, the waiter finds another program in its pane and refuses.
            self.assertIn("cat", wait_for("cat", lambda: tmux("display-message", "-p", "-t", pane, "#{pane_current_command}").stdout))
            r = self.monitor("nudge", "--id", "t-nudge", "--check", "true", "--label", "nudge test",
                             env={**self.env, "TMUX_PANE": pane})
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            line = "[monitor t-nudge] met"
            self.assertIn(line, wait_for(line, lambda: tmux("capture-pane", "-p", "-t", pane).stdout))
            # The line is on the screen half a second before the waiter presses Enter and records it.
            note = "nudge typed into pane"
            self.assertIn(note, wait_for(note, lambda: self.monitor("claim", "t-nudge").stdout))
        finally:
            tmux("kill-server")


if __name__ == "__main__":
    unittest.main()
