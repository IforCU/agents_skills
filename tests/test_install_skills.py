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
WINDOWS = os.name == "nt"


def find_bash():
    """On Windows a bare "bash" may be the WSL launcher, so take the one next to Git."""
    if not WINDOWS:
        return shutil.which("bash")
    git = shutil.which("git")
    candidates = (folder / "bin" / "bash.exe" for folder in Path(git).parents) if git else ()
    return next((str(path) for path in candidates if path.is_file()), None)


BASH = find_bash()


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


def snapshot(folder):
    """Every path below folder with its bytes, or None for a folder."""
    return {path.relative_to(folder).as_posix(): None if path.is_dir() else path.read_bytes()
            for path in folder.rglob("*")}


def write_tree(folder, files):
    for name, data in files.items():
        path = folder / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)


def link_folder(link, target):
    if WINDOWS:  # a junction needs no administrator rights
        import _winapi
        _winapi.CreateJunction(str(target), str(link))
    else:
        link.symlink_to(target, target_is_directory=True)


def actions(lines):
    """{'alpha': 'Copied'} from 'Copied: <path>/alpha'."""
    return {line.replace("\\", "/").rsplit("/", 1)[-1]: line.split(":", 1)[0] for line in lines}


@unittest.skipUnless(BASH or SHELLS, "no Bash or PowerShell found")
class InstallSkillsCopyTests(unittest.TestCase):
    """Both installers must copy, skip, stop, and replace in the same way.

    An update deletes folders, so every case runs copies of the installers in a small temporary repository.
    """

    SKILLS = {
        "alpha/SKILL.md": b"---\nname: alpha\n---\nfirst\n",
        "alpha/references/긴 이름.md": "한국어\r\n".encode("utf-8"),
        "beta/SKILL.md": b"---\nname: beta\n---\n",
        "beta/scripts/run.py": b"print('beta')\n",
        "gamma/SKILL.md": b"---\nname: gamma\n---\n",
    }

    def each_installer(self, scenario):
        """Run scenario(run, repo, base) for every installer at once, each in its own folder."""
        shells = ([("bash", BASH)] if BASH else []) + [(name, name) for name in SHELLS]
        with tempfile.TemporaryDirectory(prefix="install-skills-test-") as tmp, \
                ThreadPoolExecutor(max_workers=len(shells)) as pool:
            futures = {name: pool.submit(self.run_scenario, scenario, name, command, Path(tmp).resolve() / name)
                       for name, command in shells}
            for name, future in futures.items():
                with self.subTest(installer=name):
                    future.result()

    def run_scenario(self, scenario, name, command, base):
        repo = base / "repo"
        write_tree(repo / "skills", self.SKILLS)
        for script in ("install-skills.sh", "install-skills.ps1"):
            shutil.copyfile(ROOT / script, repo / script)
        source = snapshot(repo / "skills")

        def run(destination, *skills, update=False, dry_run=False, root=repo):
            if name == "bash":
                args = [command, (root / "install-skills.sh").as_posix(), "--destination", str(destination)]
                for skill in skills:
                    args += ["--skill", skill]
                args += ["--update"] * update + ["--dry-run"] * dry_run
            else:
                args = [command, "-NoProfile", "-NonInteractive"]
                args += ["-ExecutionPolicy", "Bypass"] if WINDOWS else []
                args += ["-File", str(root / "install-skills.ps1"), "-Destination", str(destination)]
                args += ["-Skill", ",".join(skills)] if skills else []
                args += ["-Update"] * update + ["-DryRun"] * dry_run
            proc = subprocess.run(args, capture_output=True, text=True, encoding="utf-8", errors="replace",
                                  cwd=base, timeout=180)
            return proc.returncode, actions(proc.stdout.splitlines()), proc.stderr

        scenario(run, repo, base)
        self.assertEqual(snapshot(repo / "skills"), source, "the source skills changed")

    def test_preview_copy_and_repeat(self):
        def scenario(run, repo, base):
            dest = base / "한글 folder" / "skills"
            code, done, err = run(dest, dry_run=True)
            self.assertEqual((code, done), (0, dict.fromkeys(("alpha", "beta", "gamma"), "Would copy")), err)
            self.assertFalse(dest.parent.exists(), "a preview must not create folders")

            code, done, err = run(dest, "beta")
            self.assertEqual((code, done), (0, {"beta": "Copied"}), err)
            self.assertEqual([path.name for path in dest.iterdir()], ["beta"])

            code, done, err = run(dest)
            self.assertEqual((code, done),
                             (0, {"alpha": "Copied", "beta": "Skip (identical)", "gamma": "Copied"}), err)
            self.assertEqual(snapshot(dest), snapshot(repo / "skills"))

            code, done, err = run(dest, update=True)
            self.assertEqual((code, done), (0, dict.fromkeys(("alpha", "beta", "gamma"), "Skip (identical)")), err)
        self.each_installer(scenario)

    def test_conflict_stops_everything_and_update_replaces(self):
        def scenario(run, repo, base):
            dest = base / "dest"
            self.assertEqual(run(dest, "alpha", "beta")[0], 0)
            own = {"my-own/SKILL.md": b"not from this repository\n"}
            write_tree(dest, {"alpha/SKILL.md": b"edited\n", "beta/extra.txt": b"added\n", **own})
            before = snapshot(dest)

            code, done, err = run(dest)
            self.assertEqual((code, done), (1, {}))
            self.assertEqual(err.count("Existing destination differs"), 2, err)
            self.assertEqual(snapshot(dest), before, "a conflict must leave every folder as it was")

            code, done, err = run(dest, update=True, dry_run=True)
            self.assertEqual((code, done),
                             (0, {"alpha": "Would update", "beta": "Would update", "gamma": "Would copy"}), err)
            self.assertEqual(snapshot(dest), before, "a preview must not change folders")

            code, done, err = run(dest, update=True)
            self.assertEqual((code, done), (0, {"alpha": "Updated", "beta": "Updated", "gamma": "Copied"}), err)
            self.assertEqual(snapshot(dest), {**snapshot(repo / "skills"), "my-own": None, **own})
        self.each_installer(scenario)

    def test_update_never_replaces_a_link_or_a_file(self):
        def scenario(run, repo, base):
            dest, outside = base / "dest", base / "outside"
            write_tree(outside, {"SKILL.md": b"someone else's folder\n"})
            write_tree(dest, {"beta": b"a file\n", "gamma/SKILL.md": b"edited\n"})
            link_folder(dest / "alpha", outside)

            code, done, err = run(dest, update=True)
            self.assertEqual((code, done), (1, {}))
            self.assertEqual(err.count("Not a plain skill folder"), 2, err)
            self.assertEqual(snapshot(outside), {"SKILL.md": b"someone else's folder\n"})
            self.assertEqual((dest / "alpha" / "SKILL.md").read_bytes(), b"someone else's folder\n")
            self.assertEqual((dest / "beta").read_bytes(), b"a file\n")
            self.assertEqual((dest / "gamma" / "SKILL.md").read_bytes(), b"edited\n")

            link_folder(dest / "gamma" / "linked", outside)  # a link inside the folder counts too
            code, done, err = run(dest, "gamma", update=True)
            self.assertEqual((code, done), (1, {}))
            self.assertRegex(" ".join(err.split()), "Not a plain skill folder|Links are not supported in skill folders")
            self.assertEqual((dest / "gamma" / "linked" / "SKILL.md").read_bytes(), b"someone else's folder\n")
        self.each_installer(scenario)

    def test_the_repository_itself_is_never_a_target(self):
        def scenario(run, repo, base):
            # A clone in a folder named like a skill: updating "alpha" would delete the clone.
            clone = base / "host" / "alpha"
            shutil.copytree(repo, clone)
            before = snapshot(clone)
            for dest, message in ((clone.parent, "contains this repository"),
                                  (clone / "skills", "outside the source skills directory"),
                                  (clone / "skills" / "new", "outside the source skills directory")):
                code, done, err = run(dest, "alpha", update=True, root=clone)
                self.assertEqual((code, done), (1, {}))
                self.assertIn(message, " ".join(err.split()))
                self.assertEqual(snapshot(clone), before)
        self.each_installer(scenario)

    @unittest.skipUnless(WINDOWS, "only Windows refuses to move a folder that has an open file")
    def test_a_folder_in_use_keeps_its_old_version(self):
        def scenario(run, repo, base):
            dest = base / "dest"
            write_tree(dest, {"alpha/SKILL.md": b"old version\n"})
            before = snapshot(dest)
            with (dest / "alpha" / "SKILL.md").open("rb"):
                code, done, err = run(dest, "alpha", update=True)
            self.assertEqual((code, done), (1, {}))
            self.assertIn("The old version was left in place", " ".join(err.split()))
            self.assertEqual(snapshot(dest), before)
        self.each_installer(scenario)


if __name__ == "__main__":
    unittest.main()
