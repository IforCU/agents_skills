from contextlib import contextmanager
import importlib.util
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("skill_hooks", ROOT / "agent-routing" / "experimental" / "hooks.py")
hooks = importlib.util.module_from_spec(spec)
spec.loader.exec_module(hooks)
SCRIPT = ROOT / "agent-routing" / "experimental" / "harness.py"
TASK = "a" * 32


class Store:
    def __init__(self):
        self.keys = []
        self.problems = []
        self.used = False

    def start(self, key):
        self.keys.append(key)
        return TASK

    def lookup(self, key):
        self.keys.append(key)
        return TASK

    def issues(self, task, phase):
        return self.problems

    def once(self, task):
        if self.used:
            return False
        self.used = True
        return True


class HookTests(unittest.TestCase):
    def test_config(self):
        for runtime, matcher in (("codex", "apply_patch"), ("claude", "Edit|Write|NotebookEdit|Agent")):
            cfg = hooks.config(runtime, SCRIPT)["hooks"]
            self.assertEqual(cfg["PreToolUse"][0]["matcher"], matcher)
            command = cfg["Stop"][0]["hooks"][0]["command"]
            self.assertIn(" -I -B ", command)
            self.assertTrue(command.endswith(" hook " + runtime))
            self.assertIn("harness.py", command)
        with self.assertRaises(ValueError):
            hooks.config("claude", SCRIPT.parent / "evil$path.py")

    def test_prompt_secret_and_key_scope(self):
        for runtime in ("codex", "claude"):
            store = Store()
            payload = {"session_id": "secret-session", "turn_id": "turn", "prompt": "secret-prompt", "hook_event_name": "UserPromptSubmit"}
            result = hooks.handle(runtime, payload, store, SCRIPT)
            self.assertNotIn("secret", str(result) + str(store.keys))
            context = result["hookSpecificOutput"]["additionalContext"]
            self.assertIn(TASK, context)
            self.assertIn("--policy mandatory --output", context)
            self.assertIn("--evidence", context)
            self.assertEqual(len(store.keys[0]), 64)
            payload["turn_id"] = "other"
            hooks.handle(runtime, payload, store, SCRIPT)
            self.assertEqual(store.keys[0] == store.keys[1], runtime == "claude")

    def test_pre_stop_and_invalid(self):
        for runtime, tool in (("codex", "apply_patch"), ("claude", "Agent")):
            store = Store()
            payload = {"session_id": "s", "turn_id": "t", "hook_event_name": "PreToolUse", "tool_name": tool}
            store.problems = ["missing:skill"]
            self.assertIn("missing:skill", str(hooks.handle(runtime, payload, store, SCRIPT)))
            payload["hook_event_name"] = "Stop"
            self.assertEqual(hooks.handle(runtime, payload, store, SCRIPT)["decision"], "block")
            self.assertEqual(hooks.handle(runtime, payload, store, SCRIPT), {})
            payload["stop_hook_active"] = True
            self.assertEqual(hooks.handle(runtime, payload, Store(), SCRIPT), {})
            payload["agent_id"] = "worker"
            self.assertEqual(hooks.handle(runtime, payload, Store(), SCRIPT), {})
        self.assertEqual(hooks.handle("codex", {"session_id": "s", "hook_event_name": "Stop"}, Store(), SCRIPT), {})


PROMPT = {"session_id": "s", "turn_id": "t", "hook_event_name": "UserPromptSubmit", "prompt": "private-request"}


class RunHookTests(unittest.TestCase):
    def run_hook(self, raw, store=None, environ=None, runtime="claude"):
        opened, logs = [], []

        @contextmanager
        def open_store():
            opened.append(1)
            if store is None:
                raise RuntimeError("db unavailable")
            yield store

        out = hooks.run_hook(runtime, io.BytesIO(raw), open_store, SCRIPT, environ or {}, logs.append)
        return out, opened, logs

    def test_config_timeout_and_windows_command(self):
        for runtime in ("codex", "claude"):
            cfg = hooks.config(runtime, SCRIPT)["hooks"]
            self.assertEqual(set(cfg), {"UserPromptSubmit", "PreToolUse", "Stop"})
            for entries in cfg.values():
                handler = entries[0]["hooks"][0]
                self.assertEqual(handler["type"], "command")
                self.assertEqual(handler["timeout"], 10)
                if runtime == "codex" and os.name == "nt":
                    self.assertEqual(handler["commandWindows"], handler["command"])
                else:
                    self.assertNotIn("commandWindows", handler)

    def test_disabled_ids(self):
        raw = json.dumps(PROMPT).encode()
        for value in ("skill-trace", " Other , SKILL-TRACE "):
            out, opened, logs = self.run_hook(raw, Store(), {"AGENT_HOOKS_DISABLED": value})
            self.assertEqual((out, opened), ("", []))
            self.assertEqual(logs, ["skill-trace: disabled by AGENT_HOOKS_DISABLED"])
        out, opened, logs = self.run_hook(raw, Store(), {"AGENT_HOOKS_DISABLED": "other-hook,unknown"})
        self.assertIn(TASK, out)
        self.assertEqual(logs, [])

    def test_input_limit(self):
        base = json.dumps(PROMPT).encode()
        exact = base + b" " * (1024 * 1024 - len(base))
        out, opened, _ = self.run_hook(exact, Store())
        self.assertIn(TASK, out)
        out, opened, logs = self.run_hook(exact + b" ", Store())
        self.assertEqual((out, opened), ("", []))
        self.assertEqual(logs, ["skill-trace: input over 1 MiB, skipped"])

    def test_over_limit_input_is_drained(self):
        stream = io.BytesIO(b" " * (3 * 1024 * 1024))
        out = hooks.run_hook("claude", stream, lambda: self.fail("opened"), SCRIPT, {}, lambda line: None)
        self.assertEqual(out, "")
        self.assertEqual(stream.read(), b"")

    def test_invalid_input_and_errors_are_silent(self):
        for raw in (b"{bad", b"[]", b"\xff", b""):
            out, opened, logs = self.run_hook(raw, Store())
            self.assertEqual((out, opened, len(logs)), ("", [], 1))
        out, opened, logs = self.run_hook(json.dumps(PROMPT).encode(), None)
        self.assertEqual((out, len(logs)), ("", 1))
        self.assertNotIn("private", logs[0])

        class Broken(Store):
            def start(self, key):
                raise OSError("disk")

        out, _, logs = self.run_hook(json.dumps(PROMPT).encode(), Broken())
        self.assertEqual((out, len(logs)), ("", 1))

    def test_normal_result_matches_handle(self):
        for runtime in ("codex", "claude"):
            payload = dict(PROMPT)
            out, _, logs = self.run_hook(json.dumps(payload).encode(), Store(), runtime=runtime)
            self.assertEqual(json.loads(out), hooks.handle(runtime, payload, Store(), SCRIPT))
            self.assertEqual(logs, [])
        out, _, _ = self.run_hook(json.dumps({"hook_event_name": "Other"}).encode(), Store())
        self.assertEqual(json.loads(out), {})

    def test_cli_replay_exits_zero_without_storing_prompt(self):
        harness = SCRIPT
        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp) / "t.sqlite3"
            env = {k: v for k, v in os.environ.items() if k != "AGENT_HOOKS_DISABLED"}

            def replay(data, extra=None):
                run_env = dict(env, **(extra or {}))
                return subprocess.run([sys.executable, "-I", "-B", str(harness), "--db", str(db), "hook", "claude"],
                                      input=data, capture_output=True, env=run_env)

            ok = replay(json.dumps(PROMPT).encode())
            self.assertEqual(ok.returncode, 0)
            self.assertIn("additionalContext", ok.stdout.decode())
            self.assertNotIn(b"private-request", db.read_bytes())
            off = replay(json.dumps(PROMPT).encode(), {"AGENT_HOOKS_DISABLED": "skill-trace"})
            self.assertEqual((off.returncode, off.stdout), (0, b""))
            self.assertIn("disabled by AGENT_HOOKS_DISABLED", off.stderr.decode())
            for data in (b"{bad", b" " * (1024 * 1024 + 1)):
                bad = replay(data)
                self.assertEqual((bad.returncode, bad.stdout), (0, b""))
                self.assertEqual(len(bad.stderr.decode().strip().splitlines()), 1)
        with tempfile.TemporaryDirectory() as tmp:
            blocked = Path(tmp) / "file"
            blocked.write_text("x")
            r = subprocess.run([sys.executable, "-I", "-B", str(harness), "--db", str(blocked / "db"),
                                "hook", "claude"], input=json.dumps(PROMPT).encode(), capture_output=True)
            self.assertEqual((r.returncode, r.stdout), (0, b""))


if __name__ == "__main__":
    unittest.main()
