import json
import fcntl
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from scripts import guard_recovery as recovery
from scripts import resource_guard as v1


class RecoveryTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.state = self.root / "state"
        self.state.mkdir()
        (self.state / "heavy.lock").touch()
        p = patch.object(v1, "STATE", self.state)
        p.start()
        self.addCleanup(p.stop)

    def write(self, name, data):
        path = self.state / name
        path.write_text(json.dumps(data))
        return path

    def test_inventory_preserves_open_records_and_charges(self):
        run = self.write("v2-run-" + "a" * 64 + ".json",
                         {"status": "UNKNOWN", "owner_pid": 999999})
        budget = self.write("v2-budget-" + "b" * 64 + ".json",
                            {"charged": 42, "requests": {"x": 42}})
        self.write("capacity-" + "c" * 32 + ".json", {"status": "ACTIVE"})
        self.write("resource-" + "d" * 24 + ".json", {"status": "RETAINED"})
        before = (run.read_bytes(), budget.read_bytes())
        result = recovery.inventory(observe=lambda kind, record: "STOPPED_VERIFIED")
        self.assertEqual(len(result["records"]), 4)
        self.assertIn("owner_transition_required", [item["reason"] for item in result["records"]])
        self.assertIn("charge_retained", [item["reason"] for item in result["records"]])
        self.assertEqual((run.read_bytes(), budget.read_bytes()), before)
        self.assertEqual(recovery.inventory(observe=lambda *args: "STOPPED_VERIFIED"), result)

    def test_unknown_corrupt_and_active_are_not_inferred_dead(self):
        bad = self.state / ("run-" + "a" * 32 + ".json")
        bad.write_text("{")
        self.write("v2-run-" + "b" * 64 + ".json", {"status": "RUNNING", "pid": 1})
        result = recovery.inventory(observe=lambda kind, record: "LIVE")
        self.assertEqual({item["reason"] for item in result["records"]},
                         {"unverifiable_record", "consumer_active"})
        result = recovery.inventory()
        self.assertIn("owner_reconciliation_required", [x["reason"] for x in result["records"]])

    def test_busy_lock_limit_and_symlink(self):
        os.symlink(self.state / "heavy.lock", self.state / ("run-" + "a" * 32 + ".json"))
        self.assertIn("unverifiable_record", [x["reason"] for x in recovery.inventory()["records"]])
        self.assertTrue(recovery.inventory(limit=1)["truncated"])
        fd = os.open(self.state / "heavy.lock", os.O_RDWR)
        try:
            fcntl.flock(fd, fcntl.LOCK_EX)
            self.assertEqual(recovery.inventory()["status"], "BUSY")
        finally:
            os.close(fd)
        with self.assertRaises(ValueError):
            recovery.inventory(limit=0)


if __name__ == "__main__":
    unittest.main()
