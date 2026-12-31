from contextlib import redirect_stdout
import hashlib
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
EXPERIMENTAL = INSTALLER.parent / "agent-routing/experimental"
DEFAULTS = json.loads((INSTALLER.parent / "agent-routing/models.json").read_text(encoding="utf-8"))


class AgentRoutingTest(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory(prefix="agent-routing-test-")
        self.addCleanup(directory.cleanup)
        self.installer = INSTALLER
        self.workspace = Path(directory.name)
        self.codex = Path(directory.name) / "Codex 사용자"
        self.claude = Path(directory.name) / "Claude 사용자"
        self.gemini = Path(directory.name) / "Gemini 사용자"
        self.env = {**os.environ, "CODEX_HOME": str(self.codex), "CLAUDE_CONFIG_DIR": str(self.claude),
                    "AGENT_ROUTING_GEMINI_DIR": str(self.gemini)}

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

    def test_gemini_target_preview_install_update_and_uninstall(self):
        source = self.copy_source("gemini-source")
        self.command("--target", "gemini", "--dry-run")
        self.assertFalse(self.gemini.exists())
        self.assertFalse(self.codex.exists())
        self.assertFalse(self.claude.exists())

        output = self.command("--target", "gemini", "--no-hooks")
        self.assertIn("agy --model", output)
        self.assertIn("gemini-helium", output)
        self.assertIn("--effort high", output)
        self.assertTrue((self.gemini / "GEMINI.md").is_file())
        standard = (self.gemini / "agents/standard-worker.md").read_text(encoding="utf-8")
        light = (self.gemini / "agents/light-worker.md").read_text(encoding="utf-8")
        for worker in (standard, light):
            self.assertIn('model: "inherit"', worker)
            self.assertIn("mainAgent: false", worker)
            self.assertIn("subagent: true", worker)
            self.assertNotRegex(worker, r"(?m)^\s*effort:")
        guidance = self.gemini / "GEMINI.md"
        installed_guidance = guidance.read_text(encoding="utf-8")
        self.assertIn("<!-- agent-routing:begin -->", installed_guidance)
        self.assertIn("invoke_subagent", installed_guidance)
        self.assertFalse((self.gemini / "settings.json").exists())
        self.assertFalse((self.gemini / "hooks.json").exists())
        self.command("--target", "gemini", "--check", "--no-hooks")
        before = {path: path.stat().st_mtime_ns for path in self.gemini.rglob("*") if path.is_file()}
        self.command("--target", "gemini", "--no-hooks")
        self.assertEqual(before, {path: path.stat().st_mtime_ns for path in self.gemini.rglob("*") if path.is_file()})

        with guidance.open("a", encoding="utf-8") as stream:
            stream.write("\nPersonal Gemini guidance.\n")
        worker_template = source / "worker.md"
        worker_template.write_text(worker_template.read_text(encoding="utf-8") + "\nGemini update marker.\n",
                                   encoding="utf-8")
        self.write_overrides(self.gemini, {"main": {"model": "gemini-4-neon", "effort": "medium"}})
        self.command("--target", "gemini", "--check", "--no-hooks", expected=1)
        updated = self.command("--target", "gemini", "--update", "--no-hooks")
        self.assertIn("agy --model", updated)
        self.assertIn("gemini-4-neon", updated)
        self.assertIn("--effort medium", updated)
        self.assertIn("Gemini update marker.", (self.gemini / "agents/standard-worker.md").read_text(encoding="utf-8"))
        self.assertIn("Personal Gemini guidance.", guidance.read_text(encoding="utf-8"))
        self.command("--target", "gemini", "--check", "--no-hooks")

        self.command("--target", "gemini", "--uninstall")
        self.assertIn("Personal Gemini guidance.", guidance.read_text(encoding="utf-8"))
        self.assertTrue((self.gemini / "agent-routing/models.local.json").is_file())
        self.assertFalse((self.gemini / "agents/standard-worker.md").exists())
        self.assertFalse((self.gemini / "agents/light-worker.md").exists())
        self.assertFalse((self.gemini / "agent-routing/installed.json").exists())

    def test_all_target_includes_gemini_while_default_remains_two_tools(self):
        default_output = self.command("--dry-run")
        self.assertIn("[codex]", default_output)
        self.assertIn("[claude]", default_output)
        self.assertNotIn("[gemini]", default_output)
        self.assertFalse(self.gemini.exists())
        output = self.command("--target", "all", "--dry-run", "--no-hooks")
        self.assertIn("[codex]", output)
        self.assertIn("[claude]", output)
        self.assertIn("[gemini]", output)
        self.assertFalse(self.gemini.exists())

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
        self.command("--no-hooks")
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
        self.assertIn("worker.md", self.command("--update", "--no-hooks", expected=1))

    def test_application_optimization_section_is_installed(self):
        heading, marker = "## Application Optimization", "**R0**"
        self.command("--no-hooks")
        section = (INSTALLER.parent / "agent-routing/optimization.md").read_text(encoding="utf-8").strip()
        installed = {
            "claude main": self.claude / "CLAUDE.md", "codex main": self.codex / "AGENTS.md",
        }
        for role in ("light", "standard"):
            installed[f"claude {role}"] = self.claude / f"agents/{role}-worker.md"
            installed[f"codex {role}"] = self.codex / f"agents/{role}_worker.toml"
        for name, path in installed.items():
            text = path.read_text(encoding="utf-8")
            with self.subTest(file=name):
                self.assertNotIn("{{", text)
                self.assertNotIn("\n\n\n", text)
                if name.startswith("claude ") and name != "claude main":
                    self.assertNotIn(heading, text)
                    self.assertIn("Application Optimization은 함께 로드되는 사용자 지침(CLAUDE.md)", text)
                else:
                    prompt = tomllib.loads(text)["developer_instructions"] if path.suffix == ".toml" else text
                    self.assertEqual(prompt.count(section), 1)
                    self.assertIn(heading, prompt)
                    self.assertIn(marker, prompt)
        for path in self.codex.rglob("*"):
            if path.is_file() and path.suffix in {".md", ".toml"}:
                self.assertNotIn("{{", path.read_text(encoding="utf-8"), str(path))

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
        self.command("--no-hooks")
        codex_worker = self.codex / "agents/standard_worker.toml"
        claude_worker = self.claude / "agents/standard-worker.md"
        before = [path.read_bytes() for path in (codex_worker, claude_worker)]
        self.write_overrides(self.codex, {"main": {"model": "gpt-6.2-astra", "effort": "xhigh"}})
        self.write_overrides(self.claude, {"main": {"model": "fable", "effort": "max"}})
        output = self.command("--check", "--no-hooks")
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

    # Independent reviewers (Claude Code only)

    REVIEWERS = {"reviewer": "independent-reviewer", "direction": "direction-checker"}

    def reviewer_files(self, runtime="claude"):
        root = {"codex": self.codex, "claude": self.claude, "gemini": self.gemini}[runtime]
        suffix = ".toml" if runtime == "codex" else ".md"
        return {role: root / f"agents/{name}{suffix}" for role, name in self.REVIEWERS.items()}

    def forget_reviewers(self, runtime="claude"):
        """Turn an install into one made before reviewers existed."""
        root = {"codex": self.codex, "claude": self.claude, "gemini": self.gemini}[runtime]
        path = root / "agent-routing/installed.json"
        state = json.loads(path.read_text(encoding="utf-8"))
        for file in self.reviewer_files(runtime).values():
            file.unlink()
            del state["hashes"][f"agents/{file.name}"]
        path.write_bytes((json.dumps(state, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))

    def test_reviewers_and_shared_policy_are_installed_for_all_runtimes(self):
        self.command("--target", "all", "--no-hooks")
        policies = {
            "codex": (self.codex / "AGENTS.md").read_text(encoding="utf-8"),
            "claude": (self.claude / "CLAUDE.md").read_text(encoding="utf-8"),
            "gemini": (self.gemini / "GEMINI.md").read_text(encoding="utf-8"),
        }
        for policy in policies.values():
            self.assertIn("independent-reviewer", policy)
            self.assertIn("direction-checker", policy)
            self.assertNotIn("{{", policy)

        for runtime in ("codex", "claude", "gemini"):
            for role, path in self.reviewer_files(runtime).items():
                with self.subTest(runtime=runtime, role=role):
                    text = path.read_text(encoding="utf-8")
                    source = INSTALLER.parent / "agent-routing/reviewers" / f"{path.stem}.md"
                    config = DEFAULTS[runtime][role]
                    if runtime == "codex":
                        parsed = tomllib.loads(text)
                        self.assertEqual(parsed["name"], path.stem)
                        self.assertEqual(parsed["model"], config["model"])
                        self.assertEqual(parsed["model_reasoning_effort"], config["effort"])
                        self.assertIn(source.read_text(encoding="utf-8").strip(),
                                      parsed["developer_instructions"])
                    else:
                        self.assertTrue(text.startswith(f'---\nname: "{path.stem}"\ndescription: '))
                        if runtime == "claude":
                            self.assertIn(f'model: "{config["model"]}"\neffort: "{config["effort"]}"\n'
                                          "disallowedTools: Agent, Edit, Write, NotebookEdit\n---\n", text)
                        else:
                            self.assertIn(f'model: "{config["model"]}"\n', text)
                            self.assertIn("mainAgent: false", text)
                            self.assertIn("subagent: true", text)
                            self.assertNotRegex(text, r"(?m)^\s*effort:")
                        self.assertTrue(text.endswith("---\n\n" +
                                                       source.read_text(encoding="utf-8").strip() + "\n"))

    def test_reviewer_model_override_is_runtime_scoped(self):
        self.write_overrides(self.claude, {"reviewer": {"model": "fable"}})
        self.command()
        files = self.reviewer_files("claude")
        self.assertIn('model: "fable"', files["reviewer"].read_text(encoding="utf-8"))
        self.assertNotIn('model: "fable"', files["direction"].read_text(encoding="utf-8"))
        self.write_overrides(self.codex, {"reviewer": {"model": "x"}})
        self.command("--check", expected=1)

    def test_install_without_reviewers_is_updated(self):
        self.command()
        self.forget_reviewers()
        before = self.snapshot()
        self.assertIn("새 검토자를 설치합니다", self.command(expected=1))
        self.assertEqual(before, self.snapshot())
        self.command("--update")
        self.command("--check")
        self.assertTrue(all(path.exists() for path in self.reviewer_files().values()))

    def test_older_codex_and_gemini_installs_gain_reviewers_on_update(self):
        for runtime in ("codex", "gemini"):
            with self.subTest(runtime=runtime):
                args = ("--target", runtime, "--no-hooks") if runtime == "gemini" else ("--target", runtime)
                self.command(*args)
                files = self.reviewer_files(runtime)
                self.forget_reviewers(runtime)
                before = self.snapshot()
                self.command(*args, "--check", expected=1)
                self.assertEqual(before, self.snapshot())
                self.command(*args, "--update")
                self.command(*args, "--check")
                self.assertTrue(all(path.is_file() for path in files.values()))

    def test_unmanaged_codex_and_gemini_reviewer_conflicts_survive_force(self):
        for runtime in ("codex", "gemini"):
            with self.subTest(runtime=runtime):
                root = {"codex": self.codex, "gemini": self.gemini}[runtime]
                path = self.reviewer_files(runtime)["reviewer"]
                path.parent.mkdir(parents=True)
                original = b"my own reviewer\n"
                path.write_bytes(original)
                args = ("--target", runtime, "--no-hooks") if runtime == "gemini" else ("--target", runtime)
                output = self.command(*args, "--update", "--force", expected=1)
                self.assertIn(path.name, output)
                self.assertEqual(path.read_bytes(), original)
                self.assertFalse((root / "agent-routing/installed.json").exists())

    def test_same_named_user_agent_is_preserved(self):
        self.command()
        self.forget_reviewers()
        mine = self.reviewer_files()["reviewer"]
        mine.write_text("my own agent\n", encoding="utf-8")
        self.assertIn(mine.name, self.command("--update", expected=1))
        self.assertEqual(mine.read_text(encoding="utf-8"), "my own agent\n")
        # Another conflict must not lead to --force replacing a file the message never named.
        policy = self.claude / "CLAUDE.md"
        policy.write_bytes(policy.read_bytes().replace(b"L0", b"L0x", 1))
        before = self.snapshot()
        for options in (("--update",), ("--update", "--force")):
            self.assertIn(mine.name, self.command(*options, expected=1))
            self.assertEqual(before, self.snapshot())
        self.assertIn(mine.name, self.command("--uninstall", "--force"))
        self.assertEqual([mine], list((self.claude / "agents").iterdir()))
        self.assertEqual(mine.read_text(encoding="utf-8"), "my own agent\n")

    def test_same_named_user_agent_without_install_record_is_preserved(self):
        self.command("--target", "codex")
        mine = self.reviewer_files()["direction"]
        mine.parent.mkdir(parents=True)
        mine.write_text("my own agent\n", encoding="utf-8")
        for options in ((), ("--update", "--force")):
            self.assertIn(mine.name, self.command("--target", "claude", *options, expected=1))
        self.command("--uninstall")
        self.assertFalse((self.codex / "AGENTS.md").exists())
        self.command("--uninstall", "--force")
        self.assertEqual(mine.read_text(encoding="utf-8"), "my own agent\n")

    def test_invalid_review_templates_fail_before_writing(self):
        source = self.copy_source("review-source")
        policy = (source / "policy.md").read_text(encoding="utf-8")
        cases = ((source / "review.md", " \n"), (source / "reviewers/direction-checker.md", ""),
                 (source / "policy.md", policy.replace("{{INDEPENDENT_REVIEW}}", "")))
        for path, content in cases:
            with self.subTest(path=path.name):
                original = path.read_bytes()
                path.write_text(content, encoding="utf-8")
                self.command(expected=1)
                path.write_bytes(original)
                self.assertFalse(self.codex.exists() or self.claude.exists())

    # compact-keep Hook installation

    def settings(self, runtime):
        root = self.claude if runtime == "claude" else self.codex
        return root / ("settings.json" if runtime == "claude" else "hooks.json")

    def hook_groups(self, runtime):
        data = json.loads(self.settings(runtime).read_text(encoding="utf-8-sig"))
        return data["hooks"]

    def managed_commands(self, runtime):
        return {event: group["hooks"][0]["command"]
                for event, groups in self.hook_groups(runtime).items()
                for group in groups if "harness.py" in group["hooks"][0]["command"]}

    def run_hook(self, command, payload):
        result = subprocess.run(command, shell=True, input=json.dumps(payload), cwd=self.workspace,
                                capture_output=True, encoding="utf-8", timeout=30, check=False)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        return result.stdout

    def project(self):
        project = self.workspace / "project"
        (project / ".agent").mkdir(parents=True)
        (project / ".agent/state.yaml").write_text("active_group: x\n", encoding="utf-8")
        return project

    def snapshot(self):
        return {p: p.read_bytes() for root in (self.codex, self.claude, self.gemini)
                if root.exists() for p in root.rglob("*") if p.is_file()}

    def conflict_group(self):
        script = (EXPERIMENTAL / "harness.py").as_posix()
        command = f'python -I -B "{script}" hook claude'
        return {"matcher": "compact", "hooks": [{"type": "command", "command": command}]}

    def test_hooks_fresh_install_runs_profile_copies(self):
        project = self.project()
        output = self.command()
        for root in (self.codex, self.claude):
            for name in ("harness.py", "hooks.py"):
                self.assertEqual((root / "agent-routing/hooks" / name).read_bytes(),
                                 (EXPERIMENTAL / name).read_bytes())
        self.assertEqual(set(self.hook_groups("claude")), {"PreCompact", "SessionStart"})
        self.assertEqual(set(self.hook_groups("codex")), {"SessionStart"})
        self.assertIn("/hooks", output)
        for runtime, root in (("claude", self.claude), ("codex", self.codex)):
            for event, command in self.managed_commands(runtime).items():
                script = (root / "agent-routing/hooks/harness.py").as_posix()
                self.assertIn(script, command)
                self.assertNotIn(EXPERIMENTAL.parent.as_posix(), command)
                if event == "PreCompact":
                    text = self.run_hook(command, {"hook_event_name": "PreCompact", "cwd": str(project)})
                    self.assertIn("state.yaml", text)
                    self.assertFalse(text.startswith("{"))
                else:
                    text = self.run_hook(command, {"hook_event_name": "SessionStart", "source": "compact",
                                                   "cwd": str(project)})
                    context = json.loads(text)["hookSpecificOutput"]
                    self.assertEqual(context["hookEventName"], "SessionStart")
                    self.assertIn("active_group", context["additionalContext"])
        before = self.snapshot()
        self.assertIn("일치합니다", self.command())
        self.command("--check")
        self.assertEqual(before, self.snapshot())
        state = json.loads((self.claude / "agent-routing/installed.json").read_text(encoding="utf-8"))
        self.assertEqual(state["version"], 2)
        self.assertEqual(state["hooks"]["settings"], "settings.json")
        self.assertTrue(state["hooks"]["created_settings"])
        self.assertIn("agent-routing/hooks/harness.py", state["hashes"])

    def test_hooks_keep_existing_settings_and_user_groups(self):
        self.codex.mkdir()
        self.claude.mkdir()
        user_prompt = {"hooks": [{"type": "command", "command": "echo prompt"}]}
        user_start = {"matcher": "startup", "hooks": [{"type": "command", "command": "echo start"}]}
        original = {"model": "sonnet", "permissions": {"allow": ["Read"]}, "한글": "값",
                    "hooks": {"UserPromptSubmit": [user_prompt], "SessionStart": [user_start]}}
        self.settings("claude").write_bytes(
            b"\xef\xbb\xbf" + json.dumps(original, ensure_ascii=False, indent=4).replace("\n", "\r\n").encode("utf-8"))
        codex_original = {"hooks": {"SessionStart": [user_start]}}
        self.settings("codex").write_text(json.dumps(codex_original), encoding="utf-8")
        self.command()
        raw = self.settings("claude").read_bytes()
        self.assertTrue(raw.startswith(b"\xef\xbb\xbf"))
        self.assertNotIn(b"\n", raw.replace(b"\r\n", b""))
        data = json.loads(raw.decode("utf-8-sig"))
        self.assertEqual(list(data), ["model", "permissions", "한글", "hooks"])
        self.assertEqual({k: v for k, v in data.items() if k != "hooks"},
                         {k: v for k, v in original.items() if k != "hooks"})
        self.assertEqual(data["hooks"]["UserPromptSubmit"], [user_prompt])
        self.assertEqual(data["hooks"]["SessionStart"][0], user_start)
        self.assertEqual(len(data["hooks"]["SessionStart"]), 2)
        self.assertEqual(len(data["hooks"]["PreCompact"]), 1)
        self.assertNotIn("PostToolBatch", data["hooks"])
        codex = self.hook_groups("codex")["SessionStart"]
        self.assertEqual(codex[0], user_start)
        self.assertEqual(len(codex), 2)
        self.command("--check")

    def test_no_hooks_install_skips_scripts_and_settings(self):
        self.command("--no-hooks")
        for root in (self.codex, self.claude):
            self.assertFalse((root / "agent-routing/hooks").exists())
        for runtime in ("claude", "codex"):
            self.assertFalse(self.settings(runtime).exists())
            root = self.claude if runtime == "claude" else self.codex
            state = json.loads((root / "agent-routing/installed.json").read_text(encoding="utf-8"))
            self.assertIsNone(state["hooks"])
        self.command("--check", "--no-hooks")
        self.assertIn("Hook(compact-keep)", self.command(expected=1))
        self.assertFalse(self.settings("claude").exists())

    def test_no_hooks_update_removes_installed_hooks(self):
        self.claude.mkdir()
        self.settings("claude").write_text('{"model": "sonnet"}\n', encoding="utf-8")
        self.command()
        self.assertIn("--no-hooks", self.command("--no-hooks", expected=1))
        self.command("--update", "--no-hooks")
        self.assertEqual(json.loads(self.settings("claude").read_text(encoding="utf-8")), {"model": "sonnet"})
        self.assertFalse(self.settings("codex").exists())
        self.assertFalse((self.claude / "agent-routing/hooks/harness.py").exists())
        self.command("--check", "--no-hooks")
        self.command("--check", expected=1)

    def test_v1_state_requires_update_to_add_hooks(self):
        self.command("--no-hooks")
        for root in (self.codex, self.claude):
            path = root / "agent-routing/installed.json"
            state = json.loads(path.read_text(encoding="utf-8"))
            del state["hooks"]
            state["version"] = 1
            path.write_bytes((json.dumps(state, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
        self.command("--check", "--no-hooks")
        before = self.snapshot()
        self.assertIn("Hook(compact-keep)을 새로 설치합니다", self.command(expected=1))
        self.assertEqual(before, self.snapshot())
        self.command("--update")
        self.command("--check")
        self.assertEqual(set(self.hook_groups("claude")), {"PreCompact", "SessionStart"})
        self.assertTrue((self.codex / "agent-routing/hooks/harness.py").exists())

    def test_manual_hook_registration_requires_force(self):
        self.claude.mkdir()
        user = {"hooks": [{"type": "command", "command": "echo mine"}]}
        manual = self.conflict_group()
        original = {"hooks": {"SessionStart": [user, manual]}}
        self.settings("claude").write_text(json.dumps(original), encoding="utf-8")
        before = self.snapshot()
        output = self.command(expected=1)
        self.assertIn("settings.json", output)
        self.assertIn("--update --force", output)
        self.assertEqual(before, self.snapshot())
        self.assertFalse(self.codex.exists())
        self.command("--update", "--dry-run", "--force")
        self.assertEqual(before, self.snapshot())
        self.assertIn("백업 후 교체", self.command("--update", "--force"))
        groups = self.hook_groups("claude")["SessionStart"]
        self.assertEqual(groups[0], user)
        self.assertEqual(len(groups), 2)
        self.assertNotIn(str(EXPERIMENTAL.as_posix()), json.dumps(groups))
        backups = list(self.claude.glob("agent-routing/backups/*/settings.json"))
        self.assertEqual([json.loads(item.read_text(encoding="utf-8")) for item in backups], [original])
        self.command("--check")

    def test_uninstall_removes_hooks_but_keeps_other_settings(self):
        self.claude.mkdir()
        self.settings("claude").write_text('{"model": "sonnet"}\n', encoding="utf-8")
        self.command()
        user = {"hooks": [{"type": "command", "command": "echo mine"}]}
        data = json.loads(self.settings("claude").read_text(encoding="utf-8"))
        data["hooks"]["Stop"] = [user]
        self.settings("claude").write_text(json.dumps(data), encoding="utf-8")
        self.command("--uninstall")
        self.assertEqual(json.loads(self.settings("claude").read_text(encoding="utf-8")),
                         {"model": "sonnet", "hooks": {"Stop": [user]}})
        self.assertFalse(self.settings("codex").exists())
        for root in (self.codex, self.claude):
            self.assertFalse((root / "agent-routing/hooks/harness.py").exists())
            self.assertFalse((root / "agent-routing/hooks/hooks.py").exists())
            self.assertFalse((root / "agent-routing/installed.json").exists())

    def test_uninstall_restores_original_settings_exactly_when_hooks_were_only_addition(self):
        self.claude.mkdir()
        self.settings("claude").write_text('{"model": "sonnet"}\n', encoding="utf-8")
        self.command()
        self.command("--uninstall")
        self.assertEqual(json.loads(self.settings("claude").read_text(encoding="utf-8")), {"model": "sonnet"})

    def test_removal_keeps_manual_hook_registrations_without_force(self):
        manual = self.conflict_group()
        user = {"hooks": [{"type": "command", "command": "echo mine"}]}
        self.command("--no-hooks")
        self.settings("claude").write_text(json.dumps({"hooks": {"SessionStart": [user, manual]}}), encoding="utf-8")
        output = self.command("--uninstall")
        self.assertIn("수동 등록 Hook 항목은 남깁니다", output)
        self.assertEqual(self.hook_groups("claude"), {"SessionStart": [user, manual]})
        self.assertFalse((self.claude / "agent-routing/installed.json").exists())
        self.settings("claude").unlink()
        self.command()
        data = json.loads(self.settings("claude").read_text(encoding="utf-8"))
        data["hooks"]["SessionStart"].append(manual)
        self.settings("claude").write_text(json.dumps(data), encoding="utf-8")
        self.command("--update", "--no-hooks")
        self.assertEqual(self.hook_groups("claude"), {"SessionStart": [manual]})
        self.assertFalse((self.claude / "agent-routing/hooks/harness.py").exists())

    def test_modified_hook_script_requires_force(self):
        self.command()
        script = self.claude / "agent-routing/hooks/hooks.py"
        edited = script.read_bytes() + b"\n# edited\n"
        script.write_bytes(edited)
        self.assertIn("hooks.py", self.command("--update", expected=1))
        self.assertEqual(script.read_bytes(), edited)
        self.assertIn("--uninstall --force", self.command("--uninstall", expected=1))
        self.command("--update", "--force")
        self.assertEqual(script.read_bytes(), (EXPERIMENTAL / "hooks.py").read_bytes())
        self.command("--check")

    def test_invalid_settings_fail_before_writing_either_target(self):
        cases = {
            "not json": b"{broken",
            "not object": b"[]",
            "hooks array": b'{"hooks": []}',
            "event object": b'{"hooks": {"PreCompact": {}}}',
        }
        for name, content in cases.items():
            with self.subTest(case=name):
                shutil.rmtree(self.claude, ignore_errors=True)
                shutil.rmtree(self.codex, ignore_errors=True)
                self.claude.mkdir()
                self.settings("claude").write_bytes(content)
                self.command(expected=1)
                self.assertEqual(self.settings("claude").read_bytes(), content)
                self.assertFalse(self.codex.exists())
                self.assertEqual([p.name for p in self.claude.iterdir()], ["settings.json"])

    def test_check_reports_missing_or_different_hooks(self):
        self.command()
        self.command("--check")
        settings = self.settings("claude")
        original = settings.read_bytes()
        settings.write_text("{}\n", encoding="utf-8")
        self.assertIn("다시 넣습니다", self.command("--check", expected=1) + self.command(expected=1))
        settings.write_bytes(original)
        (self.codex / "agent-routing/hooks/harness.py").unlink()
        self.command("--check", expected=1)
        self.command("--update")
        self.command("--check")

    def test_hook_command_change_requires_update(self):
        self.command()
        path = self.claude / "agent-routing/installed.json"
        state = json.loads(path.read_text(encoding="utf-8"))
        state["hooks"]["command"] = state["hooks"]["command"].replace("python.exe", "other-python")
        path.write_text(json.dumps(state), encoding="utf-8")
        self.assertIn("Python 경로", self.command(expected=1))
        self.command("--update")
        self.command("--check")

    def rewrite_as_two_event_install(self):
        """Turn a fresh install into what an earlier version left: a plain command without the missing-file guard."""
        path = self.claude / "agent-routing/installed.json"
        state = json.loads(path.read_text(encoding="utf-8"))
        data = json.loads(self.settings("claude").read_text(encoding="utf-8"))
        new = state["hooks"]["command"]
        old = new[:new.index(' -c "')] + new[new.index('" ', new.index(' -c "') + 5) + 1:]
        for groups in data["hooks"].values():
            for group in groups:
                for handler in group["hooks"]:
                    if handler["command"] == new:
                        handler["command"] = old
        state["hooks"]["command"] = old
        self.settings("claude").write_text(json.dumps(data), encoding="utf-8")
        path.write_text(json.dumps(state), encoding="utf-8")
        return old

    def rewrite_as_checkpoint_install(self):
        """Turn a fresh install into what the previous version left: a third managed event and its own script."""
        path = self.claude / "agent-routing/installed.json"
        state = json.loads(path.read_text(encoding="utf-8"))
        data = json.loads(self.settings("claude").read_text(encoding="utf-8"))
        managed = data["hooks"]["PreCompact"][-1]
        data["hooks"].setdefault("PostToolBatch", []).append(managed)
        state["hooks"]["events"] = ["PreCompact", "PostToolBatch", "SessionStart"]
        script = b"# previous version\n"
        (self.claude / "agent-routing/hooks/hooks.py").write_bytes(script)
        state["hashes"]["agent-routing/hooks/hooks.py"] = hashlib.sha256(script).hexdigest()
        self.settings("claude").write_text(json.dumps(data), encoding="utf-8")
        path.write_text(json.dumps(state), encoding="utf-8")

    def install_previous_version(self, original):
        shutil.rmtree(self.claude, ignore_errors=True)
        if original is not None:
            self.claude.mkdir()
            self.settings("claude").write_text(json.dumps(original), encoding="utf-8")
        self.command("--target", "claude")
        self.rewrite_as_checkpoint_install()

    def test_update_removes_only_the_managed_post_tool_batch_hook(self):
        user = {"hooks": [{"type": "command", "command": "echo mine"}]}
        for original in (None, {"hooks": {"PostToolBatch": [user]}}):
            with self.subTest(user_hook=original is not None):
                self.install_previous_version(original)
                self.assertIn("harness.py", json.dumps(self.hook_groups("claude")["PostToolBatch"]))
                before = self.snapshot()
                output = self.command("--target", "claude", "--check", expected=1)
                self.assertIn("더는 쓰지 않는 Hook 시점을 지웁니다(PostToolBatch)", output)
                self.command("--target", "claude", "--update", "--dry-run")
                self.assertEqual(before, self.snapshot())
                output = self.command("--target", "claude", "--update")
                self.assertIn("Hook  compact-keep  PreCompact, SessionStart", output)
                groups = self.hook_groups("claude")
                self.assertEqual(groups.get("PostToolBatch"), [user] if original else None)
                self.assertEqual([len(groups[event]) for event in ("PreCompact", "SessionStart")], [1, 1])
                state = json.loads((self.claude / "agent-routing/installed.json").read_text(encoding="utf-8"))
                self.assertEqual(state["hooks"]["events"], ["PreCompact", "SessionStart"])
                self.assertEqual((self.claude / "agent-routing/hooks/hooks.py").read_bytes(),
                                 (EXPERIMENTAL / "hooks.py").read_bytes())
                self.command("--target", "claude", "--check")

    def test_uninstall_removes_every_hook_of_the_previous_version(self):
        user = {"hooks": [{"type": "command", "command": "echo mine"}]}
        for original in (None, {"hooks": {"PostToolBatch": [user]}}):
            with self.subTest(user_hook=original is not None):
                self.install_previous_version(original)
                self.command("--target", "claude", "--uninstall")
                if original is None:  # the installer created settings.json, so it goes too
                    self.assertFalse(self.settings("claude").exists())
                else:
                    self.assertEqual(json.loads(self.settings("claude").read_text(encoding="utf-8")), original)
                self.assertFalse((self.claude / "agent-routing/hooks/hooks.py").exists())
                self.assertFalse((self.claude / "agent-routing/installed.json").exists())

    def test_plain_command_install_is_rewritten_on_update(self):
        self.command("--target", "claude")
        old = self.rewrite_as_two_event_install()
        self.assertNotIn(" -c ", old)
        before = self.snapshot()
        output = self.command("--target", "claude", "--check", expected=1)
        self.assertIn("Hook 명령이 기록과 다릅니다", output)
        self.assertNotIn("없어 다시 넣습니다", output)
        self.assertEqual(before, self.snapshot())
        self.command("--target", "claude", "--update")
        groups = self.hook_groups("claude")
        self.assertEqual([len(groups[event]) for event in ("PreCompact", "SessionStart")], [1, 1])
        self.assertNotIn(old, [handler["command"] for items in groups.values() for item in items
                               for handler in item["hooks"]])
        self.command("--target", "claude", "--check")

    def test_events_known_only_to_the_record_are_removed(self):
        user = {"hooks": [{"type": "command", "command": "echo mine"}]}
        manual = self.conflict_group()
        for action in (("--update",), ("--uninstall",), ("--update", "--no-hooks")):
            with self.subTest(action=action):
                shutil.rmtree(self.claude, ignore_errors=True)
                self.command("--target", "claude")
                path = self.claude / "agent-routing/installed.json"
                state = json.loads(path.read_text(encoding="utf-8"))
                state["hooks"]["events"] += ["Stop", "SubagentStop"]
                path.write_text(json.dumps(state), encoding="utf-8")
                retired = {"hooks": [{"type": "command", "command": state["hooks"]["command"]}]}
                data = json.loads(self.settings("claude").read_text(encoding="utf-8"))
                data["hooks"].update(Stop=[user, retired, manual], SubagentStop=[retired])
                self.settings("claude").write_text(json.dumps(data), encoding="utf-8")
                if action == ("--update",):
                    self.assertIn("지웁니다(Stop, SubagentStop)", self.command("--target", "claude", expected=1))
                output = self.command("--target", "claude", *action)
                self.assertIn("수동 등록 Hook 항목은 남깁니다", output)
                self.assertEqual("대화 압축이 막힐 수 있습니다" in output, action != ("--update",))
                groups = self.hook_groups("claude")
                self.assertEqual(groups["Stop"], [user, manual])
                self.assertNotIn("SubagentStop", groups)
                if action == ("--update",):
                    state = json.loads(path.read_text(encoding="utf-8"))
                    self.assertEqual(state["hooks"]["events"], ["PreCompact", "SessionStart"])
                    self.command("--target", "claude", "--check")
                else:
                    self.assertEqual(set(groups), {"Stop"})

    def test_disable_all_hooks_is_reported(self):
        self.claude.mkdir()
        self.settings("claude").write_text('{"disableAllHooks": true}\n', encoding="utf-8")
        self.assertIn("disableAllHooks", self.command("--target", "claude"))

    def test_uninstall_with_no_hooks_is_an_argument_error(self):
        self.command("--uninstall", "--no-hooks", expected=2)

    def test_partial_write_rolls_back_hook_settings(self):
        installer = runpy.run_path(str(INSTALLER))
        apply_plans = installer["apply_plans"]
        replace_file = installer["replace_file"]
        self.claude.mkdir()
        original = b'{"model": "sonnet"}\n'
        self.settings("claude").write_bytes(original)

        def fail_on_state(root, path, data, mode):
            if root == self.claude and path.name == "installed.json":
                raise OSError("simulated failed replacement")
            replace_file(root, path, data, mode)

        with patch.dict(os.environ, self.env):
            plans = [installer["plan_target"](name, root, DEFAULTS)
                     for name, root in (("codex", self.codex), ("claude", self.claude))]
            self.assertTrue(any(change.path.name == "settings.json" for change in plans[1].changes))
            with (patch.dict(apply_plans.__globals__, {"replace_file": fail_on_state}),
                  redirect_stdout(StringIO())):
                with self.assertRaisesRegex(OSError, "simulated failed replacement"):
                    apply_plans(plans)

        self.assertEqual(self.settings("claude").read_bytes(), original)
        self.assertFalse(self.settings("codex").exists())
        self.assertFalse((self.claude / "agent-routing/hooks/harness.py").exists())
        self.assertFalse((self.codex / "agent-routing/hooks/harness.py").exists())


if __name__ == "__main__":
    unittest.main()
