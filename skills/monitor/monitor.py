#!/usr/bin/env python3
"""Wait for one observable thing, then wake the session that is waiting for it.

  wait    Run the check loop in the foreground until the thing happens. Start it as
          the harness's own background job: the job ending is what wakes the session.
  nudge   Run the same loop as a detached process. When it ends, type one line into
          this session's own tmux pane. It is the wake for harnesses without one
          (Codex) and for sessions that end before the thing happens; with --grace
          it is a backup that wakes only if nobody claimed the wake in time. Codex
          gives commands no TMUX variables (--find-pane looks the pane up from the
          processes above this one), and its sandbox ends a detached process with
          the command, so in Codex it runs outside the sandbox.
  claim   First command of the wake turn: print the monitor, stand any backup down.
  list    List monitors and whether their waiters are alive.
  cancel  Stop a monitor and its waiters.

`wait --id ID` with no --check re-arms a stored monitor (after a restart).
Exit codes of wait: 0 the check passed, 2 the check cannot run, 3 a guarded pid
exited first, 4 the deadline passed, 5 refused, 143 stopped.
State: $MONITOR_STATE_DIR, default ~/.local/state/monitor/<id>.json
"""
import argparse
import contextlib
import fcntl
import json
import os
import re
import signal
import socket
import subprocess
import sys
import time
from datetime import datetime, timezone

STATE = os.path.expanduser(os.environ.get("MONITOR_STATE_DIR") or "~/.local/state/monitor")
SCRIPT = os.path.abspath(__file__)
ENDED = ("met", "gone", "deadline", "broken")
EXIT = {"met": 0, "broken": 2, "gone": 3, "deadline": 4}
IDLE_S = 120  # seconds without operator keystrokes before a nudge types
LINE_MAX = 600
STOP = []  # signal numbers received


def fail(code, message):
    print(f"monitor: {message}", file=sys.stderr)
    sys.exit(code)


def utc(t=None):
    return datetime.fromtimestamp(time.time() if t is None else t, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def span(seconds):
    s = int(max(0, seconds))
    d, s = divmod(s, 86400)
    h, s = divmod(s, 3600)
    m, s = divmod(s, 60)
    if d:
        return f"{d}d{h}h{m}m"
    return f"{h}h{m}m" if h else f"{m}m{s}s"


def since(stamp):
    return time.time() - datetime.strptime(stamp, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc).timestamp()


def ident(text):
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}", text):
        raise argparse.ArgumentTypeError("use 1-64 letters, digits, '.', '_' or '-'")
    return text


def when(text):
    text = text.strip()
    rel = re.fullmatch(r"(\d+(?:\.\d+)?)([smhd])", text)
    if rel:
        return time.time() + float(rel.group(1)) * {"s": 1, "m": 60, "h": 3600, "d": 86400}[rel.group(2)]
    if re.fullmatch(r"\d{9,}(?:\.\d+)?", text):
        return float(text)
    try:
        moment = datetime.fromisoformat(text[:-1] + "+00:00" if text.endswith(("Z", "z")) else text)
    except ValueError:
        raise argparse.ArgumentTypeError(f"cannot read {text!r}: use 2026-10-20T08:30Z, epoch seconds, or 90m / 26h / 2d")
    return (moment if moment.tzinfo else moment.replace(tzinfo=timezone.utc)).timestamp()


def one_line(text, limit=200):
    return re.sub(r"\s+", " ", text or "").strip()[:limit]


# ---- state ------------------------------------------------------------------

@contextlib.contextmanager
def locked():
    try:
        os.makedirs(STATE, mode=0o700, exist_ok=True)
        handle = open(os.path.join(STATE, ".lock"), "a")
    except OSError as error:
        fail(2, f"cannot write the monitor state in {STATE} ({error.strerror}); inside a sandbox (Codex), run monitor.py outside it")
    with handle:
        fcntl.flock(handle, fcntl.LOCK_EX)
        yield


def record_path(mid):
    return os.path.join(STATE, mid + ".json")


def load(mid):
    try:
        with open(record_path(mid)) as handle:
            return json.load(handle)
    except FileNotFoundError:
        return None


def save(rec):
    tmp = f"{record_path(rec['id'])}.{os.getpid()}.tmp"
    with open(tmp, "w") as handle:
        json.dump(rec, handle, indent=1, sort_keys=True)
        handle.write("\n")
    os.replace(tmp, record_path(rec["id"]))


def command_of(pid):
    """Full command line of a live process, '' when it is gone (zombies count as gone)."""
    out = subprocess.run(["ps", "-ww", "-o", "stat=,command=", "-p", str(pid)],
                         stdin=subprocess.DEVNULL, capture_output=True, text=True).stdout.strip()
    stat, _, command = out.partition(" ")
    return "" if not out or stat.startswith("Z") else command.strip()


def waiter_alive(waiter, mid):
    """A waiter counts as live only while its own process (this script, this id) still runs."""
    if not waiter or not waiter.get("pid") or waiter.get("ended"):
        return False
    command = command_of(waiter["pid"])
    return os.path.basename(SCRIPT) in command and re.search(rf"(^|[\s=]){re.escape(mid)}(\s|$)", command) is not None


def live_waiters(rec):
    return {role: w for role, w in (rec or {}).get("waiters", {}).items() if waiter_alive(w, rec["id"])}


def condition(rec):
    return (rec["check"], rec["cwd"], sorted(rec["pids"]), round(rec["deadline"] or 0))


def arm(args, role, extra):
    """Create, re-arm or attach to monitor args.id and register this process as its `role` waiter."""
    with locked():
        rec = load(args.id)
        live = live_waiters(rec)
        if role in live:
            fail(5, f"monitor {args.id} already has a live {role} waiter (pid {live[role]['pid']}); `cancel {args.id}` first")
        new = None
        if args.check is not None:
            pids = {}
            for pid in args.pid:
                pids[str(pid)] = command_of(pid)
                if not pids[str(pid)]:
                    fail(2, f"--pid {pid} is not running")
            new = {"check": args.check, "cwd": os.getcwd(), "every": max(5.0, args.every),
                   "check_timeout": min(120.0, max(1.0, args.check_timeout)), "deadline": args.deadline,
                   "pids": pids, "label": one_line(args.label or args.check), "resume": one_line(args.resume or "", 400)}
        if rec and rec["status"] == "armed" and live:
            if new and condition(new) != condition(rec):
                fail(5, f"monitor {args.id} is armed with another check ({rec['check']}); `cancel {args.id}` first")
            if new:
                rec.update(label=new["label"], resume=new["resume"] or rec["resume"])
        elif rec and live:
            fail(5, f"monitor {args.id} ended ({rec['status']}) but a {'/'.join(live)} waiter is still live; claim or cancel it first")
        elif rec and new is None and rec["status"] in ("armed",) + ENDED:
            rec.update(gen=rec["gen"] + 1, status="armed", ended=None, detail=None, claimed=None, nudged=None, note=None, waiters={})
        elif new is None:
            fail(2, f"no monitor {args.id} to re-arm; give --check" if not rec else f"monitor {args.id} was cancelled; give --check to arm it again")
        else:
            rec = {"v": 1, "id": args.id, "gen": (rec or {}).get("gen", 0) + 1, "created": utc(), "host": socket.gethostname(),
                   "status": "armed", "ended": None, "detail": None, "claimed": None, "nudged": None, "note": None,
                   "waiters": {}, **new}
        rec["waiters"][role] = {"pid": os.getpid(), "started": utc(), "ended": None, "status": None, **extra}
        save(rec)
        return rec


def finish(rec, role, status, detail):
    """Record how this waiter ended; the first waiter to see the thing sets the monitor's outcome."""
    with locked():
        cur = load(rec["id"])
        if not cur or cur["gen"] != rec["gen"]:
            return rec
        cur["waiters"].setdefault(role, {}).update(ended=utc(), status=status)
        if cur["status"] == "armed" and status in ENDED:
            cur.update(status=status, ended=utc(), detail=detail)
        save(cur)
        return cur


def annotate(rec, **fields):
    with locked():
        cur = load(rec["id"])
        if cur and cur["gen"] == rec["gen"]:
            cur.update(fields)
            save(cur)


# ---- the loop ---------------------------------------------------------------

def run_check(rec):
    """(exit code or None on timeout, last output line)."""
    try:
        proc = subprocess.Popen(["/bin/sh", "-c", rec["check"]], cwd=rec["cwd"], stdin=subprocess.DEVNULL,
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT, start_new_session=True)
    except OSError as error:
        return 127, f"cannot start the check: {error}"
    try:
        out, _ = proc.communicate(timeout=rec["check_timeout"])
    except subprocess.TimeoutExpired:
        with contextlib.suppress(ProcessLookupError):
            os.killpg(proc.pid, signal.SIGKILL)
        with contextlib.suppress(subprocess.TimeoutExpired):
            proc.communicate(timeout=5)
        return None, f"timed out after {rec['check_timeout']:g}s"
    lines = out.decode("utf-8", "replace").strip().splitlines()
    return proc.returncode, one_line(lines[-1]) if lines else ""


def nap(rec, seconds):
    """Sleep in short steps; False once a signal arrived or the monitor was cancelled or re-armed."""
    end = time.monotonic() + seconds
    next_look = time.monotonic() + 15
    while time.monotonic() < end:
        if STOP:
            return False
        if time.monotonic() >= next_look:
            next_look = time.monotonic() + 15
            cur = load(rec["id"])
            if not cur or cur["gen"] != rec["gen"] or cur["status"] == "cancelled":
                return False
        time.sleep(min(1.0, max(0.0, end - time.monotonic())))
    return not STOP


def watch(rec):
    """Check until the thing happens, a guarded pid exits, or the deadline passes. (status, detail); status None = stopped."""
    first = True
    while True:
        code, tail = run_check(rec)
        if code == 0:
            return "met", "check passed" + (f": {tail}" if tail else "")
        if code in (126, 127):
            return "broken", f"check exited {code}" + (f": {tail}" if tail else "")
        if code is None and first:
            return "broken", f"check {tail} on its first run; make it answer faster"
        first = False
        last = f"last check {'exit ' + str(code) if code is not None else tail}" + (f": {tail}" if code is not None and tail else "")
        for pid, command in rec["pids"].items():
            if command_of(int(pid)) != command:
                code, tail = run_check(rec)
                if code == 0:
                    return "met", "check passed" + (f": {tail}" if tail else "")
                return "gone", f"pid {pid} ({one_line(command, 80)}) exited before the check passed; {last}"
        if rec["deadline"] and time.time() >= rec["deadline"]:
            return "deadline", f"deadline {utc(rec['deadline'])} passed; {last}"
        wait_s = rec["every"]
        if rec["deadline"]:
            wait_s = min(wait_s, max(1.0, rec["deadline"] - time.time()))
        if not nap(rec, wait_s):
            return None, "stopped by signal" if STOP else "cancelled or re-armed"


def on_signal(signum, _frame):
    STOP.append(signum)


def trap_signals():
    for sig in (signal.SIGTERM, signal.SIGINT, signal.SIGHUP):
        signal.signal(sig, on_signal)


def armed_lines(rec, role):
    guards = [f"every {rec['every']:g}s"]
    if rec["deadline"]:
        guards.append(f"deadline {utc(rec['deadline'])}")
    if rec["pids"]:
        guards.append("pids " + ",".join(rec["pids"]))
    return (f"monitor {rec['id']} {role} armed {utc()} on {rec['host']}: {rec['label']}\n"
            f"  check: {rec['check']}  ({'; '.join(guards)}; cwd {rec['cwd']})")


def ended_lines(rec, status, detail):
    lines = [f"monitor {rec['id']} {status.upper()} {utc()} after {span(since(rec['created']))} (waited for: {rec['label']})",
             f"  {detail}"]
    if rec.get("resume"):
        lines.append(f"  resume: {rec['resume']}")
    lines.append(f"  first: python3 {SCRIPT} claim {rec['id']}")
    return "\n".join(lines)


# ---- tmux -------------------------------------------------------------------

def tmux(*argv):
    proc = subprocess.run(["tmux", *argv], stdin=subprocess.DEVNULL, capture_output=True, text=True)
    return proc.stdout.rstrip("\n") if proc.returncode == 0 else None


def operator_idle(session):
    """Seconds since the last keystroke from any client attached to the session (large if none)."""
    out = tmux("list-clients", "-t", session, "-F", "#{client_activity}") or ""
    stamps = [int(x) for x in out.split() if x.isdigit()]
    return time.time() - max(stamps) if stamps else 1e9


def pane_above():
    """The tmux pane whose process is this one or one above it; None when no pane runs it."""
    panes = {}
    for row in (tmux("list-panes", "-a", "-F", "#{pane_pid} #{pane_id}") or "").splitlines():
        pid, _, pane = row.partition(" ")
        if pid.isdigit() and re.fullmatch(r"%\d+", pane):
            panes[int(pid)] = pane
    pid = os.getpid()
    for _ in range(64):
        if pid in panes:
            return panes[pid]
        parent = subprocess.run(["ps", "-o", "ppid=", "-p", str(pid)], stdin=subprocess.DEVNULL,
                                capture_output=True, text=True).stdout.strip()
        if not parent.isdigit() or int(parent) <= 1:
            return None
        pid = int(parent)
    return None


def codex_sandbox():
    """Inside a Codex command sandbox (Linux: PID 1 is codex-linux-sandbox; macOS: $CODEX_SANDBOX)."""
    if os.environ.get("CODEX_SANDBOX"):
        return True
    with contextlib.suppress(OSError):
        with open("/proc/1/cmdline", "rb") as handle:
            return b"codex-linux-sandbox" in handle.read(4096)
    return False


def deliver(rec, waiter):
    """Wake the session after the grace unless claimed: one typed line once the operator is idle."""
    grace_end = time.time() + waiter["grace"]
    while True:
        cur = load(rec["id"])
        if not cur or cur["gen"] != rec["gen"] or cur["status"] == "cancelled":
            return "skipped: monitor cancelled or re-armed"
        if cur.get("claimed"):
            return f"skipped: claimed at {cur['claimed']}"
        if STOP:
            return "skipped: stopped by signal"
        if time.time() >= grace_end:
            info = tmux("display-message", "-p", "-t", waiter["pane"], "#{pane_current_command}\t#{pane_in_mode}\t#{session_id}")
            if info is None:
                return f"skipped: pane {waiter['pane']} is gone"
            command, in_mode, session = info.split("\t")
            if command != waiter["pane_cmd"]:
                return f"skipped: pane {waiter['pane']} now runs {command}, armed under {waiter['pane_cmd']}"
            if operator_idle(session) >= IDLE_S:
                break
        time.sleep(5)
    line = one_line(f"[monitor {cur['id']}] {cur['status']} at {cur['ended']} (waited for: {cur['label']})."
                    + (f" Resume: {cur['resume']}" if cur.get("resume") else "")
                    + f" First run: python3 {SCRIPT} claim {cur['id']}", LINE_MAX)
    if in_mode == "1":
        tmux("send-keys", "-t", waiter["pane"], "-X", "cancel")
        time.sleep(0.3)
    if tmux("send-keys", "-t", waiter["pane"], "-l", "--", line) is None:
        return "failed: tmux send-keys refused the text"
    time.sleep(0.5)
    if tmux("send-keys", "-t", waiter["pane"], "Enter") is None:
        return "failed: tmux send-keys refused Enter"
    return f"typed into pane {waiter['pane']} at {utc()}"


# ---- commands ---------------------------------------------------------------

def cmd_wait(args):
    rec = arm(args, "wait", {})
    trap_signals()
    print(armed_lines(rec, "wait"), flush=True)
    status, detail = watch(rec)
    if status is None:
        finish(rec, "wait", "stopped", detail)
        print(f"monitor {rec['id']} wait stopped {utc()}: {detail}", flush=True)
        return 143
    print(ended_lines(finish(rec, "wait", status, detail), status, detail), flush=True)
    return EXIT[status]


def cmd_nudge(args):
    if os.environ.get("MONITOR_DAEMON") == "1":
        return daemon(args, os.environ.get("TMUX_PANE", ""))
    if codex_sandbox():
        fail(2, "inside the Codex sandbox, which ends a detached waiter with the command: run this same command outside the sandbox (escalated)")
    pane = os.environ.get("TMUX_PANE", "")
    if not re.fullmatch(r"%\d+", pane) and args.find_pane:
        pane = pane_above() or ""
    if not re.fullmatch(r"%\d+", pane):
        fail(2, "not inside tmux ($TMUX_PANE unset" + ("; no process above this one runs in a tmux pane" if args.find_pane
             else "; in Codex add --find-pane") + "): run `wait` as a background job instead")
    os.makedirs(STATE, mode=0o700, exist_ok=True)
    log = os.path.join(STATE, f"{args.id}.nudge.log")
    with open(log, "a") as handle:
        child = subprocess.Popen([sys.executable, SCRIPT, *sys.argv[1:]], env={**os.environ, "MONITOR_DAEMON": "1", "TMUX_PANE": pane},
                                 stdin=subprocess.DEVNULL, stdout=handle, stderr=subprocess.STDOUT,
                                 start_new_session=True, close_fds=True)
    for _ in range(100):
        if child.poll() is not None:
            with open(log) as handle:
                tail = handle.read().strip().splitlines()[-1:] or ["no output"]
            fail(child.returncode or 2, f"nudge waiter exited at once: {tail[0]}")
        rec = load(args.id)
        waiter = (rec or {}).get("waiters", {}).get("nudge") or {}
        if waiter.get("pid") == child.pid:
            print(armed_lines(rec, "nudge"))
            print(f"  pid {child.pid}; types into pane {pane} ({waiter['pane_cmd']}) "
                  + (f"{waiter['grace']:g}s after it ends unless claimed; " if waiter["grace"] else "when it ends; ")
                  + f"log {log}")
            return 0
        time.sleep(0.1)
    fail(2, f"nudge waiter pid {child.pid} did not register within 10s; see {log}")


def daemon(args, pane):
    info = tmux("display-message", "-p", "-t", pane, "#{pane_current_command}\t#{session_name}")
    if info is None:
        fail(2, f"tmux cannot see pane {pane}")
    pane_cmd, session = info.split("\t", 1)
    if args.check is None:  # attaching: the wait job may still be writing the record
        for _ in range(20):
            if load(args.id):
                break
            time.sleep(0.5)
    rec = arm(args, "nudge", {"pane": pane, "pane_cmd": pane_cmd, "session": session, "grace": max(0.0, args.grace)})
    trap_signals()
    print(armed_lines(rec, "nudge"), flush=True)
    status, detail = watch(rec)
    if status is None:
        finish(rec, "nudge", "stopped", detail)
        print(f"monitor {rec['id']} nudge stopped {utc()}: {detail}", flush=True)
        return 143
    print(ended_lines(finish(rec, "nudge", status, detail), status, detail), flush=True)
    note = deliver(rec, rec["waiters"]["nudge"])
    annotate(rec, nudged=utc() if note.startswith("typed") else None, note=f"nudge {note}")
    print(f"monitor {rec['id']} nudge {note}", flush=True)
    return 0


def describe(rec):
    head = f"monitor {rec['id']}: {rec['status']}" + (f" at {rec['ended']}" if rec["ended"] else "")
    lines = [head + f" (armed {rec['created']} on {rec['host']})", f"  label:  {rec['label']}"]
    if rec["detail"]:
        lines.append(f"  detail: {rec['detail']}")
    lines.append(f"  resume: {rec['resume'] or '(none recorded)'}")
    lines.append(f"  check:  {rec['check']}  (cwd {rec['cwd']})")
    for role, w in sorted(rec["waiters"].items()):
        state = "live" if waiter_alive(w, rec["id"]) else f"ended {w.get('status') or 'unknown'}" if w.get("ended") else "dead"
        extra = f", pane {w['pane']}" if w.get("pane") else ""
        lines.append(f"  {role}: pid {w['pid']} {state}{extra}")
    if rec.get("note"):
        lines.append(f"  note:   {rec['note']}")
    return "\n".join(lines)


def cmd_claim(args):
    with locked():
        rec = load(args.id) or fail(2, f"no monitor {args.id}")
        fresh = rec["status"] in ENDED and not rec.get("claimed")
        if fresh:
            rec["claimed"] = utc()
            save(rec)
    print(describe(rec))
    if rec["status"] == "armed":
        print("  still armed: the thing has not happened; nothing claimed")
    elif fresh:
        print(f"  claimed {rec['claimed']}: a backup nudge will not type")
    else:
        print(f"  already claimed {rec['claimed']}" if rec.get("claimed") else "  cancelled; nothing to claim")
    return 0


def cmd_list(_args):
    if not os.path.isdir(STATE):
        print("no monitors")
        return 0
    names = sorted(n[:-5] for n in os.listdir(STATE) if n.endswith(".json"))
    if not names:
        print("no monitors")
    for name in names:
        rec = load(name)
        if not rec:
            continue
        roles = ", ".join(f"{role} pid {w['pid']} {'live' if waiter_alive(w, rec['id']) else 'ended' if w.get('ended') else 'dead'}"
                          for role, w in sorted(rec["waiters"].items()))
        claimed = f" claimed {rec['claimed']}" if rec.get("claimed") else ""
        print(f"{rec['id']} {rec['status']} armed {rec['created']}{' ended ' + rec['ended'] if rec['ended'] else ''}"
              f"{claimed} | {rec['label']} | {roles or 'no waiters'}")
    return 0


def cmd_cancel(args):
    with locked():
        rec = load(args.id) or fail(2, f"no monitor {args.id}")
        live = live_waiters(rec)
        if rec["status"] == "armed":
            rec.update(status="cancelled", ended=utc(), detail="cancelled")
        save(rec)
    for role, w in live.items():
        with contextlib.suppress(ProcessLookupError):
            os.kill(w["pid"], signal.SIGTERM)
    print(f"monitor {args.id} {rec['status']}; stopped " + (", ".join(f"{r} pid {w['pid']}" for r, w in live.items()) or "no live waiters"))
    return 0


def main():
    parser = argparse.ArgumentParser(prog="monitor.py", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)

    def defining(sp):
        sp.add_argument("--id", required=True, type=ident, help="short name, e.g. pr-412-merged")
        sp.add_argument("--check", help="read-only shell command: exit 0 once the thing happened, non-zero before")
        sp.add_argument("--label", help="the thing waited for, one line")
        sp.add_argument("--resume", help="the work to pick up when it happens, one line")
        sp.add_argument("--every", type=float, default=60.0, help="seconds between checks (default 60, min 5)")
        sp.add_argument("--deadline", type=when, help="wake anyway at this time: 2026-10-20T08:30Z, epoch, or 90m / 26h / 2d")
        sp.add_argument("--pid", type=int, action="append", default=[], help="wake early if this process exits first (repeatable)")
        sp.add_argument("--check-timeout", type=float, default=30.0, help="seconds one check may take (default 30, max 120)")

    defining(sub.add_parser("wait", help="run the loop in the foreground (as the harness's background job)"))
    nudge = sub.add_parser("nudge", help="run the loop detached and type a wake line into this tmux pane")
    defining(nudge)
    nudge.add_argument("--grace", type=float, default=0.0, help="seconds to wait for a claim before typing (backup mode)")
    nudge.add_argument("--find-pane", action="store_true",
                       help="no $TMUX_PANE (Codex gives commands no TMUX variables): use the pane this process runs under")
    for name, text in (("claim", "picked up: print the monitor and stand backups down"), ("cancel", "stop a monitor")):
        sub.add_parser(name, help=text).add_argument("id", type=ident)
    sub.add_parser("list", help="list monitors")
    args = parser.parse_args()
    return {"wait": cmd_wait, "nudge": cmd_nudge, "claim": cmd_claim, "list": cmd_list, "cancel": cmd_cancel}[args.command](args)


if __name__ == "__main__":
    sys.exit(main())
