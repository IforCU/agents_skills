from contextlib import contextmanager
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch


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

    def test_cli_exits_zero_when_reader_closes_output(self):
        env = {k: v for k, v in os.environ.items() if k != "AGENT_HOOKS_DISABLED"}
        reply = json.dumps(PROMPT).encode()
        for data, closed, lines in ((reply, ("stdout",), 1), (reply, ("stdout", "stderr"), None),
                                    (b"{bad", ("stderr",), None)):
            with self.subTest(closed=closed), tempfile.TemporaryDirectory() as tmp:
                proc = subprocess.Popen([sys.executable, "-I", "-B", str(SCRIPT), "--db", str(Path(tmp) / "t.sqlite3"),
                                         "hook", "claude"], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                        stderr=subprocess.PIPE, env=env)
                with proc:
                    for name in closed:  # before the input is sent, so the output can never be delivered
                        getattr(proc, name).close()
                    proc.stdin.write(data)
                    proc.stdin.close()
                    if lines is not None:
                        self.assertEqual(len(proc.stderr.read().decode(errors="replace").splitlines()), lines)
                    self.assertEqual(proc.wait(timeout=30), 0)


class CompactTests(unittest.TestCase):
    def setUp(self):
        self._td = tempfile.TemporaryDirectory()
        self.addCleanup(self._td.cleanup)
        self.root = Path(self._td.name).resolve() / "proj"
        (self.root / ".agent").mkdir(parents=True)
        (self.root / ".agent" / "state.yaml").write_text("x", encoding="utf-8")
        self.sub = self.root / "a" / "b"
        self.sub.mkdir(parents=True)
        marks = patch.object(hooks, "checkpoint_dir", return_value=self.root.parent / "marks")
        marks.start()
        self.addCleanup(marks.stop)

    def payload(self, event, cwd=None, **extra):
        return dict({"hook_event_name": event, "cwd": str(cwd or self.root)}, **extra)

    def test_config_events(self):
        for runtime in ("codex", "claude"):
            default = hooks.config(runtime, SCRIPT)
            self.assertEqual(default, hooks.config(runtime, SCRIPT, events="trace"))
            self.assertEqual(set(default["hooks"]), {"UserPromptSubmit", "PreToolUse", "Stop"})
            cfg = hooks.config(runtime, SCRIPT, "compact")["hooks"]
            expected = {"SessionStart"} if runtime == "codex" else {"PreCompact", "PostToolBatch", "SessionStart"}
            self.assertEqual(set(cfg), expected)
            self.assertEqual(cfg["SessionStart"][0]["matcher"], "compact")
            self.assertNotIn("matcher", cfg.get("PreCompact", [{}])[0])
            self.assertNotIn("matcher", cfg.get("PostToolBatch", [{}])[0])
            for entries in cfg.values():
                handler = entries[0]["hooks"][0]
                self.assertEqual(handler["timeout"], 10)
                self.assertTrue(handler["command"].endswith(" hook " + runtime))
                self.assertEqual("commandWindows" in handler, runtime == "codex" and os.name == "nt")
        with self.assertRaises(ValueError):
            hooks.config("claude", SCRIPT, "all")

    def test_precompact(self):
        text = hooks.compact("claude", self.payload("PreCompact"))
        self.assertIn(str(self.root / ".agent" / "state.yaml"), text)
        self.assertLessEqual(len(text), 1500)
        self.assertEqual(re.findall(r"\((\d)\)", text.split("작업 상태 파일:")[0]), list("1234567"))
        for kept in ("실패한 접근과 원인", "기각한 대안과 이유", "현재 결론에 반하는 근거", "미완료 항목, 차단 요소, 다음 행동"):
            self.assertIn(kept, text)
        self.assertFalse(text.startswith("{"))
        self.assertEqual(hooks.compact("codex", self.payload("PreCompact")), "")

    def test_session_start(self):
        for runtime in ("codex", "claude"):
            out = hooks.compact(runtime, self.payload("SessionStart", source="compact"))
            data = json.loads(out)["hookSpecificOutput"]
            self.assertEqual(data["hookEventName"], "SessionStart")
            self.assertLessEqual(len(data["additionalContext"]), 600)
            self.assertIn("active_group", data["additionalContext"])
            self.assertTrue(out.isascii())
            for source in ("startup", "resume", "clear", None):
                self.assertEqual(hooks.compact(runtime, self.payload("SessionStart", source=source)), "")

    def test_no_output_conditions(self):
        self.assertEqual(hooks.compact("claude", self.payload("PreCompact", agent_id="w")), "")
        self.assertEqual(hooks.compact("claude", self.payload("PreCompact", cwd=self.root.parent)), "")
        for cwd in ("relative/dir", 5, None, "", str(self.root / "missing")):
            self.assertEqual(hooks.compact("claude", dict(self.payload("PreCompact"), cwd=cwd)), "")
        self.assertEqual(hooks.compact("claude", {"hook_event_name": "PreCompact"}), "")

    def test_parent_search_and_git_boundary(self):
        self.assertIn(str(self.root), hooks.compact("claude", self.payload("PreCompact", cwd=self.sub)))
        (self.root / "a" / ".git").mkdir()
        self.assertEqual(hooks.compact("claude", self.payload("PreCompact", cwd=self.sub)), "")
        (self.root / "a" / ".agent").mkdir()
        (self.root / "a" / ".agent" / "state.yaml").write_text("x", encoding="utf-8")
        self.assertIn(str(self.root / "a"), hooks.compact("claude", self.payload("PreCompact", cwd=self.sub)))

    def test_message_fallback(self):
        for template, limit in ((hooks._PRECOMPACT, 1500), (hooks._SESSION, 600)):
            short = hooks.compact_message(template, limit, "/p/.agent/state.yaml")
            self.assertIn("/p/.agent/state.yaml", short)
            for state in ("/" + "d" * 2000 + "/.agent/state.yaml", "/p\n/.agent/state.yaml", "/p\x07/s"):
                text = hooks.compact_message(template, limit, state)
                self.assertLessEqual(len(text), limit)
                self.assertEqual(text, template.format(state=".agent/state.yaml"))
                self.assertNotIn(state, text)

    def run_hook(self, payload, environ=None, runtime="claude"):
        opened, logs = [], []

        @contextmanager
        def open_store():
            opened.append(1)
            yield Store()

        out = hooks.run_hook(runtime, io.BytesIO(json.dumps(payload).encode()), open_store, SCRIPT,
                             environ or {}, logs.append)
        return out, opened, logs

    def test_run_hook_compact_skips_store_and_disable_ids(self):
        out, opened, logs = self.run_hook(self.payload("PreCompact"))
        self.assertTrue(out and not opened and not logs)
        out, opened, logs = self.run_hook(self.payload("PreCompact"), {"AGENT_HOOKS_DISABLED": " Compact-Keep "})
        self.assertEqual((out, opened, logs), ("", [], ["compact-keep: disabled by AGENT_HOOKS_DISABLED"]))
        out, _, _ = self.run_hook(self.payload("PreCompact"), {"AGENT_HOOKS_DISABLED": "skill-trace"})
        self.assertTrue(out)
        trace = dict(PROMPT)
        out, opened, logs = self.run_hook(trace, {"AGENT_HOOKS_DISABLED": "compact-keep"})
        self.assertIn(TASK, out)
        out, opened, logs = self.run_hook(trace, {"AGENT_HOOKS_DISABLED": "skill-trace"})
        self.assertEqual((out, opened), ("", []))

    def test_cli_replay(self):
        harness = SCRIPT
        env = {k: v for k, v in os.environ.items() if k != "AGENT_HOOKS_DISABLED"}
        env.update(dict.fromkeys(("TMPDIR", "TEMP", "TMP"), str(self.root.parent)))
        blocked = self.root / "file"
        blocked.write_text("x")
        cmd = [sys.executable, "-I", "-B", str(harness), "--db", str(blocked / "db"), "hook", "claude"]
        r = subprocess.run(cmd, input=json.dumps(self.payload("PreCompact")).encode(), capture_output=True, env=env)
        self.assertEqual(r.returncode, 0)
        text = r.stdout.decode("utf-8")
        self.assertIn("압축 요약에 다음을 빠짐없이 보존하세요", text)
        self.assertEqual(r.stderr, b"")
        r = subprocess.run(cmd, input=json.dumps(self.payload("SessionStart", source="compact")).encode(),
                           capture_output=True, env=env)
        self.assertEqual(r.returncode, 0)
        self.assertIn("additionalContext", r.stdout.decode())
        r = subprocess.run([sys.executable, "-I", "-B", str(harness), "config", "claude", "--events", "compact"],
                           capture_output=True, env=env)
        self.assertEqual(r.returncode, 0)
        self.assertEqual(set(json.loads(r.stdout)["hooks"]), {"PreCompact", "PostToolBatch", "SessionStart"})


def reply(tokens, **extra):
    """A transcript line for an assistant reply whose three input counters add up to tokens."""
    usage = {"input_tokens": 2, "cache_creation_input_tokens": 3, "cache_read_input_tokens": tokens - 5,
             "output_tokens": 999_999}
    return dict({"type": "assistant", "message": {"model": "claude-x", "usage": usage}}, **extra)


BOUNDARY = {"type": "system", "subtype": "compact_boundary"}


class CheckpointTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.temp = Path(directory.name).resolve()
        self.root = self.temp / "proj"
        (self.root / ".agent").mkdir(parents=True)
        (self.root / ".agent" / "state.yaml").write_text("x", encoding="utf-8")
        self.marks = self.temp / "marks"
        marks = patch.object(hooks, "checkpoint_dir", lambda: self.marks)
        marks.start()
        self.addCleanup(marks.stop)
        self.transcript = self.temp / "session.jsonl"
        self.write(reply(hooks.CHECKPOINT_TOKENS))

    def write(self, *entries, tail=b""):
        lines = [json.dumps(entry, ensure_ascii=False).encode("utf-8") + b"\n" for entry in entries]
        self.transcript.write_bytes(b"".join(lines) + tail)

    def payload(self, **extra):
        return dict({"hook_event_name": "PostToolBatch", "cwd": str(self.root), "session_id": "s1",
                     "transcript_path": str(self.transcript), "permission_mode": "default"}, **extra)

    def run_hook(self, payload, environ=None, runtime="claude"):
        logs = []

        def open_store():
            self.fail("the compact hooks must not open the store")

        out = hooks.run_hook(runtime, io.BytesIO(json.dumps(payload).encode()), open_store, SCRIPT,
                             environ or {}, logs.append)
        return out, logs

    def test_threshold_message_and_once(self):
        self.assertEqual(hooks.CHECKPOINT_TOKENS, 250_000)
        self.write(reply(249_999))
        self.assertEqual(self.run_hook(self.payload()), ("", []))
        self.assertFalse(self.marks.exists())
        self.write(reply(250_000))
        out, logs = self.run_hook(self.payload())
        self.assertEqual((out.count("\n"), out.isascii(), logs), (1, True, []))
        data = json.loads(out)["hookSpecificOutput"]
        self.assertEqual(data["hookEventName"], "PostToolBatch")
        self.assertLessEqual(len(data["additionalContext"]), 600)
        for part in (str(self.root / ".agent" / "state.yaml"), "paths.plan", "버린 접근과 이유", "추론 강도",
                     "파일 변경을 금지", "멈추지 말고"):
            self.assertIn(part, data["additionalContext"])
        marks = list(self.marks.iterdir())
        self.assertEqual([item.name for item in marks], [hashlib.sha256(b"s1").hexdigest()])
        self.assertEqual(marks[0].read_bytes(), b"")
        self.assertEqual(self.run_hook(self.payload()), ("", []))
        self.assertTrue(self.run_hook(self.payload(session_id="s2"))[0])

    def test_long_state_path_stays_within_limit(self):
        for state in ("/" + "d" * 2000 + "/.agent/state.yaml", "/p\n/.agent/state.yaml"):
            text = hooks.compact_message(hooks._CHECKPOINT, hooks.CHECKPOINT_MAX, state)
            self.assertLessEqual(len(text), 600)
            self.assertIn(" .agent/state.yaml", text)

    def test_session_start_compact_rearms(self):
        self.assertTrue(self.run_hook(self.payload())[0])
        start = {"hook_event_name": "SessionStart", "session_id": "s1", "source": "compact"}
        for ignored in (dict(start, source="resume"), dict(start, agent_id="w")):
            self.run_hook(ignored)
            self.assertEqual(self.run_hook(self.payload()), ("", []))
        # outside a project and with compact-keep disabled
        out, logs = self.run_hook(dict(start, cwd=str(self.temp)), {"AGENT_HOOKS_DISABLED": "compact-keep"})
        self.assertEqual((out, logs), ("", ["compact-keep: disabled by AGENT_HOOKS_DISABLED"]))
        self.assertEqual(list(self.marks.iterdir()), [])
        self.assertTrue(self.run_hook(self.payload())[0])
        self.run_hook(start)
        self.assertEqual(self.run_hook(start), ("", []))  # nothing to delete

    def test_no_output_conditions(self):
        for extra in ({"agent_id": "w"}, {"permission_mode": "plan"}, {"cwd": str(self.temp)}, {"session_id": ""},
                      {"transcript_path": str(self.temp / "missing")}, {"transcript_path": None}):
            with self.subTest(extra=extra):
                self.assertEqual(self.run_hook(self.payload(**extra)), ("", []))
        self.assertEqual(self.run_hook(self.payload(), runtime="codex"), ("", []))
        self.assertEqual(self.run_hook(self.payload(), {"AGENT_HOOKS_DISABLED": "Compact-Checkpoint"}),
                         ("", ["compact-checkpoint: disabled by AGENT_HOOKS_DISABLED"]))
        self.assertFalse(self.marks.exists())
        self.assertTrue(self.run_hook(self.payload(), {"AGENT_HOOKS_DISABLED": "compact-keep,skill-trace"})[0])

    def test_unwritable_marker_folder_stays_silent(self):
        self.marks.write_text("a file, not a folder", encoding="utf-8")
        for _ in range(2):
            out, logs = self.run_hook(self.payload())
            self.assertEqual((out, len(logs)), ("", 1))
            self.assertTrue(logs[0].startswith("compact-checkpoint: "))

    def test_skips_entries_that_are_not_main_usage(self):
        synthetic = reply(10)
        synthetic["message"]["model"] = "<synthetic>"
        noise = (reply(900_000, isSidechain=True), synthetic, reply(900_000, type="user"),
                 {"type": "assistant", "message": {"model": "m", "usage": {"input_tokens": 0}}},
                 {"type": "user", "message": {"content": 'quoted "compact_boundary"'}})
        self.write(reply(260_000), *noise, tail=b'{"type": "assistant", "message": {"usage": {"input_t')
        self.assertEqual(hooks.context_tokens(self.transcript), 260_000)
        self.write(reply(100), reply(900_000, isSidechain=True), tail=b"\xff\"assistant\"\n[1]\n")
        self.assertEqual(hooks.context_tokens(self.transcript), 100)

    def test_usage_before_compact_boundary_is_ignored(self):
        self.write(reply(900_000), BOUNDARY, {"type": "user", "isCompactSummary": True})
        self.assertIsNone(hooks.context_tokens(self.transcript))
        self.assertEqual(self.run_hook(self.payload()), ("", []))
        self.write(reply(900_000), BOUNDARY, reply(40_000))
        self.assertEqual(hooks.context_tokens(self.transcript), 40_000)
        self.write(reply(900_000), dict(BOUNDARY, isSidechain=True))
        self.assertEqual(hooks.context_tokens(self.transcript), 900_000)

    def test_chunk_boundaries_and_scan_limit(self):
        korean = {"type": "user", "message": {"content": "한글 경계 " * 20}}
        self.write(reply(1, note="앞"), reply(260_000, note="한글" * 30), korean, korean)
        size = self.transcript.stat().st_size
        for chunk in range(1, 70):
            with self.subTest(chunk=chunk), patch.object(hooks, "TRANSCRIPT_CHUNK", chunk):
                lines = list(hooks._lines_from_end(self.transcript))
                self.assertEqual(lines, self.transcript.read_bytes().split(b"\n")[::-1])
                self.assertEqual(hooks.context_tokens(self.transcript), 260_000)
        self.write(reply(260_000))  # the only line is also the first line of the file
        self.assertEqual(hooks.context_tokens(self.transcript), 260_000)
        self.write(reply(260_000), korean, korean)
        with patch.object(hooks, "TRANSCRIPT_MAX", size // 3), patch.object(hooks, "TRANSCRIPT_CHUNK", 16):
            self.assertIsNone(hooks.context_tokens(self.transcript))
        self.transcript.write_bytes(b"")
        self.assertIsNone(hooks.context_tokens(self.transcript))

    def test_commands_exit_zero_without_the_script(self):
        claude = hooks.config("claude", SCRIPT, "compact")["hooks"]
        commands = {group["hooks"][0]["command"] for groups in claude.values() for group in groups}
        self.assertEqual(len(commands), 1)
        command = commands.pop()
        code = command.split(' -c "', 1)[1].split('"', 1)[0]
        self.assertFalse(set(code) & set('"$`!%'))
        folder = self.temp / "설치 폴더"
        missing = hooks.config("claude", folder / "harness.py", "compact")["hooks"]["PostToolBatch"][0]
        # Neither a missing script nor modules planted in the project may run.
        for name in ("os.py", "runpy.py"):
            (self.root / name).write_text("raise SystemExit(7)", encoding="utf-8")
        env = {**os.environ, **dict.fromkeys(("TMPDIR", "TEMP", "TMP"), str(self.temp))}
        env.pop("AGENT_HOOKS_DISABLED", None)
        shells = [None]  # the platform default shell: sh, or cmd on Windows
        if os.name == "nt":
            # Git Bash sits next to git; a bare "bash" may resolve to the WSL launcher.
            git = shutil.which("git")
            candidates = (folder / "bin" / "bash.exe" for folder in Path(git).parents) if git else ()
            bash = next((path for path in candidates if path.is_file()), None)
            if bash:
                shells.append([str(bash), "-c"])
            shells += [[found, "-NoProfile", "-Command"] for name in ("pwsh", "powershell")
                       if (found := shutil.which(name))]
        for index, shell in enumerate(shells):
            for text, printed in ((command, True), (missing["hooks"][0]["command"], False)):
                with self.subTest(shell=shell, printed=printed):
                    data = json.dumps(self.payload(session_id=f"shell{index}")).encode()
                    result = subprocess.run(text if shell is None else [*shell, text], shell=shell is None,
                                            input=data, capture_output=True, cwd=self.root, env=env, timeout=60)
                    self.assertEqual((result.returncode, result.stderr), (0, b""))
                    self.assertEqual(b"PostToolBatch" in result.stdout, printed)
                    if not printed:
                        self.assertEqual(result.stdout, b"")

    def test_codex_config_is_unchanged(self):
        command = f"{hooks._python()} -I -B {hooks._quote_path(SCRIPT)} hook codex"
        handler = {"type": "command", "command": command, "timeout": 10}
        if os.name == "nt":
            handler["commandWindows"] = command
        self.assertEqual(json.dumps(hooks.config("codex", SCRIPT, "compact")),
                         json.dumps({"hooks": {"SessionStart": [{"matcher": "compact", "hooks": [handler]}]}}))
        self.assertNotIn(" -c ", json.dumps(hooks.config("claude", SCRIPT)))


if __name__ == "__main__":
    unittest.main()
