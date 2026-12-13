import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from scripts import guard_maintenance as maintenance
from scripts import resource_guard as v1


class MaintenanceTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name).resolve()
        for item in (patch.object(v1, "HOME", self.root / "home"),
                     patch.object(v1, "STATE", self.root / "home" / "state"),
                     patch.object(v1, "require_verified_transition"),
                     patch.object(tempfile, "tempdir", str(self.root))):
            item.start()
            self.addCleanup(item.stop)
        v1.private_dir(v1.HOME)
        v1.private_dir(v1.STATE)
        (v1.STATE / "heavy.lock").touch(mode=0o600)
        self.run = "a" * 32
        self.project = "b" * 24
        self.scratch = self.root / "engineering-skills-lab" / self.project / v1.token("task") / self.run
        self.scratch.mkdir(parents=True)
        info = self.scratch.stat()
        self.record = {"run": self.run, "project": self.project, "task": "task", "status": "PASS",
                       "scratch": str(self.scratch), "device": info.st_dev, "inode": info.st_ino}
        self.path = v1.STATE / ("run-" + self.run + ".json")
        v1.save(self.path, self.record)
        self.verify = lambda record, path, info: True

    def test_preview_apply_repeat(self):
        candidate = maintenance.preview(self.run, self.verify)
        self.assertTrue(self.scratch.exists())
        self.assertEqual(maintenance.apply(candidate, self.verify), "CLEANED")
        self.assertFalse(self.scratch.exists())
        self.assertTrue(json.loads(self.path.read_text())["cleaned"])
        self.assertEqual(maintenance.apply(candidate, self.verify), "CLEANED")

    def test_preview_does_not_create_missing_lock(self):
        lock = v1.STATE / "heavy.lock"
        lock.unlink()
        before = {p.name: p.read_bytes() for p in v1.STATE.iterdir()}
        with self.assertRaises(FileNotFoundError):
            maintenance.preview(self.run, self.verify)
        self.assertFalse(lock.exists())
        self.assertEqual({p.name: p.read_bytes() for p in v1.STATE.iterdir()}, before)

    def test_apply_requires_launcher_transition(self):
        candidate = maintenance.preview(self.run, self.verify)
        with patch.object(v1, "require_verified_transition", side_effect=ValueError("transition")):
            with self.assertRaisesRegex(ValueError, "transition"):
                maintenance.apply(candidate, self.verify)
        self.assertTrue(self.scratch.exists())

    def test_unverified_retention_and_nonempty_are_preserved(self):
        with self.assertRaisesRegex(ValueError, "unverified"):
            maintenance.preview(self.run)
        with self.assertRaisesRegex(ValueError, "unverified"):
            maintenance.preview(self.run, lambda *args: False)
        (self.scratch / "tracked-or-user-file").write_text("preserve")
        with self.assertRaisesRegex(ValueError, "not empty"):
            maintenance.preview(self.run, self.verify)
        self.assertTrue(self.scratch.exists())

    def test_changed_record_and_symlink_swap_are_rejected(self):
        candidate = maintenance.preview(self.run, self.verify)
        self.record["status"] = "FAIL"
        v1.save(self.path, self.record)
        with self.assertRaisesRegex(ValueError, "stale"):
            maintenance.apply(candidate, self.verify)
        v1.save(self.path, {**self.record, "status": "PASS"})
        target = self.root / "user"
        target.mkdir()
        self.scratch.rmdir()
        self.scratch.symlink_to(target, target_is_directory=True)
        with self.assertRaises(ValueError):
            maintenance.apply(candidate, self.verify)
        self.assertTrue(target.exists())

    def test_consumer_or_retention_change_after_preview(self):
        candidate = maintenance.preview(self.run, self.verify)
        with self.assertRaisesRegex(ValueError, "unverified"):
            maintenance.apply(candidate, lambda *args: False)
        self.assertTrue(self.scratch.exists())

    def test_swap_during_final_verification_cannot_remove_target(self):
        candidate = maintenance.preview(self.run, self.verify)
        target = self.root / "user-target"
        target.mkdir()
        original = self.scratch.with_name("original")
        def swap(record, path, info):
            self.scratch.rename(original)
            self.scratch.symlink_to(target, target_is_directory=True)
            return True
        with self.assertRaisesRegex(ValueError, "identity changed"):
            maintenance.apply(candidate, swap)
        self.assertTrue(target.is_dir())
        self.assertTrue(original.is_dir())

    def test_record_race_and_protected_path_are_preserved(self):
        candidate = maintenance.preview(self.run, self.verify)
        def change_record(record, path, info):
            v1.save(self.path, {**self.record, "status": "FAIL"})
            return True
        with self.assertRaisesRegex(ValueError, "Record changed"):
            maintenance.apply(candidate, change_record)
        self.assertTrue(self.scratch.exists())
        v1.save(self.path, {**self.record, "scratch": str(self.root / "test" / "coverage")})
        with self.assertRaisesRegex(ValueError, "path mismatch"):
            maintenance.preview(self.run, self.verify)


if __name__ == "__main__":
    unittest.main()
