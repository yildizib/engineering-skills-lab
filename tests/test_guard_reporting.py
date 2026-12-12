import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from scripts import guard_reporting as reporting


class ReportingTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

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


if __name__ == "__main__":
    unittest.main()
