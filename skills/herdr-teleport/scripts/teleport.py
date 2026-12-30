#!/usr/bin/env python3
"""Reopen this Claude Code Remote Control session in a Herdr tab once it is archived. --test runs the self-check."""
import json
import os
import shlex
import shutil
import subprocess
import sys
import time
import uuid
from pathlib import Path

SESSIONS = Path.home() / ".claude/sessions"
STATE = Path.home() / ".local/state/herdr-teleport"
# Claude Code keeps a session's worktree after archiving only if git status shows something; git-ignored files don't count.
MARKER = ".herdr-teleport-keep"


def run(*argv, cwd=None):
    return subprocess.run(argv, cwd=cwd, capture_output=True, text=True, check=True).stdout.strip()


def wait(ready, seconds):
    end = time.monotonic() + seconds
    while not (found := ready()) and time.monotonic() < end:
        time.sleep(0.5)
    return found


def command(session, title, mode):
    return ["claude", "--resume", session, "--remote-control", title, *(["--permission-mode", mode] if mode else [])]


def flag(argv, name):
    return argv[argv.index(name) + 1] if name in argv[:-1] else None


def repo(folder):
    """The main checkout's git folder, the same for all its worktrees; the folder itself outside git."""
    try:
        return run("git", "rev-parse", "--path-format=absolute", "--git-common-dir", cwd=folder)
    except (OSError, subprocess.CalledProcessError):
        return str(folder)


def space(folder, terminals):
    """The Herdr space that already has a terminal in this repo or folder, else a new one."""
    here = repo(folder)
    for t in terminals:
        if (found := t["labels"].get("herdr.space")) and repo(t["cwd"]) == here:
            return found
    return f"sp{uuid.uuid4().hex}"


def terminals():
    listed = json.loads(run("hc", "ls", "--json"))["terminals"]
    return [json.loads(run("hc", "get", t["address"], "--json")) for t in listed]


def alive(pid, started):
    try:  # field 22, the start time, tells a reused pid apart
        return Path(f"/proc/{pid}/stat").read_text().rsplit(")", 1)[1].split()[19] == started
    except OSError:
        return False


def archived(pid, started, record):
    """Wait for the user's answer to the archive prompt, however long it takes. False when the turn ended without archiving."""
    idle = 0
    while alive(pid, started):
        try:
            status = json.loads(record.read_text()).get("status")
        except (OSError, ValueError):  # being rewritten, or removed on exit
            status = None
        idle = idle + 1 if status == "idle" else 0
        if idle >= 20:  # 10 seconds
            return False
        time.sleep(0.5)
    return True


def reopened(session, old_pid):
    for f in SESSIONS.glob("*.json"):
        try:
            s = json.loads(f.read_text())
        except (OSError, ValueError):  # ended, or half written
            continue
        if s.get("sessionId") == session and s["pid"] != old_pid and alive(s["pid"], s["procStart"]):
            if s.get("bridgeSessionId"):
                return s
    return None


def prepare(title):
    if missing := [c for c in ("hc", "systemd-run", "claude") if not shutil.which(c)]:
        sys.exit(f"not installed: {', '.join(missing)}")
    try:
        s = json.loads((SESSIONS / f"{os.environ['CLAUDE_PID']}.json").read_text())
    except (KeyError, OSError):
        sys.exit("this is not a Claude Code session on this machine")
    if s.get("entrypoint") != "sdk-cli" or not s.get("bridgeSessionId"):
        sys.exit("this session already runs in a terminal, or has no Remote Control server: nothing to move")
    run("hc", "ls", "--json")  # fails here, before anything changes, when Herdr's core is down

    folder = Path(s["cwd"])
    argv = Path(f"/proc/{s['pid']}/cmdline").read_text().split("\0")
    cmd = command(s["sessionId"], title, flag(argv, "--permission-mode"))
    by_hand = f"cd {shlex.quote(str(folder))} && {shlex.join(cmd)}"
    STATE.mkdir(parents=True, exist_ok=True)
    log = STATE / f"{s['sessionId']}.log"
    log.write_text(f"{by_hand}\n")

    marker = ""
    if "/.claude/worktrees/" in f"{folder}/":
        top = Path(run("git", "rev-parse", "--show-toplevel", cwd=folder))
        marker = top / MARKER
        marker.touch()
        if not run("git", "status", "--porcelain", "--", MARKER, cwd=top):
            marker.unlink()
            sys.exit(f"git ignores {MARKER} in {top}, so archiving could delete the worktree: nothing changed")

    job = {"pid": s["pid"], "started": s["procStart"], "session": s["sessionId"], "folder": str(folder),
           "cmd": cmd, "log": str(log), "marker": str(marker)}
    # Its own unit: archiving ends this session and what it started.
    run("systemd-run", "--user", "--collect", f"--unit=herdr-teleport-{s['sessionId']}", f"--setenv=PATH={os.environ['PATH']}",
        "/usr/bin/python3", "-I", str(Path(__file__).resolve()), "--finish", json.dumps(job))
    print(f"archive: {s['bridgeSessionId']}\nby hand: {by_hand}\nlog: {log}")


def finish(job):
    def say(text):
        with open(job["log"], "a") as f:
            f.write(f"{time.strftime('%F %T')} {text}\n")

    try:
        if not archived(job["pid"], job["started"], SESSIONS / f"{job['pid']}.json"):
            return say("the session was not archived: nothing moved")
        time.sleep(3)  # the Remote Control server decides about the worktree within a second: the marker must outlast that
        # A shell around it, so an error stays on screen and leaving Claude leaves a shell.
        shell = f"{shlex.join(job['cmd'])}; exec \"$SHELL\""
        made = json.loads(run("hc", "run", "--bg", "--json", "--keep", "--no-parent", "--cwd", job["folder"],
                              "--label", f"herdr.space={space(job['folder'], terminals())}",
                              "--label", f"herdr.tab=tb{uuid.uuid4().hex}", "--", os.environ.get("SHELL", "/bin/sh"), "-c", shell))
        if new := wait(lambda: reopened(job["session"], job["pid"]), 60):
            say(f"open in Herdr as {made['address']}, https://claude.ai/code/{new['bridgeSessionId']}")
        else:
            say(f"started as {made['address']}, but Remote Control did not connect within a minute: look at that tab")
    except (OSError, ValueError, KeyError, subprocess.CalledProcessError) as e:
        say(f"failed, run the command above by hand: {e} {getattr(e, 'stderr', '') or ''}")
    finally:
        if job["marker"]:
            Path(job["marker"]).unlink(missing_ok=True)


def test():
    assert command("id", "it's", "auto") == ["claude", "--resume", "id", "--remote-control", "it's", "--permission-mode", "auto"]
    assert command("id", "t", None)[-1] == "t"
    assert flag(["a", "--x", "1"], "--x") == "1" and flag(["a", "--x"], "--x") is None
    assert alive(os.getpid(), Path("/proc/self/stat").read_text().rsplit(")", 1)[1].split()[19])
    assert not alive(os.getpid(), "0")
    assert archived(0, "0", Path("/nonexistent"))  # a process that is gone
    here = {"cwd": "/", "labels": {"herdr.space": "sp1"}}
    assert space("/", [{"cwd": "/", "labels": {}}, here]) == "sp1"
    assert space("/usr", [here]) not in ("sp1", space("/usr", [here]))
    print("ok")


if __name__ == "__main__":
    match sys.argv[1:]:
        case ["--test"]:
            test()
        case ["--finish", job]:
            finish(json.loads(job))
        case [title] if title and not title.startswith("-"):
            prepare(title)
        case _:
            sys.exit("usage: teleport.py <title>")
