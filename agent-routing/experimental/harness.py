"""Optional local skill trace. Run with Python 3.11+, see docs/ko/skill-router.md."""
import argparse
import hashlib
from contextlib import contextmanager
from io import StringIO
import json
import os
from pathlib import Path
import re
import sqlite3
import sys
import uuid


SCRIPT = Path(__file__).resolve()
# Isolated (-I) invocations still need the trusted sibling modules.
sys.path.insert(0, str(SCRIPT.parent))
NAME = re.compile(r"[a-z0-9][a-z0-9_.-]*(?::[a-z0-9][a-z0-9_.-]*)?")
NEXT = {
    "Selected": {"Loaded", "Skipped", "Failed"},
    "Loaded": {"Applied", "Skipped", "Failed"},
    "Applied": {"Verified", "Failed"},
    "Verified": {"Applied", "Failed"},
    "Failed": {"Selected"},
    "Skipped": {"Selected"},
}


def label(value):
    if not value or len(value) > 300 or not value.strip() or not value.isprintable():
        raise ValueError("Use a short nonempty label without control characters")
    return value.strip()


def fingerprint(path):
    if not path.is_file() or path.stat().st_size == 0:
        raise ValueError("Expected a nonempty output file")
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


class Store:
    """Keep the session lookup and append-only events in a single transaction per call."""

    def __init__(self, db):
        self.db = db
        db.row_factory = sqlite3.Row
        db.executescript("""
            CREATE TABLE IF NOT EXISTS tasks (
                id TEXT PRIMARY KEY, continued INTEGER DEFAULT 0,
                created TEXT DEFAULT CURRENT_TIMESTAMP);
            CREATE TABLE IF NOT EXISTS active (scope TEXT PRIMARY KEY, task TEXT);
            CREATE TABLE IF NOT EXISTS plan (
                task TEXT, name TEXT, policy TEXT, stage TEXT, output TEXT, criterion TEXT,
                artifact TEXT, expected TEXT, PRIMARY KEY(task, name));
            CREATE TABLE IF NOT EXISTS events (
                task TEXT, name TEXT, state TEXT, evidence TEXT, digest TEXT,
                created TEXT DEFAULT CURRENT_TIMESTAMP);
            CREATE INDEX IF NOT EXISTS history ON events(task, name);
        """)
        db.execute("BEGIN IMMEDIATE")

    def start(self, key=None):
        task = uuid.uuid4().hex
        self.db.execute("INSERT INTO tasks(id) VALUES (?)", (task,))
        if key:
            self.db.execute("INSERT OR REPLACE INTO active VALUES (?,?)", (key, task))
        return task

    def lookup(self, key):
        row = self.db.execute("SELECT task FROM active WHERE scope=?", (key,)).fetchone()
        return row[0] if row else None

    def once(self, task):
        return bool(self.db.execute(
            "UPDATE tasks SET continued=1 WHERE id=? AND continued=0", (task,)).rowcount)

    def plan(self, task):
        if not self.db.execute("SELECT 1 FROM tasks WHERE id=?", (task,)).fetchone():
            raise ValueError("Unknown task")
        return {row["name"]: dict(row) for row in self.db.execute("""
            SELECT p.*, e.state, e.digest FROM plan p JOIN events e
            ON e.rowid=(SELECT max(rowid) FROM events WHERE task=p.task AND name=p.name)
            WHERE p.task=? ORDER BY p.name""", (task,))}

    def select(self, task, name, policy, stage, output, check, artifact=None, expected=None):
        if not NAME.fullmatch(name) or len(name) > 128 or name in self.plan(task):
            raise ValueError("Invalid or already selected skill")
        if policy not in ("mandatory", "conditional", "optional"):
            raise ValueError("Select an executable skill policy")
        if expected is not None and (not artifact or not re.fullmatch("[0-9a-f]{64}", expected)):
            raise ValueError("Expected SHA-256 requires an artifact and 64 lowercase hex digits")
        path = str(Path(artifact).absolute()) if artifact else None
        self.db.execute("INSERT INTO plan VALUES (?,?,?,?,?,?,?,?)",
                        (task, name, policy, label(stage), label(output), label(check), path, expected))
        self.event(task, name, "Selected", "plan")

    def event(self, task, name, state, evidence, digest=None):
        self.db.execute("INSERT INTO events(task,name,state,evidence,digest) VALUES (?,?,?,?,?)",
                        (task, name, state, label(evidence), digest))

    def record(self, task, name, state, evidence):
        entry = self.plan(task).get(name)
        if not entry or state not in NEXT[entry["state"]]:
            raise ValueError("Missing selection or invalid state transition")
        digest = None
        if state == "Verified" and entry["artifact"]:
            digest = fingerprint(Path(entry["artifact"]))
            if entry["expected"] and digest != entry["expected"]:
                raise ValueError("Output differs from the planned SHA-256")
        self.event(task, name, state, evidence, digest)

    def load(self, task, name, path):
        from catalog import read_header

        entry = self.plan(task).get(name)
        if not entry or entry["state"] != "Selected":
            raise ValueError("Select a skill before loading")
        if path.name != "SKILL.md" or path.parent.name != name or not path.is_file():
            raise ValueError("Use the selected skill's own SKILL.md")
        data = path.read_bytes()
        content = data.decode("utf-8-sig").replace("\r\n", "\n")
        stream = StringIO(content)
        skill = read_header(path, stream)
        if not stream.read().strip():
            raise ValueError("Missing skill instructions")
        role = skill["routing"].get("role", ["conditional"])[0]
        if role == "reference" or (role == "mandatory" and entry["policy"] != role):
            raise ValueError("Selection conflicts with the skill policy")
        self.event(task, name, "Loaded", str(path.absolute()), hashlib.sha256(data).hexdigest())
        return content

    def issues(self, task, phase):
        problems = []
        for name, entry in self.plan(task).items():
            state = entry["state"]
            if phase == "pre":
                if entry["policy"] == "mandatory" and state in ("Selected", "Failed", "Skipped"):
                    problems.append(f"{name}/{state}")
                continue
            if state in ("Failed", "Skipped"):
                # A documented blocker is terminal for the hook, not a successful check.
                if phase == "check" and entry["policy"] == "mandatory":
                    problems.append(f"{name}/{state}")
            elif state != "Verified":
                problems.append(f"{name}/{state}")
            elif entry["artifact"]:
                try:
                    if fingerprint(Path(entry["artifact"])) != entry["digest"]:
                        problems.append(f"{name}/changed")
                except (OSError, ValueError):
                    problems.append(f"{name}/missing")
        return problems

    def report(self, task):
        return {"task": task, "plan": self.plan(task),
                "history": [dict(row, source="reader" if row["state"] == "Loaded" and row["digest"]
                                 else "self-report") for row in self.db.execute(
                    "SELECT * FROM events WHERE task=? ORDER BY rowid", (task,))],
                "issues": self.issues(task, "check")}


def parser():
    root = argparse.ArgumentParser(description=__doc__)
    root.add_argument("--db", type=Path, default=Path.home() / ".agent-routing" / "trace.sqlite3")
    commands = root.add_subparsers(dest="command", required=True)
    for verb in ("config", "hook"):
        command = commands.add_parser(verb)
        command.add_argument("runtime", choices=["codex", "claude"])
        if verb == "config":
            command.add_argument("--events", choices=["trace", "compact"], default="trace")
    commands.add_parser("start")
    for verb in ("select", "load", "record", "check", "show"):
        command = commands.add_parser(verb)
        command.add_argument("task")
        if verb in ("select", "record", "load"):
            command.add_argument("name")
        if verb == "select":
            command.add_argument("--policy", required=True, choices=["mandatory", "conditional", "optional"])
            command.add_argument("--stage", default="current")
            command.add_argument("--output", required=True)
            command.add_argument("--check", required=True)
            command.add_argument("--artifact", type=Path)
            command.add_argument("--sha256")
        elif verb == "load":
            command.add_argument("path", type=Path)
        elif verb == "record":
            command.add_argument("state", choices=list(NEXT))
            command.add_argument("--evidence", required=True)
        elif verb == "check":
            command.add_argument("--phase", choices=["pre", "check"], default="check")
            command.add_argument("--require", action="append", default=[])
    return root


@contextmanager
def open_store(db_path):
    db_path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    db = sqlite3.connect(db_path, timeout=2)
    try:
        with db:
            yield Store(db)
    finally:
        db.close()


def run_hook_command(args):
    """Hook entry: always exit 0; stdout only when the hook module returns text."""
    try:
        import hooks
        text = hooks.run_hook(args.runtime, sys.stdin.buffer, lambda: open_store(args.db), SCRIPT)
        if text:
            sys.stdout.buffer.write(text.encode("utf-8"))
            sys.stdout.buffer.flush()
    except Exception as exc:
        try:
            sys.stderr.write(f"skill-trace: {type(exc).__name__}, skipped\n")
        except Exception:
            pass
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.flush()
        except Exception:
            try:
                # Unsent text stays buffered. The flush at exit would fail again and change the exit code to 120.
                os.dup2(os.open(os.devnull, os.O_WRONLY), stream.fileno())
            except Exception:
                pass
    return 0


def run(args):
    verb = args.command
    if verb == "config":
        import hooks
        return hooks.config(args.runtime, SCRIPT, args.events)
    args.db.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    db = sqlite3.connect(args.db, timeout=2)
    try:
        with db:
            store = Store(db)
            if verb == "start":
                return {"task": store.start()}
            if verb == "select":
                store.select(args.task, args.name, args.policy, args.stage, args.output, args.check,
                             args.artifact, args.sha256)
                return {"state": "Selected"}
            if verb == "load":
                return store.load(args.task, args.name, args.path)
            if verb == "record":
                store.record(args.task, args.name, args.state, args.evidence)
                return {"state": args.state}
            if verb == "check":
                plan = store.plan(args.task)
                issues = [f"{name}/not-mandatory" for name in args.require
                          if plan.get(name, {}).get("policy") != "mandatory"]
                return {"issues": issues + store.issues(args.task, args.phase)}
            return store.report(args.task)
    finally:
        db.close()


if __name__ == "__main__":
    args = parser().parse_args()
    if args.command == "hook":
        sys.exit(run_hook_command(args))
    try:
        result = run(args)
        if args.command == "load":
            sys.stdout.reconfigure(encoding="utf-8")
            print(result)
        else:
            print(json.dumps(result, ensure_ascii=True))
        sys.exit(int(args.command == "check" and bool(result["issues"])))
    except (ValueError, OSError, sqlite3.Error) as exc:
        print(str(exc), file=sys.stderr)
        sys.exit(2)
