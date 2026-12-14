import importlib.util
from pathlib import Path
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


if __name__ == "__main__":
    unittest.main()
