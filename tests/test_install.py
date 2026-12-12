import hashlib
import base64
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest


LAB = Path(__file__).resolve().parents[1]
ROLES = {"agent-sdlc", "mimar", "developer", "reviewer", "tester", "qa"}
NEW_RESOURCES = (
    "agent-sdlc/assets/quality-profile.md",
    "agent-sdlc/references/shared-tools.md",
    "agent-sdlc/references/model-selection.md",
    "agent-sdlc/references/governance-and-git.md",
    "agent-sdlc/references/memory.md",
    "agent-sdlc/references/delivery-contract.md",
)
LEGACY_RESOURCES = {
    "assets/teslim-kaydi.md": "delivery-record.md",
    "references/docker-yonetimi.md": "docker-management.md",
    "references/git-hijyeni.md": "git-hygiene.md",
    "references/hafiza.md": "memory.md",
    "references/kalite-gecisleri.md": "quality-gates.md",
    "references/kapanis-temizlik.md": "resource-closure.md",
    "references/kaynak-yonetimi.md": "resource-management.md",
    "references/model-secimi.md": "model-selection.md",
    "references/ortak-araclar.md": "shared-tools.md",
    "references/teslim-sozlesmesi.md": "delivery-contract.md",
    "references/yonetisim-ve-git.md": "governance-and-git.md",
}


def snapshot(root):
    result = {}
    for path in root.rglob("*"):
        value = None
        if path.is_symlink():
            value = os.readlink(path)
        elif path.is_file():
            value = (hashlib.sha256(path.read_bytes()).hexdigest(), path.stat().st_mtime_ns)
        result[str(path.relative_to(root))] = value
    return result


class Installation(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name)
        self.project = self.base / "CRM example"
        self.project.mkdir()
        self.home = self.base / "user"
        self.home.mkdir()
        self.neighbor = self.base / "neighbor"
        self.neighbor.mkdir()
        self.source = self.base / "source"
        shutil.copytree(LAB / "agents", self.source / "agents")
        shutil.copytree(LAB / "scripts", self.source / "scripts")
        shutil.copy2(LAB / "install.sh", self.source / "install.sh")

    def install(self, *agents, ok=True):
        args = [self.source / "install.sh", "--project", self.project]
        for agent in agents:
            args.extend(["--agent", agent])
        result = subprocess.run(args, cwd=self.neighbor, capture_output=True, text=True,
                                 env=dict(os.environ, HOME=str(self.home),
                                          ENGINEERING_SKILLS_LAB_HOME=str(self.home / ".engineering-skills-lab")))
        self.assertEqual(result.returncode == 0, ok, result.stderr)
        return result.stderr

    def test_all_portable(self):
        self.install()
        self.source.rename(self.base / "moved")
        guard = self.home / ".engineering-skills-lab/bin/resource-guard"
        doctor = subprocess.check_output([guard, "doctor"], cwd=self.project,
                                         env=dict(os.environ, ENGINEERING_SKILLS_LAB_HOME=str(guard.parents[1])))
        self.assertEqual(json.loads(doctor)["api"], 1)
        for root in [".agents", ".claude"]:
            skills = self.project / root / "skills"
            self.assertEqual({p.name for p in skills.iterdir()}, ROLES)
            self.assertTrue(all((skills / r / "SKILL.md").is_file() for r in ROLES))
            self.assertIn("Current handoff note", (skills / "agent-sdlc/assets/delivery-record.md").read_text())
            for legacy, target in LEGACY_RESOURCES.items():
                forwarder = skills / "agent-sdlc" / legacy
                self.assertIn(f"]({target})", forwarder.read_text())
                self.assertTrue((forwarder.parent / target).is_file())
            for resource in NEW_RESOURCES:
                self.assertEqual((skills / resource).read_bytes(),
                                 (LAB / "agents/skills" / resource).read_bytes())
            self.assertEqual((skills / "qa/SKILL.md").read_bytes(),
                             (LAB / "agents/skills/qa/SKILL.md").read_bytes())
            for role in ROLES:
                entry = skills / role / "SKILL.md"
                for link in re.findall(r"\]\(([^)]+\.md)\)", entry.read_text()):
                    self.assertTrue((entry.parent / link).is_file(), (role, link))
        self.assertEqual({p.stem for p in (self.project / ".opencode/commands").glob("*.md")}, ROLES)
        self.assertFalse((self.project / "docs/quality-profile.md").exists())

    def test_installed_v1_output_failure_does_not_block_other_projects(self):
        self.install()
        guard = self.home / ".engineering-skills-lab/bin/resource-guard"
        script = (
            "import argparse,importlib.util,sys\n"
            "from pathlib import Path\n"
            "s=importlib.util.spec_from_file_location('fixture_guard',str(Path(sys.argv[1]).resolve()));"
            "g=importlib.util.module_from_spec(s);s.loader.exec_module(g)\n"
            "g.preflight=lambda *args,**kw:{'allowed':True}\n"
            "a=argparse.Namespace(command=[sys.executable,'-c','pass'],task='fixture',"
            "scratch=False,volume=[],peak_gib=1,artifact=Path('missing') if sys.argv[2]!='ok' else None,"
            "image=None,fingerprint='a'*64 if sys.argv[2]!='ok' else None,download=False)\n"
            "try:\n"
            " result=g.execute(a,verify_quiescent=lambda record,result:'f'*64);print(result[1])\n"
            "except ValueError as e:\n print(str(e))\n"
        )
        env = dict(os.environ, ENGINEERING_SKILLS_LAB_HOME=str(guard.parents[1]), PYTHONPATH="")
        for project in (self.project, self.neighbor):
            (project / "missing").unlink(missing_ok=True)
        failed = subprocess.run([sys.executable, "-B", "-c", script, str(guard), "bad"],
                                cwd=self.project, env=env, text=True, capture_output=True, check=True)
        self.assertIn("Expected output is missing", failed.stdout)
        (self.project / "missing").write_text("unchanged")
        unchanged = subprocess.run([sys.executable, "-B", "-c", script, str(guard), "unchanged"],
                                   cwd=self.project, env=env, text=True, capture_output=True, check=True)
        self.assertIn("Output did not change", unchanged.stdout)
        after = subprocess.run([sys.executable, "-B", "-c", script, str(guard), "ok"],
                               cwd=self.neighbor, env=env, text=True, capture_output=True, check=True)
        self.assertEqual(after.stdout.strip(), "0")
        records = [json.loads(p.read_text()) for p in (guard.parents[1] / "state").glob("run-*.json")]
        self.assertEqual(sorted(record["status"] for record in records), ["FAIL", "FAIL", "PASS"])

    def test_installed_standalone_v1_validates_transition_journals(self):
        self.install()
        guard = self.home / ".engineering-skills-lab/bin/resource-guard"
        state = guard.parents[1] / "state"
        state.mkdir(mode=0o700)
        identifier = "a" * 32
        journal = state / ("transition-" + identifier + ".json")
        env = dict(os.environ, ENGINEERING_SKILLS_LAB_HOME=str(guard.parents[1]), PYTHONPATH="")
        command = [str(guard), "resource", "create", "--task", "fixture", "--kind", "temporary",
                   "--identity", "synthetic"]
        closed = {"version": 1, "id": identifier, "status": "ROLLED_BACK",
                  "scope": "b" * 64, "authority": "c" * 64, "rollback_authority": "d" * 64}
        journal.write_text(json.dumps(closed))
        result = subprocess.run(command, cwd=self.neighbor, env=env, text=True, capture_output=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["status"], "ACTIVE")
        for data in (json.dumps({**closed, "status": "PREPARED"}), "{"):
            journal.write_text(data)
            denied = subprocess.run(command, cwd=self.neighbor, env=env, text=True, capture_output=True)
            self.assertNotEqual(denied.returncode, 0)
            self.assertNotIn("ModuleNotFoundError", denied.stderr)
            self.assertEqual(journal.read_text(), data)

    def test_baseline_install_upgrade_preserves_and_reconciles_legacy_output_hold(self):
        baseline = "55657bd66e81181735733943fc7e7e8a4a774d7d"
        history = Path(os.environ.get("F001_BASELINE_REPO", LAB))
        for relative in ("install.sh", "scripts/install.py", "scripts/resource_guard.py"):
            content = subprocess.check_output(["git", "show", baseline + ":" + relative], cwd=history)
            (self.source / relative).write_bytes(content)
        self.install()
        guard = self.home / ".engineering-skills-lab/bin/resource-guard"
        artifact = self.project / "app"
        artifact.write_text("unchanged")
        run = (
            "import argparse,importlib.util,sys\nfrom pathlib import Path\n"
            "s=importlib.util.spec_from_file_location('fixture_guard',str(Path(sys.argv[1]).resolve()));"
            "g=importlib.util.module_from_spec(s);s.loader.exec_module(g)\n"
            "g.preflight=lambda *args,**kw:{'allowed':True}\n"
            "a=argparse.Namespace(command=[sys.executable,'-c','pass'],task='fixture',"
            "scratch=False,volume=[],peak_gib=1,artifact=Path('app') if sys.argv[2]=='old' else None,"
            "image=None,fingerprint='a'*64 if sys.argv[2]=='old' else None,download=False)\n"
            "try:\n"
            " result=g.execute(a) if sys.argv[2]=='old' else g.execute(a,verify_quiescent=lambda *x:'f'*64,"
            "verify_legacy_release=(lambda *x:True) if sys.argv[2]=='verified' else None);"
            "print(result[1])\n"
            "except ValueError as e: print(str(e))\n"
        )
        env = dict(os.environ, ENGINEERING_SKILLS_LAB_HOME=str(guard.parents[1]), PYTHONPATH="")
        before_upgrade = subprocess.run([sys.executable, "-B", "-c", run, str(guard), "old"],
                                        cwd=self.project, env=env, text=True, capture_output=True, check=True)
        self.assertIn("Output did not change", before_upgrade.stdout)
        state = guard.parents[1] / "state"
        original_path = next(state.glob("run-*.json"))
        original = original_path.read_bytes()
        record = json.loads(original)
        self.assertEqual((record["status"], record["unverified"]), ("UNKNOWN", True))
        for relative in ("install.sh", "scripts/install.py", "scripts/resource_guard.py"):
            shutil.copy2(LAB / relative, self.source / relative)
        self.install()
        blocked = subprocess.run([sys.executable, "-B", "-c", run, str(guard), "new"],
                                 cwd=self.neighbor, env=env, text=True, capture_output=True, check=True)
        self.assertIn("reconciliation", blocked.stdout)
        status = subprocess.run([str(guard), "legacy-output-status", "--run", record["run"]],
                                cwd=self.neighbor, env=env, text=True, capture_output=True, check=True)
        self.assertEqual(json.loads(status.stdout)["status"], "BLOCKED")
        reconcile = (
            "import importlib.util,sys\nfrom pathlib import Path\n"
            "s=importlib.util.spec_from_file_location('fixture_guard',str(Path(sys.argv[1]).resolve()));"
            "g=importlib.util.module_from_spec(s);s.loader.exec_module(g)\n"
            "print(g.reconcile_legacy_output(sys.argv[2],lambda record,digest,binding:'f'*64))\n"
        )
        command = [sys.executable, "-B", "-c", reconcile, str(guard), record["run"]]
        for _ in range(2):
            result = subprocess.run(command, cwd=self.neighbor, env=env, text=True, capture_output=True, check=True)
            self.assertEqual(result.stdout.strip(), "RECONCILED")
        self.assertEqual(original_path.read_bytes(), original)
        blocked = subprocess.run([sys.executable, "-B", "-c", run, str(guard), "new"],
                                 cwd=self.neighbor, env=env, text=True, capture_output=True, check=True)
        self.assertIn("reconciliation", blocked.stdout)
        after = subprocess.run([sys.executable, "-B", "-c", run, str(guard), "verified"],
                               cwd=self.neighbor, env=env, text=True, capture_output=True, check=True)
        self.assertEqual(after.stdout.strip(), "0")

    def test_codex_only_and_update(self):
        self.install("codex")
        first = snapshot(self.project)
        self.install("codex")
        self.assertEqual(first, snapshot(self.project))
        self.assertFalse((self.project / ".opencode").exists())
        self.assertFalse((self.project / ".claude").exists())
        src = self.source / "agents/skills/tester/SKILL.md"
        src.write_text(src.read_text() + "\nUpdated role.\n")
        self.install("codex")
        self.assertEqual((self.project / ".agents/skills/tester/SKILL.md").read_bytes(), src.read_bytes())
        guard = self.home / ".engineering-skills-lab/bin/resource-guard"
        self.assertTrue(guard.is_file())
        self.assertEqual(len(list(guard.resolve().parent.glob("*.py"))), 1)
        self.assertEqual(snapshot(self.neighbor), {})

    def test_renamed_resource_upgrades_an_unchanged_legacy_file(self):
        resources = self.source / "agents/skills/agent-sdlc/references"
        current = resources / "model-selection.md"
        legacy = resources / "model-secimi.md"
        forwarder = legacy.read_bytes()
        legacy.unlink()
        current.rename(legacy)
        self.install("codex")
        installed = self.project / ".agents/skills/agent-sdlc/references"
        self.assertTrue((installed / legacy.name).is_file())
        legacy.rename(current)
        legacy.write_bytes(forwarder)
        self.install("codex")
        self.assertEqual((installed / legacy.name).read_bytes(), forwarder)
        self.assertIn("](model-selection.md)", (installed / legacy.name).read_text())
        self.assertEqual((installed / current.name).read_bytes(), current.read_bytes())

    def test_renamed_resource_preserves_an_edited_legacy_file(self):
        resources = self.source / "agents/skills/agent-sdlc/references"
        current = resources / "model-selection.md"
        legacy = resources / "model-secimi.md"
        forwarder = legacy.read_bytes()
        legacy.unlink()
        current.rename(legacy)
        self.install("codex")
        installed = self.project / ".agents/skills/agent-sdlc/references"
        (installed / legacy.name).write_text("User changes")
        legacy.rename(current)
        legacy.write_bytes(forwarder)
        before = snapshot(self.project)
        self.assertIn(legacy.name, self.install("codex", ok=False))
        self.assertEqual(snapshot(self.project), before)

    def test_missing_source_and_invalid_lab_roots_leave_project_untouched(self):
        (self.source / "agents/skills/qa/SKILL.md").unlink()
        before = snapshot(self.project)
        self.assertIn("Missing source:", self.install("codex", ok=False))
        self.assertEqual(snapshot(self.project), before)
        shutil.copy2(LAB / "agents/skills/qa/SKILL.md", self.source / "agents/skills/qa/SKILL.md")
        env = dict(os.environ, HOME=str(self.home), ENGINEERING_SKILLS_LAB_HOME=str(self.project / "lab"))
        result = subprocess.run([self.source / "install.sh", "--project", self.project],
                                capture_output=True, text=True, env=env)
        self.assertIn("Lab root must be an absolute path outside the project", result.stderr)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(snapshot(self.project), before)
        unsafe = self.home / "unsafe"
        unsafe.mkdir(mode=0o777)
        unsafe.chmod(0o777)
        env["ENGINEERING_SKILLS_LAB_HOME"] = str(unsafe)
        result = subprocess.run([self.source / "install.sh", "--project", self.project],
                                capture_output=True, text=True, env=env)
        self.assertIn("Unsafe Lab directory", result.stderr)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(snapshot(self.project), before)

    def test_guard_entry_and_runtime_conflicts_preserve_existing_files(self):
        home = self.home / ".engineering-skills-lab"
        entry = home / "bin/resource-guard"
        entry.parent.mkdir(parents=True)
        entry.write_text("user executable")
        before = snapshot(self.project)
        self.assertIn("Installation conflict", self.install("codex", ok=False))
        self.assertEqual(entry.read_text(), "user executable")
        self.assertEqual(snapshot(self.project), before)
        entry.unlink()
        data = (self.source / "scripts/resource_guard.py").read_bytes()
        target = home / "runtime" / ("v1-" + hashlib.sha256(data).hexdigest() + ".py")
        target.write_text("user runtime")
        self.assertIn("Installation conflict", self.install("codex", ok=False))
        self.assertEqual(target.read_text(), "user runtime")
        self.assertEqual(snapshot(self.project), before)

    def test_tracked_managed_file_blocks_upgrade_without_changes(self):
        self.install("codex")
        subprocess.run(["git", "init", "-q"], cwd=self.project, check=True)
        subprocess.run(["git", "add", "-f", ".agents/skills/qa/SKILL.md"],
                       cwd=self.project, check=True)
        before = snapshot(self.project)
        self.assertIn("tracked by Git", self.install("codex", ok=False))
        self.assertEqual(snapshot(self.project), before)

    def test_invalid_journal_entries_do_not_write_project_files(self):
        record = self.project / ".engineering-skills-lab.json"
        key = ".agents/skills/qa/SKILL.md"
        cases = [
            ("../outside", [None, "eA=="], {}, "Invalid installation path"),
            (key, [], {}, "Invalid installation operation"),
            (key, ["not-recorded", "eA=="], {}, "Invalid previous file digest"),
            (key, [None, 5], {}, "Invalid installation content"),
        ]
        for path, operation, files, message in cases:
            with self.subTest(message=message):
                record.write_text(json.dumps({"version": 2, "files": files, "pending": {path: operation}}))
                before = snapshot(self.project)
                self.assertIn(message, self.install("codex", ok=False))
                self.assertEqual(snapshot(self.project), before)
        record.write_text('{"version": 3, "files": {}}')
        before = snapshot(self.project)
        self.assertIn("Invalid installation record", self.install("codex", ok=False))
        self.assertEqual(snapshot(self.project), before)
        record.write_text('{"version": 1, "files": []}')
        before = snapshot(self.project)
        self.assertIn("Invalid installation record", self.install("codex", ok=False))
        self.assertEqual(snapshot(self.project), before)

    def test_interrupted_install_recovers_and_conflicting_edits_are_preserved(self):
        self.install("codex")
        record = self.project / ".engineering-skills-lab.json"
        state = json.loads(record.read_text())
        key = ".agents/skills/qa/SKILL.md"
        original = (self.project / key).read_bytes()
        state.update(version=2, pending={key: [state["files"][key], base64.b64encode(original).decode()]})
        record.write_text(json.dumps(state))
        env = dict(os.environ, HOME=str(self.home), ENGINEERING_SKILLS_LAB_HOME=str(self.home / ".engineering-skills-lab"))
        result = subprocess.run([self.source / "install.sh", "--project", self.project, "--agent", "codex"],
                                capture_output=True, text=True, env=env)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Interrupted installation completed", result.stdout)
        self.assertEqual((self.project / key).read_bytes(), original)
        record.write_text(json.dumps(state))
        (self.project / key).write_text("user edit")
        before = snapshot(self.project)
        self.assertIn("Installation conflict", self.install("codex", ok=False))
        self.assertEqual(snapshot(self.project), before)

    def test_select_multiple(self):
        self.install("claude-code", "opencode")
        self.assertTrue((self.project / ".claude/skills/mimar/SKILL.md").exists())
        self.assertTrue((self.project / ".opencode/commands/mimar.md").exists())
        self.assertTrue((self.project / ".claude/skills/qa/SKILL.md").exists())
        self.assertTrue((self.project / ".agents/skills/qa/SKILL.md").exists())
        self.assertTrue((self.project / ".opencode/commands/qa.md").exists())

    def test_local_tool_files_stay_out_of_git(self):
        subprocess.run(["git", "init", "-q"], cwd=self.project, check=True)
        ignore = self.project / ".gitignore"
        previous = b"custom.tmp\r\n!shared.txt"
        ignore.write_bytes(previous)
        self.install("codex")
        result = ignore.read_bytes()
        self.assertTrue(result.startswith(previous + b"\r\n"))
        self.assertNotIn(b"\n", result.replace(b"\r\n", b""))
        for relative in (".rk/cache/index", ".rtk/data", ".engineering-skills-lab/log",
                         ".serena/cache/index", ".beads/embeddeddolt/data",
                         ".beads.gate.lock", ".codex/config.toml", ".opencode/cache/index",
                         ".claude/settings.local.json", ".agents/local/cache", "docs/tasks.md", "custom.tmp"):
            path = self.project / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.touch()
        subprocess.run(["git", "add", "."], cwd=self.project, check=True)
        tracked = subprocess.check_output(["git", "ls-files"], cwd=self.project, text=True).splitlines()
        self.assertIn("docs/tasks.md", tracked)
        self.assertIn(".gitignore", tracked)
        local_paths = (".rk/", ".rtk/", ".engineering-skills-lab/", ".beads", ".serena/", ".agents/", ".codex/",
                       ".opencode/", ".claude/", ".engineering-skills-lab.json")
        self.assertFalse(any(p.startswith(local_paths) or p == "custom.tmp" for p in tracked))
        self.install("codex")
        self.assertEqual(result, ignore.read_bytes())

    def test_shared_rules_not_hidden(self):
        subprocess.run(["git", "init", "-q"], cwd=self.project, check=True)
        ignore = self.project / ".gitignore"
        ignore.write_text("/.serena/\n!/.serena/\n")
        shared = self.project / ".claude/team.md"
        shared.parent.mkdir()
        shared.write_text("team")
        subprocess.run(["git", "add", ".claude/team.md"], cwd=self.project, check=True)
        warning = self.install("claude-code")
        self.assertIn(".serena", warning)
        self.assertIn(".claude", warning)
        self.assertNotIn("/.claude/", ignore.read_text().splitlines())
        self.assertEqual(ignore.read_text().count("/.serena/"), 2)
        subprocess.run(["git", "check-ignore", "-q", ".claude/skills/qa/SKILL.md"],
                       cwd=self.project, check=True)

    def test_explicit_shared_role_blocks_install_before_writes(self):
        (self.project / ".gitignore").write_text("!/.agents/skills/**\n")
        before = snapshot(self.project)
        self.assertIn("ignore exception", self.install("codex", ok=False))
        self.assertEqual(snapshot(self.project), before)

    def test_guard_upgrade_keeps_old_version_and_protects_edited_runtime(self):
        self.install("codex")
        guard = self.home / ".engineering-skills-lab/bin/resource-guard"
        previous = guard.resolve()
        helper = self.source / "scripts/resource_guard.py"
        helper.write_text(helper.read_text() + "\n# revision\n")
        self.install("codex")
        self.assertNotEqual(guard.resolve(), previous)
        self.assertTrue(previous.is_file())
        guard.write_text("local changes")
        self.install("codex", ok=False)
        self.assertEqual(guard.read_text(), "local changes")

    def test_gitignore_symlink_blocks_install(self):
        other = self.neighbor / "ignore"
        other.write_text("existing rules")
        (self.project / ".gitignore").symlink_to(other)
        before = snapshot(self.project)
        self.assertIn(".gitignore", self.install(ok=False))
        self.assertEqual(before, snapshot(self.project))
        self.assertEqual(other.read_text(), "existing rules")

    def test_upgrade_five_roles_preserves_project_profile(self):
        # Simulate the previous five-role package and installation record.
        installer = self.source / "scripts/install.py"
        updated_installer = installer.read_text()
        installer.write_text(updated_installer.replace(', "qa")', ')'))
        skills = self.source / "agents/skills"
        shutil.rmtree(skills / "qa")
        for relative in NEW_RESOURCES:
            (skills / relative).unlink()
        existing_role = skills / "tester/SKILL.md"
        existing_role.write_text("Previous managed Tester")
        self.install()
        self.assertFalse((self.project / ".agents/skills/qa").exists())
        profile = self.project / "docs/quality-profile.md"
        profile.parent.mkdir()
        profile.write_text("Project-owned quality profile")
        installer.write_text(updated_installer)
        shutil.copytree(LAB / "agents/skills/qa", skills / "qa")
        for relative in NEW_RESOURCES:
            shutil.copy2(LAB / "agents/skills" / relative, skills / relative)
        shutil.copy2(LAB / "agents/skills/tester/SKILL.md", existing_role)
        self.install()
        self.assertEqual(profile.read_text(), "Project-owned quality profile")
        record = json.loads((self.project / ".engineering-skills-lab.json").read_text())["files"]
        for root in (".agents", ".claude"):
            for relative in ("qa/SKILL.md", *NEW_RESOURCES, "tester/SKILL.md"):
                target = Path(root, "skills", relative)
                data = (self.project / target).read_bytes()
                self.assertEqual(data, (LAB / "agents/skills" / relative).read_bytes())
                self.assertEqual(record[str(target)], hashlib.sha256(data).hexdigest())
        qa_command = self.project / ".opencode/commands/qa.md"
        self.assertIn("`qa`", qa_command.read_text())
        self.assertEqual(record[".opencode/commands/qa.md"],
                         hashlib.sha256(qa_command.read_bytes()).hexdigest())
        before = snapshot(self.project)
        self.install()
        self.assertEqual(before, snapshot(self.project))

    def test_unmanaged_qa_blocks_every_write(self):
        path = self.project / ".agents/skills/qa/SKILL.md"
        path.parent.mkdir(parents=True)
        path.write_text("Existing independent QA")
        before = snapshot(self.project)
        self.assertIn(".agents/skills/qa", self.install("codex", ok=False))
        self.assertEqual(before, snapshot(self.project))

    def test_edited_role_blocks_every_write(self):
        self.install("codex")
        file = self.project / ".agents/skills/tester/SKILL.md"
        file.write_text("Manually edited")
        before = snapshot(self.project)
        self.assertIn(str(file.relative_to(self.project)), self.install(ok=False))
        self.assertEqual(before, snapshot(self.project))

    def test_unmanaged_command_and_skill(self):
        for name in [".opencode/commands/tester.md", ".claude/skills/mimar/custom.md"]:
            path = self.project / name
            path.parent.mkdir(parents=True)
            path.write_text("Already exists")
        before = snapshot(self.project)
        error = self.install(ok=False)
        self.assertIn(".opencode/commands/tester.md", error)
        self.assertIn(".claude/skills/mimar", error)
        self.assertEqual(before, snapshot(self.project))

    def test_external_symlink_blocks_every_write(self):
        (self.project / ".opencode").symlink_to(self.neighbor, target_is_directory=True)
        before = snapshot(self.project)
        self.assertIn(".opencode", self.install(ok=False))
        self.assertEqual(before, snapshot(self.project))
        self.assertEqual(snapshot(self.neighbor), {})
