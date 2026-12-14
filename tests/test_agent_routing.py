from contextlib import redirect_stdout
from io import StringIO
import json
import os
from pathlib import Path
import runpy
import shutil
import subprocess
import sys
import tempfile
import tomllib
import unittest
from unittest.mock import patch


INSTALLER = Path(__file__).resolve().parents[1] / "install-agent-routing.py"
DEFAULTS = json.loads((INSTALLER.parent / "agent-routing/models.json").read_text(encoding="utf-8"))


class AgentRoutingTest(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory(prefix="agent-routing-test-")
        self.addCleanup(directory.cleanup)
        self.installer = INSTALLER
        self.workspace = Path(directory.name)
        self.codex = Path(directory.name) / "Codex 사용자"
        self.claude = Path(directory.name) / "Claude 사용자"
        self.env = {**os.environ, "CODEX_HOME": str(self.codex), "CLAUDE_CONFIG_DIR": str(self.claude)}

    def command(self, *args, expected=0):
        result = subprocess.run(
            [sys.executable, "-B", str(self.installer), *args], env=self.env, check=False,
            capture_output=True, encoding="utf-8", timeout=15,
        )
        self.assertEqual(result.returncode, expected, result.stdout + result.stderr)
        return result.stdout + result.stderr

    def copy_source(self, name):
        source = self.workspace / name
        source.mkdir()
        self.installer = source / INSTALLER.name
        shutil.copy2(INSTALLER, self.installer)
        shutil.copytree(INSTALLER.parent / "agent-routing", source / "agent-routing")
        return source / "agent-routing"

    def write_overrides(self, root, value):
        path = root / "agent-routing/models.local.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(value), encoding="utf-8")

    def test_fresh_install_preview_verification_and_repeat(self):
        self.command("--dry-run")
        self.command("--check", expected=1)
        self.assertFalse(self.codex.exists())
        self.assertFalse(self.claude.exists())
        output = self.command()
        self.assertIn(f"--effort {DEFAULTS['claude']['main']['effort']}", output)
        self.assertIn(f"model_reasoning_effort={DEFAULTS['codex']['main']['effort']}", output)
        standard = tomllib.loads((self.codex / "agents/standard_worker.toml").read_text(encoding="utf-8"))
        standard_defaults = DEFAULTS["codex"]["standard"]
        self.assertEqual(standard["name"], "standard_worker")
        self.assertEqual(standard["model"], standard_defaults["model"])
        self.assertEqual(standard["model_reasoning_effort"], standard_defaults["effort"])
        light = (self.claude / "agents/light-worker.md").read_text(encoding="utf-8")
        light_defaults = DEFAULTS["claude"]["light"]
        self.assertIn(f'model: "{light_defaults["model"]}"\neffort: "{light_defaults["effort"]}"', light)
        self.assertIn("disallowedTools: Agent", light)
        for role in ("light", "standard"):
            codex_worker = (self.codex / f"agents/{role}_worker.toml").read_text(encoding="utf-8")
            claude_worker = (self.claude / f"agents/{role}-worker.md").read_text(encoding="utf-8")
            for prompt in (tomllib.loads(codex_worker)["developer_instructions"], claude_worker):
                self.assertIn("## Worker Reasoning Policy", prompt)
                self.assertIn("High reasoning effort does not authorize broader task scope.", prompt)
                self.assertIn("Light workers must not make architectural decisions.", prompt)
                self.assertIn("Escalate unresolved issues to the parent agent.", prompt)
        before = {path: path.stat().st_mtime_ns for path in self.codex.rglob("*") if path.is_file()}
        self.command("--check")
        self.command()
        self.assertEqual(before, {path: path.stat().st_mtime_ns for path in self.codex.rglob("*") if path.is_file()})

    def test_common_behavior_install_and_managed_update(self):
        behavior_file = self.copy_source("source") / "behavior.md"
        behavior = behavior_file.read_text(encoding="utf-8").strip()
        self.assertTrue(behavior.startswith("## Core Behavioral Policy\n"))
        for root, filename in ((self.codex, "AGENTS.md"), (self.claude, "CLAUDE.md")):
            root.mkdir()
            (root / filename).write_text("Personal guidance before installation.\n", encoding="utf-8")

        def prompts():
            return [
                (self.codex / "AGENTS.md").read_text(encoding="utf-8"),
                (self.claude / "CLAUDE.md").read_text(encoding="utf-8"),
                *(tomllib.loads((self.codex / f"agents/{role}_worker.toml").read_text(encoding="utf-8"))["developer_instructions"]
                  for role in ("light", "standard")),
                *((self.claude / f"agents/{role}-worker.md").read_text(encoding="utf-8")
                  for role in ("light", "standard")),
            ]

        def assert_behavior(expected):
            installed = prompts()
            # Main guidance and Codex workers carry the policy once. Claude workers load the
            # user CLAUDE.md, so they point to it instead of repeating the shared sections.
            for prompt in installed[:4]:
                self.assertEqual(prompt.count(expected), 1)
            for worker in installed[4:]:
                self.assertNotIn(expected, worker)
                self.assertIn("사용자 지침(CLAUDE.md)", worker)
            for worker in installed[2:]:
                self.assertNotIn("## 하위 에이전트 작업 배정", worker)
                self.assertIn("메인 전용이므로 적용하지 않고", worker)

        self.command()
        assert_behavior(behavior)
        for root, filename in ((self.codex, "AGENTS.md"), (self.claude, "CLAUDE.md")):
            with (root / filename).open("a", encoding="utf-8") as guidance:
                guidance.write("User guidance after installation.\n")
        updated = behavior + "\n\nCommon behavior update for regression testing."
        behavior_file.write_text(updated + "\n", encoding="utf-8")
        self.command("--check", expected=1)
        before = {p: p.read_bytes() for root in (self.codex, self.claude)
                  for p in root.rglob("*") if p.is_file()}
        self.command("--update", "--dry-run")
        self.assertEqual(before, {p: p.read_bytes() for root in (self.codex, self.claude)
                                  for p in root.rglob("*") if p.is_file()})
        self.command("--update")
        self.command("--check")
        assert_behavior(updated)
        for prompt in prompts()[:2]:
            self.assertIn("Personal guidance before installation.", prompt)
            self.assertIn("User guidance after installation.", prompt)

    def test_invalid_behavior_templates_fail_before_writing(self):
        templates = self.copy_source("invalid-source")
        token = "{{CORE_BEHAVIORAL_POLICY}}"
        originals = {name: (templates / name).read_text(encoding="utf-8")
                     for name in ("behavior.md", "policy.md", "worker.md")}
        cases = [("behavior.md", "   \n")]
        for name in ("policy.md", "worker.md"):
            self.assertEqual(originals[name].count(token), 1)
            cases.extend(((name, originals[name].replace(token, "")),
                          (name, originals[name].replace(token, token + token))))
        for name, contents in cases:
            with self.subTest(template=name, token_count=contents.count(token)):
                for filename, original in originals.items():
                    (templates / filename).write_text(original, encoding="utf-8")
                (templates / name).write_text(contents, encoding="utf-8")
                self.assertIn(name, self.command(expected=1))
                self.assertFalse(self.codex.exists())
                self.assertFalse(self.claude.exists())

    def test_skill_router_is_shared_and_validated(self):
        source = self.copy_source("router")
        path = source / "skills.md"
        policy = path.read_text(encoding="utf-8").strip()
        path.write_text(" ", encoding="utf-8")
        self.assertIn("skills.md", self.command(expected=1))
        self.assertFalse(self.codex.exists())
        path.write_text(policy, encoding="utf-8")
        self.command()
        prompts = [(self.codex / "AGENTS.md").read_text(encoding="utf-8"),
                   (self.claude / "CLAUDE.md").read_text(encoding="utf-8")]
        for role in ("standard", "light"):
            prompts.append(tomllib.loads((self.codex / f"agents/{role}_worker.toml")
                                         .read_text(encoding="utf-8"))["developer_instructions"])
        for prompt in prompts:
            self.assertEqual(prompt.count(policy), 1)
        for role in ("standard", "light"):
            self.assertNotIn(policy, (self.claude / f"agents/{role}-worker.md").read_text(encoding="utf-8"))
        for path in (self.codex / "hooks.json", self.claude / "settings.json"):
            self.assertFalse(path.exists())
        with (source / "worker.md").open("a", encoding="utf-8") as stream:
            stream.write("{{SKILL_ROUTER}}")
        self.assertIn("worker.md", self.command("--update", expected=1))

    def test_preserves_instructions_and_uses_active_override(self):
        self.codex.mkdir()
        guidance = self.codex / "AGENTS.md"
        override = self.codex / "AGENTS.override.md"
        guidance.write_bytes(b"# Personal rules\r\n")
        self.command("--target", "codex")
        override.write_bytes(b"\xef\xbb\xbf# Override\r\nKeep this line.")
        self.assertIn("AGENTS.override.md", self.command("--check", "--target", "codex", expected=1))
        self.assertIn("활성 지침 파일", self.command("--target", "codex", expected=1))
        self.command("--update", "--target", "codex")
        # Moving the policy leaves the user's file exactly as it was before installation.
        self.assertEqual(guidance.read_bytes(), b"# Personal rules\r\n")
        self.assertTrue(override.read_bytes().startswith(b"\xef\xbb\xbf# Override\r\nKeep this line.\r\n\r\n"))
        backups = list(self.codex.glob("agent-routing/backups/*/AGENTS.override.md"))
        self.assertEqual([backup.read_bytes() for backup in backups], [b"\xef\xbb\xbf# Override\r\nKeep this line."])
        override.write_bytes(override.read_bytes() + b"\n# Subsequent user edit\n")
        self.command("--target", "codex", "--check")
        self.assertFalse(self.claude.exists())

    def test_custom_main_selections_leave_workers_and_global_settings_intact(self):
        self.codex.mkdir()
        self.claude.mkdir()
        (self.codex / "config.toml").write_bytes(b'model = "another-model"\n')
        (self.claude / "settings.json").write_bytes(b'{"model":"sonnet"}\n')
        self.command()
        codex_worker = self.codex / "agents/standard_worker.toml"
        claude_worker = self.claude / "agents/standard-worker.md"
        before = [path.read_bytes() for path in (codex_worker, claude_worker)]
        self.write_overrides(self.codex, {"main": {"model": "gpt-6.2-astra", "effort": "xhigh"}})
        self.write_overrides(self.claude, {"main": {"model": "fable", "effort": "max"}})
        output = self.command("--check")
        self.assertIn("gpt-6.2-astra", output)
        self.assertIn("model_reasoning_effort=xhigh", output)
        self.assertIn("fable", output)
        self.assertIn("--effort max", output)
        self.assertEqual(before, [path.read_bytes() for path in (codex_worker, claude_worker)])
        self.assertEqual((self.codex / "config.toml").read_bytes(), b'model = "another-model"\n')
        self.assertEqual((self.claude / "settings.json").read_bytes(), b'{"model":"sonnet"}\n')

    def test_worker_override_requires_update_and_keeps_other_role_defaults(self):
        self.command()
        worker = self.claude / "agents/light-worker.md"
        before = worker.read_bytes()
        self.write_overrides(self.claude, {"light": {"model": "vendor/custom-model-2027", "effort": "xhigh"}})
        self.command("--check", expected=1)
        self.command(expected=1)
        self.command("--update", "--dry-run")
        self.assertEqual(worker.read_bytes(), before)
        self.command("--update")
        self.command("--check")
        self.assertIn('model: "vendor/custom-model-2027"\neffort: "xhigh"', worker.read_text(encoding="utf-8"))
        standard = (self.claude / "agents/standard-worker.md").read_text(encoding="utf-8")
        self.assertIn(f'model: "{DEFAULTS["claude"]["standard"]["model"]}"', standard)

    def test_unmanaged_collision_prevents_writing_either_target(self):
        worker = self.claude / "agents/light-worker.md"
        worker.parent.mkdir(parents=True)
        worker.write_bytes(b"custom worker")
        self.assertIn("light-worker.md", self.command(expected=1))
        self.assertFalse(self.codex.exists())
        self.assertEqual(worker.read_bytes(), b"custom worker")
        self.assertFalse((self.claude / "CLAUDE.md").exists())

    def test_locally_edited_worker_and_invalid_config_fail_safely(self):
        self.command()
        worker = self.codex / "agents/standard_worker.toml"
        original = worker.read_bytes()
        worker.write_bytes(original + b"\n# edited\n")
        self.assertIn(worker.name, self.command("--update", expected=1))
        self.assertEqual(worker.read_bytes(), original + b"\n# edited\n")
        worker.write_bytes(original)
        self.write_overrides(self.claude, {"main": {"effort": "extra high"}})
        self.assertIn("effort", self.command("--check", expected=1))

    def test_existing_install_lock_prevents_any_config_writes(self):
        lock = self.codex / "agent-routing/install.lock"
        lock.parent.mkdir(parents=True)
        lock.write_bytes(b"12345\n")
        self.assertIn(lock.name, self.command(expected=1))
        self.assertEqual(lock.read_bytes(), b"12345\n")
        self.assertFalse((self.claude / "agent-routing/install.lock").exists())
        self.assertFalse((self.claude / "CLAUDE.md").exists())
        self.assertFalse((self.codex / "AGENTS.md").exists())

    def test_partial_write_rolls_back_both_targets(self):
        installer = runpy.run_path(str(INSTALLER))
        apply_plans = installer["apply_plans"]
        replace_file = installer["replace_file"]
        known_file = self.codex / "AGENTS.md"
        known_file.parent.mkdir()
        known_file.write_bytes(b"Existing personal instructions\n")

        def fail_on_claude_worker(root, path, data, mode):
            if root == self.claude and path.name == "standard-worker.md":
                raise OSError("simulated failed replacement")
            replace_file(root, path, data, mode)

        with patch.dict(os.environ, self.env):
            plans = [installer["plan_target"](name, root, DEFAULTS)
                     for name, root in (("codex", self.codex), ("claude", self.claude))]
            with (patch.dict(apply_plans.__globals__, {"replace_file": fail_on_claude_worker}),
                  redirect_stdout(StringIO())):
                with self.assertRaisesRegex(OSError, "simulated failed replacement"):
                    apply_plans(plans)

        self.assertEqual(known_file.read_bytes(), b"Existing personal instructions\n")
        self.assertEqual(list((self.codex / "agents").iterdir()), [])
        self.assertFalse((self.codex / "agent-routing/installed.json").exists())
        self.assertFalse((self.claude / "CLAUDE.md").exists())
        self.assertTrue(list(self.codex.glob("agent-routing/backups/*/manifest.json")))

    def test_removed_override_policy_is_restored_with_update(self):
        self.codex.mkdir()
        guidance = self.codex / "AGENTS.md"
        override = self.codex / "AGENTS.override.md"
        guidance.write_bytes(b"user rule A\n")
        self.command("--target", "codex")
        override.write_bytes(b"override rule\n")
        self.command("--update", "--target", "codex")
        self.assertEqual(guidance.read_bytes(), b"user rule A\n")
        override.unlink()
        self.assertIn("활성 지침 파일", self.command("--target", "codex", expected=1))
        self.assertIn("확인 필요", self.command("--check", "--target", "codex", expected=1))
        self.command("--update", "--target", "codex")
        self.command("--check", "--target", "codex")
        self.assertIn(b"<!-- agent-routing:begin -->", guidance.read_bytes())
        self.assertTrue(guidance.read_bytes().startswith(b"user rule A\n\n"))

    def test_missing_records_adopt_identical_files_but_not_different_ones(self):
        self.command()
        for root in (self.codex, self.claude):
            (root / "agent-routing/installed.json").unlink()
        self.command("--check", expected=1)
        self.command()
        self.command("--check")
        self.assertTrue((self.claude / "agent-routing/installed.json").exists())
        (self.claude / "agent-routing/installed.json").unlink()
        worker = self.claude / "agents/standard-worker.md"
        worker.write_bytes(worker.read_bytes() + b"\nlocal note\n")
        self.assertIn("--update --force", self.command("--target", "claude", expected=1))
        self.assertFalse((self.claude / "agent-routing/installed.json").exists())

    def test_modified_items_are_replaced_only_with_force(self):
        self.command()
        worker = self.claude / "agents/light-worker.md"
        guidance = self.claude / "CLAUDE.md"
        original_worker, original_guidance = worker.read_bytes(), guidance.read_bytes()
        edited_worker = original_worker.replace(b"description:", b"description: \"edited\"\nold_description:", 1)
        worker.write_bytes(edited_worker)
        edited_guidance = original_guidance.replace(b"## Core Behavioral Policy", b"## Core Behavioral Policy (edited)", 1)
        self.assertNotEqual(edited_guidance, original_guidance)
        guidance.write_bytes(edited_guidance)
        self.assertIn("--update --force", self.command("--update", expected=1))
        self.command("--force", expected=2)
        self.command("--update", "--force", "--dry-run")
        self.assertEqual(worker.read_bytes(), edited_worker)
        output = self.command("--update", "--force")
        self.assertIn("백업 후 교체", output)
        self.assertEqual(worker.read_bytes(), original_worker)
        self.assertEqual(guidance.read_bytes(), original_guidance)
        self.command("--check")
        backups = list(self.claude.glob("agent-routing/backups/*/agents/light-worker.md"))
        self.assertEqual([backup.read_bytes() for backup in backups], [edited_worker])

    def test_uninstall_removes_only_managed_items(self):
        self.codex.mkdir()
        (self.codex / "AGENTS.md").write_bytes(b"# Personal rules\r\nKeep me.\r\n")
        self.write_overrides(self.claude, {"light": {"effort": "medium"}})
        self.command()
        with (self.codex / "AGENTS.md").open("ab") as stream:
            stream.write(b"Added after install.\r\n")
        self.command("--uninstall", "--update", expected=2)
        before = {p: p.read_bytes() for root in (self.codex, self.claude) for p in root.rglob("*") if p.is_file()}
        self.assertIn("삭제 예정", self.command("--uninstall", "--dry-run"))
        self.assertEqual(before, {p: p.read_bytes() for root in (self.codex, self.claude)
                                  for p in root.rglob("*") if p.is_file()})
        self.command("--uninstall")
        self.assertEqual((self.codex / "AGENTS.md").read_bytes(),
                         b"# Personal rules\r\nKeep me.\r\n\r\nAdded after install.\r\n")
        self.assertFalse((self.claude / "CLAUDE.md").exists())
        for root in (self.codex, self.claude):
            self.assertEqual(list((root / "agents").iterdir()), [])
            self.assertFalse((root / "agent-routing/installed.json").exists())
        self.assertTrue((self.claude / "agent-routing/models.local.json").exists())
        self.assertIn("제거할 설치 항목이 없습니다", self.command("--uninstall"))
        self.command()
        worker = self.codex / "agents/light_worker.toml"
        worker.write_bytes(worker.read_bytes() + b"\n# edited\n")
        self.assertIn("--uninstall --force", self.command("--uninstall", expected=1))
        self.command("--uninstall", "--force")
        self.assertFalse(worker.exists())


if __name__ == "__main__":
    unittest.main()
