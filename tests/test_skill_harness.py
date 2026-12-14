import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "agent-routing/experimental/harness.py"


class HarnessTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.db = Path(directory.name) / "local.sqlite3"

    def command(self, *args, payload=None, expected=0):
        proc = subprocess.run([sys.executable, "-I", "-B", SCRIPT, "--db", self.db, *args],
                              input=json.dumps(payload), capture_output=True, encoding="utf-8", timeout=10)
        self.assertEqual(proc.returncode, expected, proc.stderr)
        if not expected == 2:
            return proc.stdout if args[0] == "load" else json.loads(proc.stdout)

    def select(self, task, *options):
        self.command("select", task, "sync", "--policy", "mandatory", "--output", "status",
                     "--check", "read-only", *options)

    def test_preflight_order_recheck_and_evidence(self):
        task = self.command("start")["task"]
        self.command("check", task, "--phase", "pre", "--require", "sync", expected=1)
        self.select(task)
        self.command("check", task, "--phase", "pre", expected=1)
        self.command("record", task, "sync", "Verified", "--evidence", "ok", expected=2)
        self.command("load", task, "sync", ROOT / "skills/index/SKILL.md", expected=2)
        path = ROOT / "skills/sync/SKILL.md"
        self.assertEqual(self.command("load", task, "sync", path).strip(),
                         path.read_text(encoding="utf-8").strip())
        self.command("check", task, "--phase", "pre", "--require", "sync")
        self.command("check", task, expected=1)
        self.command("record", task, "sync", "Applied", "--evidence", "state inspected")
        self.command("check", task, expected=1)
        self.command("record", task, "sync", "Verified", "--evidence", "diff clean")
        self.command("check", task)
        history = self.command("show", task)["history"]
        self.assertEqual(history[1]["source"], "reader")
        self.assertEqual(history[1]["digest"], hashlib.sha256(path.read_bytes()).hexdigest())
        self.assertEqual(history[-1]["source"], "self-report")

    def test_skips_failures_and_recovery(self):
        task = self.command("start")["task"]
        self.select(task)
        for state in ("Skipped", "Failed"):
            self.command("record", task, "sync", state, "--evidence", "  ", expected=2)
            self.command("record", task, "sync", state, "--evidence", "unavailable")
            self.command("check", task, expected=1)
            self.command("record", task, "sync", "Selected", "--evidence", "now available")
        self.command("select", task, "ref", "--policy", "reference", "--output", "a",
                     "--check", "b", expected=2)

    def test_artifact_missing_wrong_empty_and_stale(self):
        task = self.command("start")["task"]
        path = self.db.parent / "출력 파일"
        self.select(task, "--artifact", path, "--sha256", hashlib.sha256(b"valid").hexdigest())
        for state in ("Loaded", "Applied"):
            self.command("record", task, "sync", state, "--evidence", "test")
        verify = ("record", task, "sync", "Verified", "--evidence", "fixture")
        self.command(*verify, expected=2)
        for data in (b"", b"other"):
            path.write_bytes(data)
            self.command(*verify, expected=2)
        path.write_bytes(b"valid")
        self.command(*verify)
        self.command("check", task)
        path.write_bytes(b"changed")
        self.command("check", task, expected=1)
        path.unlink()
        self.command("check", task, expected=1)

    def test_adapter_round_trip_and_privacy(self):
        for runtime, tool in (("codex", "apply_patch"), ("claude", "Edit")):
            def hook(event, **kwargs):
                return self.command("hook", runtime, payload=dict(
                    session_id="private-session", turn_id="t", hook_event_name=event, **kwargs))
            self.command("config", runtime)
            text = hook("UserPromptSubmit", prompt="private-request")["hookSpecificOutput"]["additionalContext"]
            task = re.search("[0-9a-f]{32}", text)[0]
            self.assertEqual(hook("Stop"), {})
            self.select(task)
            self.assertIn("sync/Selected", str(hook("PreToolUse", tool_name=tool)))
            self.assertEqual(hook("Stop", stop_hook_active=True), {})
            self.assertEqual(hook("Stop")["decision"], "block")
            self.assertEqual(hook("Stop"), {})
            self.assertNotIn(b"private-", self.db.read_bytes())


if __name__ == "__main__":
    unittest.main()
