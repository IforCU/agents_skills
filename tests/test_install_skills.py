import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
INSTALLER = ROOT / "install-skills.ps1"
SHELLS = [name for name in ("pwsh", "powershell") if shutil.which(name)]


def run_shell(shell, args, env):
    return subprocess.run([shell, "-NoProfile", "-NonInteractive", *args], capture_output=True, text=True,
                          encoding="utf-8", errors="replace", env={**os.environ, **env}, timeout=180)


@unittest.skipUnless(SHELLS, "no PowerShell found")
class InstallSkillsSkillListTests(unittest.TestCase):
    """-Skill must accept a comma list however PowerShell hands it over (-File gives one string)."""

    def test_skill_list_forms(self):
        with tempfile.TemporaryDirectory() as tmp:
            def case(shell, name, mode, value):
                dest = Path(tmp) / f"{shell}-{name}"
                env = {"INSTALL_SCRIPT": str(INSTALLER), "INSTALL_DEST": str(dest)}
                if mode == "file":
                    args = ["-File", str(INSTALLER), "-Destination", str(dest), "-Skill", value]
                else:  # a real array inside a PowerShell session
                    args = ["-Command", "& $env:INSTALL_SCRIPT -Destination $env:INSTALL_DEST -Skill " + value]
                proc = run_shell(shell, args, env)
                copied = sorted(p.name for p in dest.iterdir()) if dest.is_dir() else []
                return shell, name, proc, copied

            cases = [("file-list", "file", "curl,jq"), ("file-spaces", "file", " curl , jq "),
                     ("array", "command", "curl,jq"), ("bad-name", "file", "curl,Bad_Name"),
                     ("empty", "file", ""), ("empty-part", "file", "curl,,jq"),
                     ("trailing-comma", "file", "curl,")]
            with ThreadPoolExecutor(max_workers=len(SHELLS) * len(cases)) as pool:
                futures = [pool.submit(case, shell, *c) for shell in SHELLS for c in cases]
                results = {(f.result()[0], f.result()[1]): f.result()[2:] for f in futures}
        for shell in SHELLS:
            for name in ("file-list", "file-spaces", "array"):
                with self.subTest(shell=shell, case=name):
                    proc, copied = results[(shell, name)]
                    self.assertEqual(proc.returncode, 0, proc.stderr)
                    self.assertEqual(copied, ["curl", "jq"])
            for name, message in (("bad-name", "Invalid skill name"), ("empty", "No skills selected."),
                                  ("empty-part", "Empty skill name"), ("trailing-comma", "Empty skill name")):
                with self.subTest(shell=shell, case=name):
                    proc, copied = results[(shell, name)]
                    self.assertEqual(proc.returncode, 1)
                    self.assertIn(message, proc.stderr)
                    self.assertEqual(copied, [])


if __name__ == "__main__":
    unittest.main()
