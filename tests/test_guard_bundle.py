from concurrent.futures import ThreadPoolExecutor
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from scripts import guard_bundle as bundle
from scripts import resource_guard as v1


class BundleTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name).resolve()
        self.root = self.base / "engineering-skills-lab" / "offline-bundles" / ("a" * 32)
        self.root.mkdir(mode=0o700, parents=True)
        self.settings = self.base / "client-settings"
        self.launcher = self.base / "launcher"
        self.settings.write_bytes(b"unchanged settings")
        self.launcher.write_bytes(b"unchanged launcher")
        for item in (patch.object(tempfile, "tempdir", str(self.base)),
                     patch.object(v1, "HOME", self.base / "lab-home"),
                     patch.object(v1, "disk_limits", return_value=(10, 5)),
                     patch.object(bundle.os, "fstatvfs", return_value=SimpleNamespace(
                         f_bavail=100 * v1.GIB, f_frsize=1, f_blocks=400 * v1.GIB))):
            item.start()
            self.addCleanup(item.stop)
        self.verify = lambda action, root, identity: True

    def test_stage_repeat_integrity_and_read_only_doctor(self):
        identifier = bundle.stage(self.root, self.verify)
        self.assertEqual(bundle.stage(self.root, self.verify), identifier)
        root = self.root / "bundles" / identifier
        self.assertTrue(all((root / name).is_file() for name in bundle.FILES))
        before = sorted((str(p.relative_to(self.root)), p.stat().st_mtime_ns)
                        for p in self.root.rglob("*"))
        report = bundle.doctor(self.root, identifier, "OpenCode", "fixture", "config", "tool",
                               verify=self.verify)
        self.assertEqual((report["integrity"], report["registration"], report["activation"],
                          report["last_verified_probe"]), ("VERIFIED", "UNKNOWN", "UNKNOWN", "UNKNOWN"))
        self.assertEqual(before, sorted((str(p.relative_to(self.root)), p.stat().st_mtime_ns)
                                        for p in self.root.rglob("*")))
        self.assertEqual(self.settings.read_bytes(), b"unchanged settings")
        self.assertEqual(self.launcher.read_bytes(), b"unchanged launcher")

    def test_partial_stage_can_resume_without_overwrite(self):
        real = bundle._atomic_create
        calls = 0
        def interrupt(path, data):
            nonlocal calls
            calls += 1
            if calls == 2:
                raise OSError("fixture interruption")
            return real(path, data)
        with patch.object(bundle, "_atomic_create", side_effect=interrupt):
            with self.assertRaises(OSError):
                bundle.stage(self.root, self.verify)
        identifier = bundle.stage(self.root, self.verify)
        self.assertEqual(bundle.stage(self.root, self.verify), identifier)

    def test_concurrent_edit_or_active_consumer_prevents_rollback(self):
        identifier = bundle.stage(self.root, self.verify)
        preview = bundle.preview_rollback(self.root, identifier, self.verify)
        target = self.root / "bundles" / identifier / bundle.FILES[0]
        target.write_bytes(b"user edit")
        with self.assertRaises(ValueError):
            bundle.rollback(self.root, preview, self.verify)
        self.assertEqual(target.read_bytes(), b"user edit")
        with self.assertRaises(ValueError):
            bundle.stage(self.root, self.verify)
        with self.assertRaisesRegex(ValueError, "Unverified"):
            bundle.rollback(self.root, preview, lambda *args: False)

    def test_preview_does_not_create_missing_bundle_lock(self):
        identifier = bundle.stage(self.root, self.verify)
        lock = self.root / ".bundle.lock"
        lock.unlink()
        before = sorted(str(p.relative_to(self.root)) for p in self.root.rglob("*"))
        with self.assertRaises(FileNotFoundError):
            bundle.preview_rollback(self.root, identifier, self.verify)
        self.assertFalse(lock.exists())
        self.assertEqual(sorted(str(p.relative_to(self.root)) for p in self.root.rglob("*")), before)

    def test_changed_temporary_root_blocks_bundle_preview_and_doctor(self):
        temp_root = self.base / "chosen-temp"
        temp_root.mkdir()
        root = temp_root / "engineering-skills-lab" / "offline-bundles" / ("b" * 32)
        root.mkdir(mode=0o700, parents=True)
        with patch.object(tempfile, "tempdir", str(temp_root)):
            identifier = bundle.stage(root, self.verify)
            preview = bundle.preview_rollback(root, identifier, self.verify)
            temp_root.rename(self.base / "old-temp")
            temp_root.mkdir()
            (self.base / "old-temp" / "engineering-skills-lab").rename(temp_root / "engineering-skills-lab")
            with self.assertRaisesRegex(ValueError, "root binding"):
                bundle.preview_rollback(root, identifier, self.verify)
            self.assertEqual(bundle.doctor(root, identifier, "OpenCode", "fixture", "config", "tool",
                                           verify=self.verify)["integrity"], "DEGRADED")
            with self.assertRaisesRegex(ValueError, "root binding"):
                bundle.rollback(root, preview, self.verify)
        self.assertTrue((root / "bundles" / identifier).is_dir())

    def test_fresh_process_temp_fallback_preview_doctor_and_rollback(self):
        root = self.base / "engineering-skills-lab" / "offline-bundles" / ("c" * 32)
        root.mkdir(mode=0o700, parents=True)
        env = dict(os.environ, TMPDIR=str(self.base / "missing"), TEMP=str(self.base))
        env.pop("TMP", None)
        env["ENGINEERING_SKILLS_LAB_HOME"] = str(self.base / "lab-home")
        bootstrap = ("import sys\nfrom scripts import guard_bundle as b\n"
                     "from pathlib import Path\nroot=Path(sys.argv[1]);verify=lambda *args:True\n")
        def run(code, *args):
            return subprocess.run([sys.executable, "-B", "-c", bootstrap + code, str(root), *args],
                                  env=env, text=True, capture_output=True, check=True).stdout.strip()
        identifier = run("print(b.stage(root,verify))\n")
        def tree():
            return sorted((str(p.relative_to(root)), p.lstat().st_ino, p.lstat().st_nlink,
                           p.lstat().st_mtime_ns) for p in root.rglob("*"))
        before = tree()
        self.assertEqual(run("print(b.preview_rollback(root,sys.argv[2],verify).identifier)\n", identifier),
                         identifier)
        self.assertEqual(run("print(b.doctor(root,sys.argv[2],'fixture','1','config','tool',verify=verify)"
                             "['integrity'])\n", identifier), "VERIFIED")
        self.assertEqual(tree(), before)
        self.assertEqual(run("p=b.preview_rollback(root,sys.argv[2],verify);print(b.rollback(root,p,verify))\n",
                             identifier), "ROLLED_BACK")

    def test_rollback_resumes_and_preserves_lock_and_receipt(self):
        identifier = bundle.stage(self.root, self.verify)
        preview = bundle.preview_rollback(self.root, identifier, self.verify)
        real = Path.unlink
        calls = 0
        def interrupt(path, *args, **kwargs):
            nonlocal calls
            calls += 1
            if calls == 3:
                raise OSError("fixture interruption")
            return real(path, *args, **kwargs)
        with patch.object(Path, "unlink", interrupt):
            with self.assertRaises(OSError):
                bundle.rollback(self.root, preview, self.verify)
        self.assertEqual(bundle.rollback(self.root, preview, self.verify), "ROLLED_BACK")
        self.assertEqual(bundle.rollback(self.root, preview, self.verify), "ROLLED_BACK")
        self.assertTrue((self.root / ".bundle.lock").is_file())
        self.assertEqual(len(list(self.root.glob(".rollback-*.json"))), 1)

    def test_fresh_process_resumes_durable_receipt_and_preserves_edits(self):
        identifier = bundle.stage(self.root, self.verify)
        script = (
            "import os,sys,tempfile\n"
            "from pathlib import Path\n"
            "from scripts import guard_bundle as b\n"
            "tempfile.tempdir=sys.argv[1];root=Path(sys.argv[2]);"
            "p=b.preview_rollback(root,sys.argv[3],lambda *args:True)\n"
            "old=Path.unlink\n"
            "def stop(path,*args,**kwargs):\n"
            " old(path,*args,**kwargs);os._exit(73)\n"
            "Path.unlink=stop\n"
            "b.rollback(root,p,lambda *args:True)\n"
        )
        env = dict(os.environ, PYTHONPATH=str(bundle.SOURCE))
        interrupted = subprocess.run([sys.executable, "-B", "-c", script, str(self.base),
                                      str(self.root), identifier], env=env, timeout=10)
        self.assertEqual(interrupted.returncode, 73)
        receipt = next(self.root.glob(".rollback-*.json"))
        receipt_id = receipt.name[len(".rollback-"):-len(".json")]
        remaining = self.root / "bundles" / identifier / bundle.FILES[0]
        remaining.write_bytes(b"preserve user edit")
        resume = (
            "import sys,tempfile\nfrom scripts import guard_bundle as b\n"
            "tempfile.tempdir=sys.argv[1]\n"
            "try: print(b.resume_rollback(sys.argv[2],sys.argv[3],lambda *args:True))\n"
            "except ValueError: print('CONFLICT')\n"
        )
        command = [sys.executable, "-B", "-c", resume, str(self.base), str(self.root), receipt_id]
        conflict = subprocess.run(command, env=env, capture_output=True, text=True, check=True)
        self.assertEqual(conflict.stdout.strip(), "CONFLICT")
        self.assertEqual(remaining.read_bytes(), b"preserve user edit")
        self.assertTrue(receipt.exists())

    def test_fresh_process_finishes_interrupted_rollback_without_preview(self):
        identifier = bundle.stage(self.root, self.verify)
        preview = bundle.preview_rollback(self.root, identifier, self.verify)
        real = Path.unlink
        count = 0
        def interrupt(path, *args, **kwargs):
            nonlocal count
            count += 1
            if count == 2:
                raise OSError("interrupted")
            return real(path, *args, **kwargs)
        with patch.object(Path, "unlink", interrupt):
            with self.assertRaises(OSError):
                bundle.rollback(self.root, preview, self.verify)
        receipt = next(self.root.glob(".rollback-*.json"))
        receipt_id = receipt.name[len(".rollback-"):-len(".json")]
        script = ("import sys,tempfile\nfrom scripts import guard_bundle as b\n"
                  "tempfile.tempdir=sys.argv[1]\n"
                  "print(b.resume_rollback(sys.argv[2],sys.argv[3],lambda *args:True))\n")
        env = dict(os.environ, PYTHONPATH=str(bundle.SOURCE))
        result = subprocess.run([sys.executable, "-B", "-c", script, str(self.base),
                                 str(self.root), receipt_id], env=env, capture_output=True,
                                text=True, check=True)
        self.assertEqual(result.stdout.strip(), "ROLLED_BACK")
        self.assertEqual(bundle.resume_rollback(self.root, receipt_id, self.verify), "ROLLED_BACK")
        self.assertTrue(receipt.exists())
        self.assertTrue((self.root / ".bundle.lock").exists())

    def test_resume_rejects_untrusted_or_tampered_receipt(self):
        identifier = bundle.stage(self.root, self.verify)
        preview = bundle.preview_rollback(self.root, identifier, self.verify)
        with patch.object(Path, "unlink", side_effect=OSError("fixture")):
            with self.assertRaises(OSError):
                bundle.rollback(self.root, preview, self.verify)
        receipt = next(self.root.glob(".rollback-*.json"))
        receipt_id = receipt.name[len(".rollback-"):-len(".json")]
        with self.assertRaises(ValueError):
            bundle.resume_rollback(self.root, receipt_id, lambda *args: False)
        receipt.write_text("{}")
        with self.assertRaisesRegex(ValueError, "receipt changed"):
            bundle.resume_rollback(self.root, receipt_id, self.verify)
        self.assertTrue((self.root / "bundles" / identifier / "manifest.json").exists())

    def test_root_authority_symlinks_and_disk_fail_closed(self):
        with self.assertRaisesRegex(ValueError, "outside"):
            bundle.stage(self.base, self.verify)
        with self.assertRaisesRegex(ValueError, "Unverified"):
            bundle.stage(self.root)
        with patch.object(bundle.os, "fstatvfs", return_value=SimpleNamespace(
                f_bavail=1, f_frsize=1, f_blocks=400 * v1.GIB)):
            with self.assertRaisesRegex(ValueError, "disk"):
                bundle.stage(self.root, self.verify)
        (self.root / "bundles").symlink_to(self.base, target_is_directory=True)
        with self.assertRaises(OSError):
            bundle.stage(self.root, self.verify)
        self.assertEqual(self.launcher.read_bytes(), b"unchanged launcher")

    def test_two_concurrent_stages_and_corrupt_doctor(self):
        with ThreadPoolExecutor(max_workers=2) as pool:
            identifiers = list(pool.map(lambda _: bundle.stage(self.root, self.verify), range(2)))
        self.assertEqual(identifiers[0], identifiers[1])
        target = self.root / "bundles" / identifiers[0] / bundle.FILES[0]
        target.write_bytes(b"corrupt")
        report = bundle.doctor(self.root, identifiers[0], "Codex", "1", "config", "tool",
                               verify=self.verify)
        self.assertEqual(report["integrity"], "DEGRADED")
        self.assertEqual(report["activation"], "UNKNOWN")

    def test_consumer_appearing_after_preview_is_rechecked(self):
        identifier = bundle.stage(self.root, self.verify)
        preview = bundle.preview_rollback(self.root, identifier, self.verify)
        calls = 0
        def consumer_appears(action, root, identity):
            nonlocal calls
            calls += 1
            return calls < 3
        with self.assertRaisesRegex(ValueError, "ownership changed"):
            bundle.rollback(self.root, preview, consumer_appears)
        self.assertTrue((self.root / "bundles" / identifier / "manifest.json").exists())

    def test_staged_adapter_uses_its_staged_bridge_offline(self):
        identifier = bundle.stage(self.root, self.verify)
        adapter = self.root / "bundles" / identifier / "adapters/opencode/index.mjs"
        code = ("import {pathToFileURL} from 'node:url';"
                "const m=await import(pathToFileURL(process.argv[1]));"
                "const a=m.createAdapter();await a.permission({effect:'allow'});"
                "console.log(a.records()[0].reason)")
        result = subprocess.run(["node", "--input-type=module", "-e", code, str(adapter)],
                                capture_output=True, text=True, timeout=10)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), "unverified_identity")
        self.assertEqual(self.settings.read_bytes(), b"unchanged settings")


if __name__ == "__main__":
    unittest.main()
