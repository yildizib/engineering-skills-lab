import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

from scripts import resource_guard as guard


class Resources(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()
        self.home = self.root / "lab"
        self.project = self.root / "project"
        self.project.mkdir()
        self.addCleanup(os.chdir, Path.cwd())
        os.chdir(self.project)
        for replacement in (
            patch.object(guard, "HOME", self.home),
            patch.object(guard, "STATE", self.home / "state"),
            patch.object(tempfile, "tempdir", str(self.root)),
            patch.dict(os.environ, ENGINEERING_SKILLS_LAB_HOME=str(self.home)),
        ):
            replacement.start()
            self.addCleanup(replacement.stop)
        self.capacity = patch.object(shutil, "disk_usage")
        self.usage = self.capacity.start()
        self.addCleanup(self.capacity.stop)
        self.disk(100)

    def disk(self, free):
        self.usage.return_value = argparse.Namespace(total=400 * guard.GIB, free=free * guard.GIB)

    def tree_identity(self):
        result = {}
        for base, directories, files in os.walk(self.root, followlinks=False):
            for name in (*directories, *files):
                path = Path(base) / name
                info = path.lstat()
                result[str(path.relative_to(self.root))] = (
                    info.st_dev, info.st_ino, info.st_mode, info.st_nlink, info.st_size,
                    info.st_mtime_ns, info.st_ctime_ns,
                    path.read_bytes() if path.is_file() and not path.is_symlink() else None)
        return result

    def run_job(self, code, **options):
        args = dict(command=[sys.executable, "-c", code], task="F-02/T1", scratch=False,
                    volume=[], peak_gib=2, artifact=None, image=None, fingerprint=None, download=False)
        return guard.execute(argparse.Namespace(**{**args, **options}),
                             verify_quiescent=lambda record, result: "b" * 64,
                             verify_legacy_release=lambda *args: True)

    def test_capacity_guards_before_execution_and_deduplicates_volumes(self):
        self.disk(21)
        result, code = self.run_job("open('executed', 'w')")
        self.assertEqual(code, 2)
        self.assertFalse(Path("executed").exists())
        self.assertEqual(len(result["volumes"]), 1)
        self.disk(24)
        self.assertTrue(guard.preflight(2, [self.root])["allowed"])
        self.assertFalse(guard.preflight(2, [], download=True)["allowed"])
        self.disk(9)
        self.assertFalse(guard.preflight(0, [])["allowed"])

    def test_invalid_limits_and_negative_peak(self):
        config = self.home / "config"
        config.mkdir(parents=True)
        (config / "resources.json").write_text('{"min_free_percent":-1}')
        with self.assertRaises(ValueError):
            guard.preflight(1, [])
        with self.assertRaises(ValueError):
            self.run_job("pass", peak_gib=-1)

    def test_other_session_cannot_start_until_owner_exits(self):
        script = ("import argparse,importlib.util,sys\n"
                  "s=importlib.util.spec_from_file_location('g',sys.argv[1]);"
                  "g=importlib.util.module_from_spec(s);s.loader.exec_module(g)\n"
                  "a=argparse.Namespace(command=[sys.executable,'-c',\"open('executed','w')\"],"
                  "task='other',peak_gib=1,artifact=None,image=None,fingerprint=None,"
                  "volume=[],download=False,scratch=False)\n"
                  "g.execute(a,verify_quiescent=lambda *args:'b'*64)\n")
        command = [sys.executable, "-B", "-c", script, guard.__file__]
        with guard.reservation():
            result = subprocess.run(command, capture_output=True, text=True)
            self.assertIn("active", result.stderr)
            self.assertFalse(Path("executed").exists())
        self.assertEqual(self.run_job("pass")[1], 0)

    def test_reuse_requires_matching_inputs_and_checksum(self):
        options = dict(artifact=Path("app"), fingerprint="a" * 64)
        build = "open('app','w').write('image')"
        self.assertEqual(self.run_job(build, **options)[1], 0)
        self.assertTrue(self.run_job("raise Exception()", **options)[0]["reused"])
        Path("app").write_text("corrupt")
        self.assertEqual(self.run_job(build, **options)[1], 0)
        self.assertEqual(Path("app").read_text(), "image")
        options["fingerprint"] = "b" * 64
        with self.assertRaises(ValueError):
            self.run_job("pass", **options)
        self.assertEqual(self.run_job("exit(7)", **options)[1], 7)

    def test_nonzero_exit_is_reported(self):
        self.assertEqual(self.run_job("exit(7)")[1], 7)

    def test_cleanup_protects_data_and_other_projects(self):
        result, _ = self.run_job("import os; open(os.environ['TMPDIR']+'/.env','w')", scratch=True)
        scratch = Path(result["scratch"])
        run_id = result["run"]
        cleanup = lambda apply: guard.cleanup(run_id, apply, verify_legacy_release=lambda *args: True)
        self.assertEqual(cleanup(True)["status"], "CLEANUP_PENDING")
        self.assertTrue((scratch / ".env").exists())
        (scratch / ".env").unlink()
        os.chdir(self.root)
        with self.assertRaises(ValueError):
            cleanup(True)
        os.chdir(self.project)
        before = self.tree_identity()
        self.assertEqual(cleanup(False)["status"], "WOULD_REMOVE")
        self.assertEqual(self.tree_identity(), before)
        self.assertTrue(scratch.exists())
        self.assertEqual(cleanup(True)["status"], "CLEANED")
        self.assertFalse(scratch.exists())
        self.assertEqual(cleanup(True)["status"], "CLEANED")

    def test_cleanup_preserves_reconciled_record_and_digest_bound_admission(self):
        result, _ = self.run_job("pass", scratch=True)
        path = guard.STATE / ("run-" + result["run"] + ".json")
        original = path.read_bytes()
        digest = hashlib.sha256(original).hexdigest()
        self.assertEqual(guard.reconcile_legacy_output(result["run"], lambda *args: "c" * 64),
                         "RECONCILED")
        def verify(record, candidate_digest, reference, binding):
            return (record["run"] == result["run"] and candidate_digest == digest
                    and reference == "c" * 64)
        self.assertEqual(guard.cleanup(result["run"], True, verify)["status"], "CLEANED")
        self.assertEqual(path.read_bytes(), original)
        self.assertEqual(guard.cleanup(result["run"], True, verify)["status"], "CLEANED")
        self.assertEqual(path.read_bytes(), original)
        Path(result["scratch"]).mkdir()
        with self.assertRaisesRegex(ValueError, "conflicts"):
            guard.cleanup(result["run"], True, verify)
        self.assertTrue(Path(result["scratch"]).is_dir())
        Path(result["scratch"]).rmdir()
        args = argparse.Namespace(command=[sys.executable, "-c", "open('after-cleanup','w').write('ok')"],
                                  task="fixture", scratch=False, volume=[], peak_gib=1,
                                  artifact=None, image=None, fingerprint=None, download=False)
        self.assertEqual(guard.execute(args, verify_quiescent=lambda *args: "d" * 64,
                                       verify_legacy_release=verify)[1], 0)
        self.assertEqual(Path("after-cleanup").read_text(), "ok")

    def test_cleanup_conflicting_receipt_cannot_remove_scratch(self):
        result, _ = self.run_job("pass", scratch=True)
        scratch = Path(result["scratch"])
        path = guard.STATE / ("run-" + result["run"] + ".json")
        original = path.read_bytes()
        receipt = guard.STATE / ("cleanup-" + result["run"] + ".json")
        receipt.write_text('{"record_sha256":"stale"}')
        with self.assertRaisesRegex(ValueError, "cleanup receipt"):
            guard.cleanup(result["run"], True, verify_legacy_release=lambda *args: True)
        self.assertTrue(scratch.is_dir())
        self.assertEqual(receipt.read_text(), '{"record_sha256":"stale"}')
        self.assertEqual(path.read_bytes(), original)

    def test_cleanup_interruption_after_removal_does_not_fabricate_receipt(self):
        result, _ = self.run_job("pass", scratch=True)
        path = guard.STATE / ("run-" + result["run"] + ".json")
        original = path.read_bytes()
        with patch.object(guard.os, "link", side_effect=OSError("interrupted")):
            with self.assertRaisesRegex(OSError, "interrupted"):
                guard.cleanup(result["run"], True, verify_legacy_release=lambda *args: True)
        self.assertFalse((guard.STATE / ("cleanup-" + result["run"] + ".json")).exists())
        self.assertEqual(path.read_bytes(), original)
        with self.assertRaises(FileNotFoundError):
            guard.cleanup(result["run"], True, verify_legacy_release=lambda *args: True)

    def test_post_link_crash_retries_in_fresh_process_for_cleanup_and_evidence(self):
        result, _ = self.run_job("pass", scratch=True)
        identifier = result["run"]
        path = guard.STATE / ("run-" + identifier + ".json")
        original = path.read_bytes()
        bootstrap = (
            "import importlib.util,os,sys,tempfile\n"
            "tempfile.tempdir=sys.argv[2]\n"
            "s=importlib.util.spec_from_file_location('g',sys.argv[1]);"
            "g=importlib.util.module_from_spec(s);s.loader.exec_module(g)\n"
        )
        crash = ("link=os.link\n"
                 "def interrupt(*args,**kwargs):\n link(*args,**kwargs);os._exit(71)\n"
                 "os.link=interrupt\n")
        def child(code):
            return subprocess.run([sys.executable, "-B", "-c", bootstrap + code,
                                   guard.__file__, str(self.root), identifier],
                                  text=True, capture_output=True)
        reconcile = "print(g.reconcile_legacy_output(sys.argv[3],lambda *args:'c'*64))\n"
        self.assertEqual(child(crash + reconcile).returncode, 71)
        evidence = guard.STATE / ("legacy-output-" + identifier + ".json")
        self.assertEqual(evidence.stat().st_nlink, 2)
        retried = child(reconcile)
        self.assertEqual(retried.returncode, 0, retried.stderr)
        self.assertEqual(retried.stdout.strip(), "RECONCILED")
        self.assertEqual(evidence.stat().st_nlink, 1)
        cleanup = "print(g.cleanup(sys.argv[3],True,verify_legacy_release=lambda *args:True)['status'])\n"
        self.assertEqual(child(crash + cleanup).returncode, 71)
        receipt = guard.STATE / ("cleanup-" + identifier + ".json")
        self.assertEqual(receipt.stat().st_nlink, 2)
        before = self.tree_identity()
        preview = ("original=g.cleanup\n"
                   "g.cleanup=lambda run,apply:original(run,apply,verify_legacy_release=lambda *args:True)\n"
                   "sys.argv=['guard','cleanup','--run',sys.argv[3],'--dry-run']\n"
                   "print(g.main()[0]['status'])\n")
        for _ in range(2):
            result = child(preview)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stdout.strip(), "REPAIR_PENDING")
            self.assertEqual(self.tree_identity(), before)
        refused = child("print(g.cleanup(sys.argv[3],True,verify_legacy_release=lambda *args:False))\n")
        self.assertNotEqual(refused.returncode, 0)
        self.assertEqual(self.tree_identity(), before)
        retried = child(cleanup)
        self.assertEqual(retried.returncode, 0, retried.stderr)
        self.assertEqual(retried.stdout.strip(), "CLEANED")
        self.assertEqual(receipt.stat().st_nlink, 1)
        self.assertEqual(path.read_bytes(), original)
        self.assertEqual(child(cleanup).stdout.strip(), "CLEANED")
        after = self.tree_identity()
        self.assertEqual(child(preview).stdout.strip(), "CLEANED")
        self.assertEqual(self.tree_identity(), after)

    def test_status_reports_receipt_conflict_without_hiding_other_runs(self):
        conflict, _ = self.run_job("pass", scratch=True)
        self.assertEqual(guard.cleanup(conflict["run"], True, lambda *args: True)["status"], "CLEANED")
        Path(conflict["scratch"]).mkdir()
        healthy, _ = self.run_job("pass", scratch=True)
        before = {p.name: (p.read_bytes(), p.stat().st_mtime_ns)
                  for p in guard.STATE.iterdir() if p.is_file()}
        status = self.cli("status")[0]
        runs = {r["run"]: r for r in status["runs"]}
        self.assertIn(healthy["run"], runs)
        self.assertEqual(runs[conflict["run"]]["cleanup_conflict"],
                         "unverifiable_or_conflicting_receipt")
        after = {p.name: (p.read_bytes(), p.stat().st_mtime_ns)
                 for p in guard.STATE.iterdir() if p.is_file()}
        self.assertEqual(after, before)
        tree_before = self.tree_identity()
        with self.assertRaisesRegex(ValueError, "conflicts"):
            guard.cleanup(conflict["run"], False, lambda *args: True)
        self.assertEqual(self.tree_identity(), tree_before)
        with self.assertRaisesRegex(ValueError, "conflicts"):
            guard.cleanup(conflict["run"], True, lambda *args: True)

    def test_dry_run_with_missing_state_never_creates_anything(self):
        before = self.tree_identity()
        command = [sys.executable, "-B", guard.__file__, "cleanup", "--run", "a" * 32, "--dry-run"]
        result = subprocess.run(command, capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(self.tree_identity(), before)
        self.assertFalse(self.home.exists())
        guard.private_dir(guard.HOME)
        guard.private_dir(guard.STATE)
        before = self.tree_identity()
        result = subprocess.run(command, capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(self.tree_identity(), before)
        self.assertFalse((guard.STATE / "heavy.lock").exists())

    def test_fresh_process_falls_back_from_missing_tmpdir_without_preview_writes(self):
        usable = self.root / "usable-temp"
        usable.mkdir()
        env = dict(os.environ, TMPDIR=str(self.root / "missing-temp"), TEMP=str(usable))
        env.pop("TMP", None)
        bootstrap = (
            "import argparse,importlib.util,sys\n"
            "s=importlib.util.spec_from_file_location('g',sys.argv[1]);"
            "g=importlib.util.module_from_spec(s);s.loader.exec_module(g)\n"
        )
        create = (
            "g.preflight=lambda *args,**kw:{'allowed':True}\n"
            "a=argparse.Namespace(command=[sys.executable,'-c','pass'],task='fixture',scratch=True,"
            "volume=[],peak_gib=1,artifact=None,image=None,fingerprint=None,download=False)\n"
            "r,c=g.execute(a,verify_quiescent=lambda *args:'a'*64);print(r['run'])\n"
        )
        command = [sys.executable, "-B", "-c", bootstrap + create, guard.__file__]
        created = subprocess.run(command, env=env, capture_output=True, text=True, check=True)
        identifier = created.stdout.strip()
        record = json.loads((guard.STATE / ("run-" + identifier + ".json")).read_text())
        self.assertEqual(record["temp_root"][0], str(usable.resolve()))
        def invoke(apply):
            code = bootstrap + ("print(g.cleanup(sys.argv[2],%s,lambda *args:True)['status'])\n" % apply)
            return subprocess.run([sys.executable, "-B", "-c", code, guard.__file__, identifier],
                                  env=env, capture_output=True, text=True, check=True).stdout.strip()
        before = self.tree_identity()
        self.assertEqual(invoke(False), "WOULD_REMOVE")
        self.assertEqual(self.tree_identity(), before)
        self.assertEqual(invoke(True), "CLEANED")
        self.assertEqual(invoke(True), "CLEANED")

    def test_temp_root_selection_and_replacement_fail_closed(self):
        usable = self.root / "usable"
        usable.mkdir()
        alias = self.root / "alias"
        alias.symlink_to(usable, target_is_directory=True)
        invalid = self.root / "not-a-directory"
        invalid.write_text("not a directory")
        with patch.object(tempfile, "tempdir", None), \
             patch.dict(os.environ, {"TMPDIR": str(invalid), "TEMP": str(alias), "TMP": ""}):
            root, identity = guard._validated_temp_root()
            self.assertEqual(root, usable.resolve())
            self.assertEqual(identity, (usable.stat().st_dev, usable.stat().st_ino))
        inaccessible = self.root / "inaccessible"
        inaccessible.mkdir(mode=0o500)
        with patch.object(tempfile, "tempdir", None), \
             patch.dict(os.environ, {"TMPDIR": str(inaccessible), "TEMP": str(alias), "TMP": ""}):
            self.assertEqual(guard._validated_temp_root()[0], usable.resolve())
        replacement = self.root / "replacement"
        replacement.mkdir()
        with patch.object(tempfile, "tempdir", None), \
             patch.dict(os.environ, {"TMPDIR": str(alias), "TEMP": "", "TMP": ""}):
            record, _ = self.run_job("pass", scratch=True)
            alias.unlink()
            alias.symlink_to(replacement, target_is_directory=True)
            with self.assertRaisesRegex(ValueError, "root binding"):
                guard.cleanup(record["run"], False, lambda *args: True)
            self.assertTrue(Path(record["scratch"]).is_dir())
            alias.unlink()
            alias.symlink_to(usable, target_is_directory=True)
        with patch.object(tempfile, "tempdir", str(usable)):
            record, _ = self.run_job("pass", scratch=True)
            self.assertEqual(guard.cleanup(record["run"], False, lambda *args: True)["status"], "WOULD_REMOVE")
            usable.rename(self.root / "old-usable")
            usable.mkdir()
            (self.root / "old-usable" / "engineering-skills-lab").rename(usable / "engineering-skills-lab")
            with self.assertRaisesRegex(ValueError, "root binding"):
                guard.cleanup(record["run"], True, lambda *args: True)
            self.assertTrue(Path(record["scratch"]).is_dir())

    def test_interrupted_publication_rejects_unowned_link_name(self):
        result, _ = self.run_job("pass", scratch=True)
        guard.cleanup(result["run"], True, lambda *args: True)
        receipt = guard.STATE / ("cleanup-" + result["run"] + ".json")
        unrelated = guard.STATE / "user-file"
        os.link(receipt, unrelated)
        before = receipt.read_bytes()
        with self.assertRaisesRegex(ValueError, "interrupted publication"):
            guard.cleanup(result["run"], True, lambda *args: True)
        self.assertEqual(receipt.read_bytes(), before)
        self.assertEqual(unrelated.read_bytes(), before)
        self.assertEqual(receipt.stat().st_nlink, 2)

    def test_symlink_or_unfinished_record_blocks_cleanup(self):
        result, _ = self.run_job("exit(1)", scratch=True)
        scratch = Path(result["scratch"])
        scratch.rmdir()
        scratch.symlink_to(self.project)
        with self.assertRaises(ValueError):
            guard.cleanup(result["run"], True, verify_legacy_release=lambda *args: True)
        self.assertTrue(self.project.is_dir())
        path = guard.STATE / f"run-{result['run']}.json"
        path.write_text(json.dumps(dict(result, status="RUNNING")))
        with self.assertRaises(ValueError):
            guard.cleanup(result["run"], True, verify_legacy_release=lambda *args: True)

    def test_discovery_does_not_run_sdk(self):
        tool = self.root / "flutter"
        tool.write_text("#!/bin/sh\ntouch started\n")
        tool.chmod(0o700)
        with patch.dict(os.environ, PATH=str(self.root)), patch.object(sys, "argv", ["guard", "discover"]):
            self.assertEqual(guard.main()[0]["flutter"], str(tool))
        self.assertFalse(Path("started").exists())

    def cli(self, *args):
        original = guard.execute
        original_cleanup = guard.cleanup
        with patch.object(guard, "execute", side_effect=lambda args: original(
                args, verify_quiescent=lambda record, result: "b" * 64,
                verify_legacy_release=lambda *args: True)), \
                patch.object(guard, "cleanup", side_effect=lambda run_id, apply: original_cleanup(
                    run_id, apply, verify_legacy_release=lambda *args: True)), \
                patch.object(sys, "argv", ["resource-guard", *args]):
            return guard.main()

    def test_shared_ownership_requires_consumer_acceptance(self):
        def event(action, task, *extra):
            return self.cli("resource", action, "--task", task, "--identity", "context/image@id",
                            "--kind", "docker", *extra)[0]
        event("create", "T1", "--scope", "project")
        recipient = guard.project_id() + ":T2"
        with self.assertRaises(ValueError):
            event("transfer", "T1", "--to", recipient)
        event("join", "T2")
        with self.assertRaises(ValueError):
            event("cleaned", "T1")
        event("transfer", "T1", "--to", recipient)
        with self.assertRaises(ValueError):
            event("cleaned", "T1")
        event("pending", "T2")
        self.assertEqual(self.cli("report")[0]["resources"][0]["status"], "CLEANUP_PENDING")
        event("cleaned", "T2")
        self.assertEqual(self.cli("status")[0]["resources"], [])

    def test_docker_reuse_verifies_native_id(self):
        docker = self.root / "docker"
        docker.write_text("#!/bin/sh\nif test -f image-id; then cat image-id; "
                          "else echo 'No such image' >&2; exit 1; fi\n")
        docker.chmod(0o700)
        cmd = ["run", "--task", "F1", "--peak-gib", "1", "--image", "lab:test",
               "--fingerprint", "d" * 64, "--", sys.executable, "-c"]
        with patch.dict(os.environ, PATH=str(self.root) + os.pathsep + os.environ["PATH"]):
            self.cli(*cmd, "open('image-id','w').write('sha256:'+'a'*64)")
            self.assertTrue(self.cli(*cmd, "exit(8)")[0]["reused"])
            Path("image-id").write_text("sha256:" + "b" * 64)
            self.assertEqual(self.cli(*cmd, "exit(8)")[1], 8)

    def test_audit_counts_tracked_candidates_without_removing_sources(self):
        subprocess.run(["git", "init", "-q"], check=True)
        fixture = Path("app/test/coverage/example.dart")
        fixture.parent.mkdir(parents=True)
        fixture.write_text("source")
        subprocess.run(["git", "add", "-f", str(fixture)], check=True)
        Path("build").symlink_to(self.root)
        result, _ = self.cli("audit")
        self.assertEqual(result["tracked_candidates"], 1)
        self.assertEqual(result["worktrees"], 1)
        self.assertNotIn("build", result["local_bytes"])
        self.assertEqual(fixture.read_text(), "source")

    def test_cli_preflight_and_scratch_cleanup(self):
        self.assertEqual(self.cli("doctor")[0]["api"], 1)
        self.assertTrue(self.cli("inspect")[0]["allowed"])
        self.assertEqual(self.cli("preflight", "--peak-gib", "9999")[1], 2)
        result, code = self.cli("run", "--task", "T1", "--peak-gib", "1", "--scratch", "--",
                                sys.executable, "-c", "import os; assert os.environ['TMPDIR']")
        self.assertEqual(code, 0)
        self.assertEqual(len(self.cli("status")[0]["runs"]), 1)
        self.assertEqual(self.cli("cleanup", "--run", result["run"], "--apply")[1], 0)
        self.assertEqual(self.cli("status")[0]["runs"], [])

    def test_staged_checks_index_even_from_subdirectory(self):
        subprocess.run(["git", "init", "-q"], check=True)
        cache = Path(".rtk/cache")
        cache.parent.mkdir()
        cache.touch()
        binary = Path("generated file")
        binary.write_bytes(b"x" * 5_000_001)
        subprocess.run(["git", "add", "-f", str(binary), str(cache)], check=True)
        binary.write_text("small working copy")
        os.chdir(cache.parent)
        findings, code = self.cli("staged")
        self.assertEqual(code, 1)
        self.assertEqual({f["action"] for f in findings}, {"local", "review"})
        self.assertIn(5_000_001, {f["bytes"] for f in findings})

    def test_nonexistent_volume_and_unsafe_scratch_are_blocked(self):
        with self.assertRaises(ValueError):
            guard.preflight(1, [self.root / "unmounted"])
        (self.root / "engineering-skills-lab").symlink_to(self.project)
        with self.assertRaises(ValueError):
            self.run_job("open('started','w')", scratch=True)
        self.assertFalse(Path("started").exists())

    def test_invalid_configuration_and_inputs_reject_execution(self):
        config = self.home / "config/resources.json"
        config.parent.mkdir(parents=True)
        config.write_text('{"unexpected": 1}')
        with self.assertRaisesRegex(ValueError, "Invalid resource settings"):
            self.run_job("open('started', 'w')")
        self.assertFalse(Path("started").exists())
        config.unlink()
        with self.assertRaisesRegex(ValueError, "Invalid peak space"):
            guard.preflight(float("nan"), [])
        with self.assertRaisesRegex(ValueError, "Invalid task ID"):
            self.run_job("open('started', 'w')", task="invalid task")
        with self.assertRaisesRegex(ValueError, "required together"):
            self.run_job("open('started', 'w')", artifact=Path("app"))
        with self.assertRaisesRegex(ValueError, "must be SHA-256"):
            self.run_job("open('started', 'w')", artifact=Path("app"), fingerprint="invalid")
        self.assertFalse(Path("started").exists())

    def test_resource_lifecycle_rejects_missing_unshareable_and_closed_records(self):
        def event(action, task, identity, *extra):
            return self.cli("resource", action, "--task", task, "--identity", identity,
                            "--kind", "artifact", *extra)[0]
        with self.assertRaisesRegex(ValueError, "Resource record not found"):
            event("join", "T2", "missing")
        event("create", "T1", "private", "--scope", "task")
        with self.assertRaisesRegex(ValueError, "Resource is not shareable"):
            event("join", "T2", "private")
        event("create", "T1", "shared", "--scope", "project")
        with patch.object(guard, "project_id", return_value="another-project"):
            with self.assertRaisesRegex(ValueError, "Different project"):
                event("join", "T2", "shared")
        event("cleaned", "T1", "shared")
        with self.assertRaisesRegex(ValueError, "Do not reuse a closed resource"):
            event("join", "T2", "shared")
        path = guard.STATE / f"resource-{guard.token('artifact:private')}.json"
        saved = json.loads(path.read_text())
        path.write_text(json.dumps(dict(saved, kind="docker")))
        corrupted = path.read_bytes()
        with self.assertRaisesRegex(ValueError, "Resource record does not match"):
            event("retain", "T1", "private")
        self.assertEqual(path.read_bytes(), corrupted)

    def test_untrusted_outputs_and_invalid_image_are_not_cached(self):
        outside = self.root / "outside"
        outside.write_text("preserve")
        with self.assertRaisesRegex(ValueError, "regular file in the workspace"):
            self.run_job("open('started', 'w')", artifact=outside, fingerprint="a" * 64)
        self.assertEqual(outside.read_text(), "preserve")
        self.assertFalse(Path("started").exists())
        docker = self.root / "docker"
        docker.write_text("#!/bin/sh\nprintf 'not-an-image-id\\n'\n")
        docker.chmod(0o700)
        with patch.dict(os.environ, PATH=str(self.root) + os.pathsep + os.environ["PATH"]):
            with self.assertRaisesRegex(ValueError, "Could not verify Docker image ID"):
                self.run_job("open('started', 'w')", image="lab:test", fingerprint="a" * 64)
        self.assertFalse(Path("started").exists())
        with self.assertRaisesRegex(ValueError, "Expected output is missing"):
            self.run_job("pass", artifact=Path("missing"), fingerprint="a" * 64)
        records = list(guard.STATE.glob("run-*.json"))
        self.assertEqual(len(records), 1)
        record = json.loads(records[0].read_text())
        self.assertEqual((record["status"], record["child_exit_code"]), ("FAIL", 0))
        self.assertEqual(list(guard.STATE.glob("artifact-*.json")), [])

    def test_legacy_unknown_output_record_still_blocks(self):
        guard.private_dir(guard.HOME)
        guard.private_dir(guard.STATE)
        path = guard.STATE / ("run-" + "a" * 32 + ".json")
        path.write_text(json.dumps({"status": "UNKNOWN", "unverified": True}))
        before = path.read_bytes()
        with self.assertRaisesRegex(ValueError, "reconciliation"):
            self.run_job("pass")
        self.assertEqual(path.read_bytes(), before)

    def test_unobserved_child_outcome_remains_unknown_and_blocks(self):
        with patch.object(guard, "project_id", return_value="fixture"), \
             patch.object(guard.subprocess, "run", side_effect=OSError("fixture interruption")):
            with self.assertRaises(OSError):
                self.run_job("pass")
        record = json.loads(next(guard.STATE.glob("run-*.json")).read_text())
        self.assertEqual(record["status"], "UNKNOWN")
        self.assertNotIn("child_exit_code", record)
        with self.assertRaisesRegex(ValueError, "reconciliation"):
            self.run_job("pass")

    def test_live_descendant_and_unknown_output_failure_are_not_released(self):
        args = argparse.Namespace(command=[sys.executable, "-c",
            "import os,subprocess,sys,time\n"
            "subprocess.Popen([sys.executable,'-c','import time;time.sleep(1.5)'],close_fds=False)\n"
            "time.sleep(0.1)\n"], task="fixture", scratch=False, volume=[], peak_gib=1,
            artifact=Path("missing"), image=None, fingerprint="a" * 64, download=False)
        with self.assertRaisesRegex(ValueError, "quiescence is unverified"):
            guard.execute(args, verify_quiescent=lambda *args: None)
        path = next(guard.STATE.glob("run-*.json"))
        record = json.loads(path.read_text())
        self.assertEqual((record["status"], record["output_failure"]), ("UNKNOWN", "missing"))
        status = guard.legacy_output_status(record["run"])
        self.assertEqual(status["status"], "BLOCKED")
        self.assertIn("quiescence", status["missing_evidence"])
        with self.assertRaises(BlockingIOError):
            guard.reconcile_legacy_output(record["run"], verify=lambda *args: "b" * 64)
        self.assertIn("trusted host", guard.legacy_output_status(record["run"])["retry"])
        with self.assertRaisesRegex(ValueError, "reconciliation|active"):
            self.run_job("pass")
        os.chdir(self.root)
        with patch.object(sys, "argv", ["resource-guard", "doctor"]):
            self.assertEqual(guard.main()[0]["api"], 1)
        time.sleep(1.6)  # Let the disposable descendant finish before fixture cleanup.
        original = path.read_bytes()
        with self.assertRaisesRegex(ValueError, "unverified"):
            guard.reconcile_legacy_output(record["run"], verify=lambda *args: None)
        self.assertEqual(path.read_bytes(), original)
        self.assertEqual(guard.reconcile_legacy_output(record["run"], lambda *args: "c" * 64),
                         "RECONCILED")
        self.assertEqual(guard.reconcile_legacy_output(record["run"], lambda *args: "c" * 64),
                         "RECONCILED")
        self.assertEqual(path.read_bytes(), original)
        with self.assertRaisesRegex(ValueError, "reconciliation"):
            with guard.reservation():
                pass
        with guard.reservation(verify_legacy_release=lambda *args: True):
            pass

    def test_reconcile_preserves_original_and_requires_independent_proof(self):
        guard.private_dir(guard.HOME)
        guard.private_dir(guard.STATE)
        (guard.STATE / "heavy.lock").touch(mode=0o600)
        identifier = "a" * 32
        path = guard.STATE / ("run-" + identifier + ".json")
        path.write_text(json.dumps({"run": identifier, "project": "fixture", "task": "work",
                                    "pid": 123, "status": "UNKNOWN", "unverified": True}))
        before = path.read_bytes()
        with self.assertRaisesRegex(ValueError, "unverified"):
            guard.reconcile_legacy_output(identifier, lambda *args: None)
        self.assertEqual(path.read_bytes(), before)
        self.assertEqual(guard.reconcile_legacy_output(identifier, lambda *args: "b" * 64),
                         "RECONCILED")
        self.assertEqual(guard.reconcile_legacy_output(identifier, lambda *args: "b" * 64),
                         "RECONCILED")
        self.assertEqual(path.read_bytes(), before)
        self.assertEqual(guard.legacy_output_status(identifier)["status"], "EVIDENCE_RECORDED")
        with self.assertRaisesRegex(ValueError, "reconciliation"):
            with guard.reservation():
                pass
        with guard.reservation(verify_legacy_release=lambda *args: True):
            pass
        def replace_lock(*args):
            lock = guard.STATE / "heavy.lock"
            lock.rename(guard.STATE / "old-heavy.lock")
            lock.touch(mode=0o600)
            return True
        with self.assertRaisesRegex(ValueError, "reconciliation"):
            with guard.reservation(verify_legacy_release=replace_lock):
                self.fail("Replaced lock must invalidate admission")
        path.write_text(json.dumps({**json.loads(before), "task": "changed"}))
        with self.assertRaisesRegex(ValueError, "reconciliation"):
            with guard.reservation(verify_legacy_release=lambda *args: True):
                self.fail("Changed original record must invalidate evidence")

    def test_interrupted_evidence_publication_retries_without_clobber(self):
        guard.private_dir(guard.HOME)
        guard.private_dir(guard.STATE)
        (guard.STATE / "heavy.lock").touch(mode=0o600)
        identifier = "e" * 32
        path = guard.STATE / ("run-" + identifier + ".json")
        path.write_text(json.dumps({"run": identifier, "project": "fixture", "task": "work",
                                    "pid": 123, "status": "UNKNOWN", "unverified": True}))
        sidecar = guard.STATE / ("legacy-output-" + identifier + ".json")
        with patch.object(guard.os, "fsync", side_effect=OSError("interrupted write")):
            with self.assertRaisesRegex(OSError, "interrupted write"):
                guard.reconcile_legacy_output(identifier, lambda *args: "b" * 64)
        self.assertFalse(sidecar.exists())
        with patch.object(guard.os, "link", side_effect=OSError("interrupted")):
            with self.assertRaisesRegex(OSError, "interrupted"):
                guard.reconcile_legacy_output(identifier, lambda *args: "b" * 64)
        self.assertFalse(sidecar.exists())
        self.assertEqual(guard.reconcile_legacy_output(identifier, lambda *args: "b" * 64),
                         "RECONCILED")
        competing = sidecar.read_bytes()
        self.assertEqual(guard.reconcile_legacy_output(identifier, lambda *args: "c" * 64),
                         "RECONCILED")
        self.assertEqual(sidecar.read_bytes(), competing)
        sidecar.write_text("foreign")
        with self.assertRaisesRegex(ValueError, "Unverifiable"):
            guard.reconcile_legacy_output(identifier, lambda *args: "b" * 64)
        self.assertEqual(sidecar.read_text(), "foreign")

    def test_boolean_claim_does_not_prove_no_handoff(self):
        args = argparse.Namespace(command=[sys.executable, "-c", "pass"], task="fixture",
                                  scratch=False, volume=[], peak_gib=1, artifact=None,
                                  image=None, fingerprint=None, download=False)
        result, code = guard.execute(args, verify_quiescent=lambda *args: True)
        self.assertEqual((result["status"], code), ("UNKNOWN", 2))
        with self.assertRaisesRegex(ValueError, "reconciliation"):
            self.run_job("pass")

    def test_unrelated_historical_terminal_records_do_not_require_legacy_reconciliation(self):
        guard.private_dir(guard.HOME)
        guard.private_dir(guard.STATE)
        for index, record in enumerate(({"status": "PASS"}, {"status": "FAIL"})):
            (guard.STATE / ("run-" + ("%032x" % index) + ".json")).write_text(json.dumps(record))
        with guard.reservation():
            pass

    def test_candidate_terminal_records_require_record_bound_trusted_provenance(self):
        guard.private_dir(guard.HOME)
        guard.private_dir(guard.STATE)
        (guard.STATE / "heavy.lock").touch(mode=0o600)
        cases = (("PASS", 0, None), ("FAIL", 0, None), ("FAIL", 7, None),
                 ("PASS", 0, ""), ("FAIL", 2, 12), ("PASS", 0, "a" * 64))
        for index, (status, exit_code, evidence) in enumerate(cases, 1):
            with self.subTest(status=status, exit_code=exit_code, evidence=evidence):
                identifier = "%032x" % index
                path = guard.STATE / ("run-" + identifier + ".json")
                record = {"run": identifier, "project": "fixture", "task": "work",
                          "pid": 123, "status": status, "child_exit_code": exit_code}
                if index != 1:
                    record["quiescence_evidence"] = evidence
                path.write_text(json.dumps(record))
                original = path.read_bytes()
                digest = hashlib.sha256(original).hexdigest()
                with self.assertRaisesRegex(ValueError, "reconciliation"):
                    with guard.reservation():
                        pass
                with self.assertRaisesRegex(ValueError, "reconciliation"):
                    with guard.reservation(verify_legacy_release=lambda *args: False):
                        pass
                if not isinstance(evidence, str) or len(evidence) != 64:
                    with self.assertRaisesRegex(ValueError, "reconciliation"):
                        with guard.reservation(verify_legacy_release=lambda *args: True):
                            pass
                    guard.reconcile_legacy_output(identifier, lambda *args: "b" * 64)
                    reference = "b" * 64
                else:
                    reference = evidence
                def verifier(value, candidate_digest, candidate_reference, binding):
                    return (value["run"] == identifier and candidate_digest == digest
                            and candidate_reference == reference and binding["root"] == str(guard.HOME))
                replayed_digest = hashlib.sha256(
                    json.dumps({**record, "run": "f" * 32}).encode()).hexdigest()
                with self.assertRaisesRegex(ValueError, "reconciliation"):
                    with guard.reservation(verify_legacy_release=lambda value, d, r, b: d == replayed_digest):
                        pass
                with self.assertRaisesRegex(ValueError, "reconciliation"):
                    with guard.reservation(verify_legacy_release=lambda value, d, r, b: r == "f" * 64):
                        pass
                with guard.reservation(verify_legacy_release=verifier):
                    pass
                self.assertEqual(path.read_bytes(), original)
                path.unlink()
                (guard.STATE / ("legacy-output-" + identifier + ".json")).unlink(missing_ok=True)

    def test_ambiguous_record_has_actionable_status_but_no_output_recovery(self):
        guard.private_dir(guard.HOME)
        guard.private_dir(guard.STATE)
        (guard.STATE / "heavy.lock").touch(mode=0o600)
        identifier = "d" * 32
        path = guard.STATE / ("run-" + identifier + ".json")
        path.write_text(json.dumps({"run": identifier, "project": "fixture", "task": "work",
                                    "pid": 123, "status": "UNKNOWN"}))
        before = path.read_bytes()
        status = guard.legacy_output_status(identifier)
        self.assertIn("not a supported", status["missing_evidence"])
        self.assertIn("owner-specific", status["retry"])
        with self.assertRaisesRegex(ValueError, "Unverifiable"):
            guard.reconcile_legacy_output(identifier, lambda *args: "b" * 64)
        self.assertEqual(path.read_bytes(), before)
        with self.assertRaisesRegex(ValueError, "reconciliation"):
            with guard.reservation():
                self.fail("Ambiguous record must stay blocked")

    def test_invalid_cleanup_id_and_unverified_git_sizes_fail_closed(self):
        with self.assertRaisesRegex(ValueError, "Invalid run ID"):
            guard.cleanup("../unsafe", True)
        subprocess.run(["git", "init", "-q"], check=True)
        Path("source.txt").write_text("source")
        subprocess.run(["git", "add", "source.txt"], check=True)
        real_check_output = subprocess.check_output
        def incomplete_sizes(command, **kwargs):
            if command[:3] == ["git", "cat-file", "--batch-check=%(objectsize)"]:
                return b""
            return real_check_output(command, **kwargs)
        with patch.object(subprocess, "check_output", side_effect=incomplete_sizes):
            with self.assertRaisesRegex(ValueError, "Could not verify Git object sizes"):
                guard.staged()
        self.assertEqual(Path("source.txt").read_text(), "source")
