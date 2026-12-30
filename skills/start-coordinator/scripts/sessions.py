#!/usr/bin/env python3
"""Print the open Codex and OpenCode sessions on this machine as JSON. Read-only. --test runs the self-check."""
import json
import os
import re
import sqlite3
import subprocess
import sys
from pathlib import Path

LOCK = re.compile(r"/thread-writer-locks/([0-9a-f-]{36})\.lock$")


def link(path):
    try:
        return os.readlink(path)
    except OSError:  # the process ended, or belongs to another user
        return ""


def query(db, sql, args=()):
    con = sqlite3.connect(f"{Path(db).as_uri()}?mode=ro", uri=True, timeout=5)
    con.row_factory = sqlite3.Row
    try:
        return [dict(row) for row in con.execute(sql, args)]
    finally:
        con.close()


def codex(proc, home):
    """Codex keeps a lock file open for each thread a process has loaded."""
    held = {}
    for fd in proc.glob("[0-9]*/fd/*"):
        if match := LOCK.search(link(fd)):
            held[match[1]] = int(fd.parts[-3])
    dbs = sorted(home.glob("state_*.sqlite"), key=lambda p: int(re.sub(r"\D", "", p.stem) or 0))
    if not held or not dbs:
        return []
    # A thread without a row has no conversation yet.
    marks = ",".join("?" * len(held))
    rows = query(dbs[-1], "select id, coalesce(nullif(name, ''), title) title, cwd, "
                 "datetime(updated_at, 'unixepoch', 'localtime') updated "
                 f"from threads where id in ({marks}) order by updated_at desc", list(held))
    return [{"pid": held[row["id"]], **row} for row in rows]


def opencode(proc, db):
    """OpenCode doesn't record which session is open: give each process its folder's latest one."""
    found = []
    for comm in proc.glob("[0-9]*/comm"):
        try:
            if comm.read_text().strip() != "opencode":
                continue
        except OSError:
            continue
        cwd = link(comm.parent / "cwd")
        rows = query(db(), "select id, title, datetime(time_updated / 1000, 'unixepoch', 'localtime') updated "
                     "from session where directory = ? and parent_id is null and time_archived is null "
                     "order by time_updated desc limit 1", [cwd])
        found.append({"pid": int(comm.parent.name), "cwd": cwd, "latest_session_in_folder": rows[0] if rows else None})
    return found


def opencode_db():
    return subprocess.run(["opencode", "db", "path"], capture_output=True, text=True, check=True,
                          timeout=30).stdout.strip()


def main():
    proc = Path("/proc")
    codex_home = Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex")
    result = {}
    for name, read in (("codex", lambda: codex(proc, codex_home)), ("opencode", lambda: opencode(proc, opencode_db))):
        try:
            result[name] = read()
        except (OSError, sqlite3.Error, subprocess.SubprocessError) as error:
            result[name] = {"error": str(error)}
    print(json.dumps(result, indent=2))


def test():
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        proc, one, two = tmp / "proc", "a" * 36, "b" * 36
        (proc / "7/fd").mkdir(parents=True)
        (proc / "7/comm").write_text("codex\n")
        for fd, thread in enumerate((one, two)):
            (proc / f"7/fd/{fd}").symlink_to(f"/x/thread-writer-locks/{thread}.lock")
        (proc / "8").mkdir()
        (proc / "8/comm").write_text("opencode\n")
        (proc / "8/cwd").symlink_to("/work")
        assert codex(proc, tmp) == []  # no database yet
        for version in (9, 10):  # the newest database wins, by number
            con = sqlite3.connect(tmp / f"state_{version}.sqlite")
            con.execute("create table threads (id, name, title, cwd, updated_at)")
            if version == 10:
                con.executemany("insert into threads values (?, ?, ?, '/c', 0)",
                                [(one, "", "first prompt"), ("c" * 36, "closed", "")])
            con.commit()
            con.close()
        assert [(s["pid"], s["id"], s["title"]) for s in codex(proc, tmp)] == [(7, one, "first prompt")]
        db = tmp / "oc.db"
        con = sqlite3.connect(db)
        con.execute("create table session (id, title, directory, parent_id, time_archived, time_updated)")
        con.executemany("insert into session values (?, ?, ?, ?, ?, ?)", [
            ("old", "", "/work", None, None, 1), ("new", "", "/work", None, None, 2),
            ("child", "", "/work", "new", None, 3), ("gone", "", "/work", None, 4, 4), ("else", "", "/b", None, None, 5)])
        con.commit()
        con.close()
        (seen,) = opencode(proc, lambda: db)
        assert (seen["pid"], seen["cwd"], seen["latest_session_in_folder"]["id"]) == (8, "/work", "new")
    print("ok")


if __name__ == "__main__":
    test() if sys.argv[1:] == ["--test"] else main()
