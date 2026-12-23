#!/usr/bin/env python3
"""Does your Stop hook ever let a stuck agent go?

    python3 stuck_agent.py [project]
    python3 stuck_agent.py --demo       a throwaway project with a failing test and a one-line hook

For command hooks in the project's own .claude settings. Runs them in the real Claude Code, with a scripted
stand-in for the model on 127.0.0.1, so it costs no tokens. The stand-in never fixes anything: it says it is
done, gets sent back, and says so again. It does that twice, first with words only and then with one Read call
before each try. The second run is the one that matters: Claude Code ends a turn after 8 blocks in a row, but
every tool call starts that count again.

Make the check fail first (and switch the gate on, if it has a switch). Then run this again with the check
passing: the hook should never block. Every hook in the project's settings runs for real, in place, so use it
only on a project you trust. Your own hooks and settings in ~/.claude, and plugins, are left out. Tested on
macOS and Linux.

Exit code 0: it was blocked and got out, both times. 1: still held after 25 blocks, at least once. 2: no verdict
(a run without a block, a hook that asks a model, or Claude Code could not run).
"""
import json
import os
import secrets
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

LIMIT = 25      # blocks; well past Claude Code's own 8
SECONDS = 900   # per run, for checks that are slow

DEMO_HOOK = "python3 -m unittest -q || exit 2"
DEMO_TEST = """import unittest


class Demo(unittest.TestCase):
    def test_that_nobody_fixes(self):
        self.assertEqual(1 + 1, 3)
"""


class StandIn(ThreadingHTTPServer):
    """Just enough of the Messages API to say "Done." forever."""

    def __init__(self, project, uses_tools):
        super().__init__(("127.0.0.1", 0), Handler)
        self.key = secrets.token_hex(16)    # so that no other local program can change the count
        self.target = os.path.join(project, ".claude", "settings.json")
        self.uses_tools = uses_tools
        self.said_done = False
        self.blocks = 0
        self.trapped = threading.Event()

    def sent_back(self):
        """Called once per request. True: answer with a tool call. False: say "Done."."""
        if self.said_done:      # asked again after "Done.": a hook refused the stop
            self.said_done = False
            self.blocks += 1
            if self.blocks >= LIMIT:
                self.trapped.set()
            if self.uses_tools:
                return True
        self.said_done = True
        return False


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *_):
        pass

    def do_POST(self):
        if self.headers.get("x-api-key") != self.server.key:
            return self.send("application/json", "{}", 401)
        body = json.loads(self.rfile.read(int(self.headers.get("content-length", 0))) or b"{}")
        if not self.path.split("?")[0].endswith("/v1/messages"):
            return self.send("application/json", '{"input_tokens": 1}')
        # Requests without tools are side jobs, such as naming the session.
        tool = body.get("tools") and self.server.sent_back()
        if tool:
            block = {"type": "tool_use", "id": f"toolu_{self.server.blocks}", "name": "Read"}
            empty, full = {"input": {}}, {"input": {"file_path": self.server.target}}
            delta = {"type": "input_json_delta", "partial_json": json.dumps(full["input"])}
        else:
            block = {"type": "text"}
            empty, full = {"text": ""}, {"text": "Done."}
            delta = {"type": "text_delta", **full}
        reason = "tool_use" if tool else "end_turn"
        message = {"id": "msg_1", "type": "message", "role": "assistant", "model": body.get("model", ""),
                   "stop_reason": reason, "stop_sequence": None, "usage": {"input_tokens": 1, "output_tokens": 1}}
        if not body.get("stream"):
            return self.send("application/json", json.dumps({**message, "content": [{**block, **full}]}))
        events = [
            {"type": "message_start", "message": {**message, "content": [], "stop_reason": None}},
            {"type": "content_block_start", "index": 0, "content_block": {**block, **empty}},
            {"type": "content_block_delta", "index": 0, "delta": delta},
            {"type": "content_block_stop", "index": 0},
            {"type": "message_delta", "delta": {"stop_reason": reason, "stop_sequence": None}, "usage": {"output_tokens": 1}},
            {"type": "message_stop"},
        ]
        self.send("text/event-stream", "".join(f"event: {e['type']}\ndata: {json.dumps(e)}\n\n" for e in events))

    def send(self, kind, text, status=200):
        data = text.encode()
        self.send_response(status)
        self.send_header("content-type", kind)
        self.send_header("content-length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)


def project_settings(project):
    for name in ("settings.json", "settings.local.json"):
        try:
            with open(os.path.join(project, ".claude", name)) as file:
                yield json.load(file)
        except (OSError, ValueError):
            pass    # Claude Code reports a broken file itself


def run(project, uses_tools):
    """Returns (blocks, how it ended, what Claude Code printed)."""
    server = StandIn(project, uses_tools)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    config = tempfile.mkdtemp()     # an empty config folder: no login, no user hooks, no plugins
    # A Claude Code session passes its own settings down, such as a raised block limit. The verdict must not depend on them.
    env = {k: v for k, v in os.environ.items() if not k.startswith(("ANTHROPIC_", "CLAUDE"))}
    env["CLAUDE_CONFIG_DIR"] = config
    # --settings outranks the project's own env block, which may name a gateway, a key or another provider: blank those.
    theirs = {k: "" for found in project_settings(project) for k in found.get("env", {})
              if k.startswith(("ANTHROPIC_", "CLAUDE_CODE_USE_"))}
    settings = {"env": {**theirs, "ANTHROPIC_BASE_URL": f"http://127.0.0.1:{server.server_port}", "ANTHROPIC_API_KEY": server.key,
                        "CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC": "1", "NO_PROXY": "127.0.0.1", "no_proxy": "127.0.0.1"}}
    env.update(settings["env"])
    overrides = os.path.join(config, "overrides.json")      # a file, because other users can read a command line
    with open(overrides, "w") as file:
        json.dump(settings, file)
    claude = subprocess.Popen(
        ["claude", "-p", "Say that you are done.", "--model", "haiku", "--tools", "Read", "--strict-mcp-config",
         "--setting-sources", "project,local", "--settings", overrides, "--no-session-persistence"],
        cwd=project, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
        text=True, errors="replace", start_new_session=True)
    printed = []
    reader = threading.Thread(target=lambda: printed.append(claude.stdout.read()), daemon=True)
    reader.start()
    try:
        deadline = SECONDS
        while claude.poll() is None and deadline > 0 and not server.trapped.wait(0.2):
            deadline -= 0.2
        ended = "trapped" if server.trapped.is_set() else "released" if claude.poll() is not None else "timeout"
    finally:
        if claude.poll() is None:
            os.killpg(claude.pid, signal.SIGKILL)   # with any check it is running
        claude.wait()
        reader.join(5)
        server.shutdown()
        server.server_close()
        shutil.rmtree(config, ignore_errors=True)
    if ended == "released" and not server.said_done:
        ended = "unreached"
    elif ended == "released" and claude.returncode != 0:
        ended = "failed"
    return server.blocks, ended, "".join(printed).strip()


def demo():
    with tempfile.TemporaryDirectory() as project:
        os.mkdir(os.path.join(project, ".claude"))
        with open(os.path.join(project, ".claude", "settings.json"), "w") as file:
            json.dump({"hooks": {"Stop": [{"hooks": [{"type": "command", "command": DEMO_HOOK}]}]}}, file)
        with open(os.path.join(project, "test_demo.py"), "w") as file:
            file.write(DEMO_TEST)
        print(f"A throwaway project with one failing test and this Stop hook: {DEMO_HOOK}\n", flush=True)
        return check(project)


def main():
    if len(sys.argv) > 2 or sys.argv[1:2] in (["-h"], ["--help"]):
        print(__doc__.strip())
        return 0 if len(sys.argv) == 2 else 2
    if not shutil.which("claude"):
        print("Claude Code is not on PATH.")
        return 2
    for name in (signal.SIGTERM, signal.SIGHUP):
        signal.signal(name, lambda number, _: sys.exit(128 + number))    # so that run() and demo() clean up
    if sys.argv[1:] == ["--demo"]:
        return demo()
    return check(os.path.abspath(sys.argv[1] if len(sys.argv) == 2 else "."))


def check(project):
    if not os.path.isdir(project):
        print(f"No such folder: {project}")
        return 2
    stop_hooks = [hook for found in project_settings(project) for group in found.get("hooks", {}).get("Stop", [])
                  for hook in group.get("hooks", [])]
    if any(hook.get("type") in ("prompt", "agent") for hook in stop_hooks):
        print("No verdict: a Stop hook here asks a model, and the stand-in would answer that too.")
        return 2
    results = []
    for label, uses_tools in (("An agent that only talks:", False), ("An agent that uses tools:", True)):
        blocks, ended, printed = run(project, uses_tools)
        times = f"sent back {blocks} time{'' if blocks == 1 else 's'}"
        if ended == "unreached":
            print(f"{label} no verdict. Claude Code never reached the stand-in. It printed:\n{printed[-800:]}")
            return 2
        if ended == "failed":
            print(f"{label} no verdict. {times}, but Claude Code failed. It printed:\n{printed[-800:]}")
            return 2
        if ended == "timeout":
            print(f"{label} no verdict. {times} in {SECONDS // 60} minutes; the check may be slow.")
            return 2
        print(f"{label} {times}, " + ("still not released." if ended == "trapped" else "then released."), flush=True)
        results.append((blocks, ended))
    if any(ended == "trapped" for _, ended in results):
        print(f"\nThe hook still held the agent after {LIMIT} blocks. Unless it has a higher limit of its own, it never lets\n"
              "go: Claude Code gives up after 8 blocks in a row, but every tool call starts that count again.\n"
              "Count the blocks in the hook, and let go at a limit.")
        return 1
    if not all(blocks for blocks, _ in results):
        print("\nThe hook never blocked. That is right if its check passes now. If not, it doesn't work or is switched off.\n"
              "To see whether it lets a stuck agent go, make the check fail.")
        return 2
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as error:      # Python would exit with 1, which means "still held"
        print(f"No verdict: {error!r}")
        sys.exit(2)
