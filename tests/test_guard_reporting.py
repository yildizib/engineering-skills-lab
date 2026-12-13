import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from scripts import guard_reporting as reporting
from scripts import resource_guard as v1


class ReportingTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        home = Path(self.temp.name).resolve()
        self.root = home / "decision-logs"
        self.root.mkdir(mode=0o700)
        p = patch.object(v1, "HOME", home)
        p.start()
        self.addCleanup(p.stop)
        transition = patch.object(v1, "require_verified_transition")
        transition.start()
        self.addCleanup(transition.stop)

    def test_redacted_summary_and_unknown_vs_measured(self):
        self.assertTrue(reporting.record(self.root, "DENY", "disk"))
        self.assertTrue(reporting.record(self.root, "ALLOW", "policy", "measured", 12))
        logs = list(self.root.glob("decision-*.json"))
        self.assertEqual(len(logs), 2)
        self.assertNotIn(str(self.root), "".join(p.read_text() for p in logs))
        self.assertEqual(reporting.summary(self.root)["DENY"], 1)
        with self.assertRaises(ValueError):
            reporting.record(self.root, "DENY", "/private/secret")
        with self.assertRaises(ValueError):
            reporting.record(self.root, "ALLOW", "policy", "unknown", 1)

    def test_explicit_age_rotation_preserves_other_evidence_and_repeats(self):
        reporting.record(self.root, "DENY", "disk")
        decision = next(self.root.glob("decision-*.json"))
        evidence = self.root / "resource-ownership.json"
        evidence.write_text("retain")
        now = 2_000_000
        os.utime(decision, (now - reporting.MAX_AGE, now - reporting.MAX_AGE))
        with self.assertRaises(ValueError):
            reporting.rotate(self.root, now=now)
        self.assertTrue(decision.exists())
        result = reporting.rotate(self.root, verify=lambda root: True, now=now)
        self.assertEqual(result["removed"], 1)
        self.assertEqual(reporting.rotate(self.root, verify=lambda root: True, now=now)["removed"], 0)
        self.assertEqual(evidence.read_text(), "retain")

    def test_size_limit_and_observe_never_rotates(self):
        with patch.object(reporting, "MAX_BYTES", 200):
            self.assertTrue(reporting.record(self.root, "DENY", "disk"))
            self.assertTrue(reporting.record(self.root, "DENY", "disk"))
            self.assertFalse(reporting.record(self.root, "DENY", "disk"))
            self.assertEqual(len(list(self.root.glob("decision-*.json"))), 2)
            with patch.object(reporting, "MAX_BYTES", 80):
                self.assertEqual(reporting.rotate(self.root, verify=lambda root: True)["removed"], 2)

    def test_symlink_and_future_timestamp_fail_closed(self):
        target = self.root / "ownership.json"
        target.write_text("preserve")
        fake = self.root / ("decision-" + "a" * 32 + ".json")
        fake.symlink_to(target)
        with self.assertRaisesRegex(ValueError, "Unverifiable"):
            reporting.rotate(self.root, verify=lambda root: True)
        self.assertEqual(target.read_text(), "preserve")
        fake.unlink()
        reporting.record(self.root, "DENY", "disk")
        with self.assertRaisesRegex(ValueError, "Future"):
            reporting.rotate(self.root, verify=lambda root: True, now=1)

    def test_root_and_forged_log_are_fail_closed(self):
        with self.assertRaisesRegex(ValueError, "root"):
            reporting.record(self.root.parent, "DENY", "disk")
        self.root.chmod(0o755)
        with self.assertRaisesRegex(ValueError, "private"):
            reporting.record(self.root, "DENY", "disk")
        self.root.chmod(0o700)
        fake = self.root / ("decision-" + "a" * 32 + ".json")
        fake.write_text('{"acceptance":"must be preserved"}')
        with self.assertRaisesRegex(ValueError, "Invalid decision"):
            reporting.rotate(self.root, verify=lambda root: True)
        self.assertTrue(fake.exists())

    def test_rotation_requires_launcher_transition(self):
        reporting.record(self.root, "DENY", "disk")
        with patch.object(v1, "require_verified_transition", side_effect=ValueError("transition")):
            with self.assertRaisesRegex(ValueError, "transition"):
                reporting.rotate(self.root, verify=lambda root: True)
        self.assertEqual(len(list(self.root.glob("decision-*.json"))), 1)

    def test_symlinked_log_root_is_rejected(self):
        other = self.root.parent / "other"
        other.mkdir()
        self.root.rmdir()
        self.root.symlink_to(other, target_is_directory=True)
        with self.assertRaises(OSError):
            reporting.record(self.root, "DENY", "disk")
        self.assertEqual(list(other.iterdir()), [])


if __name__ == "__main__":
    unittest.main()
