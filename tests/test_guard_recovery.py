import json
import fcntl
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from scripts import guard_recovery as recovery
from scripts.guard_governance import AgentSlots
from scripts import resource_guard as v1


def proof(status):
    return lambda *args: (status, "f" * 64)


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

    def test_verified_owner_transitions_and_replay_keep_charges(self):
        run_id = "a" * 64
        path = self.write("v2-run-" + run_id + ".json",
                          {"version": 1, "request": run_id, "status": "UNKNOWN", "owner_pid": 123})
        ledger = self.write("v2-budget-" + "b" * 64 + ".json",
                            {"charged": 42, "requests": {"x": 42}})
        original = ledger.read_bytes()
        with patch.object(v1, "require_verified_transition"):
            self.assertEqual(recovery.reconcile("v2-run", run_id, lambda *args: None)["status"],
                             "UNKNOWN")
            self.assertEqual(json.loads(path.read_text())["status"], "UNKNOWN")
            self.assertEqual(recovery.reconcile("v2-run", run_id, proof("FAIL"))["reason"],
                             "reconciled")
            self.assertEqual(recovery.reconcile("v2-run", run_id, proof("FAIL"))["reason"],
                             "already_reconciled")
            with self.assertRaisesRegex(ValueError, "Conflicting"):
                recovery.reconcile("v2-run", run_id, proof("PASS"))
        self.assertEqual(ledger.read_bytes(), original)

    def test_v1_and_capacity_reconcile_only_with_proof(self):
        rid, cid = "c" * 32, "d" * 32
        run = self.write("run-" + rid + ".json", {"run": rid, "pid": 123, "status": "RUNNING"})
        capacity = self.write("capacity-" + cid + ".json",
                              {"id": cid, "owner_pid": 123, "kind": "light",
                               "devices": {"1": 10}, "status": "UNKNOWN"})
        with patch.object(v1, "require_verified_transition"):
            self.assertEqual(recovery.reconcile("run", rid, proof("PASS"))["status"], "PASS")
            self.assertEqual(recovery.reconcile("capacity", cid, lambda *args: None)["status"],
                             "UNKNOWN")
            self.assertEqual(recovery.reconcile("capacity", cid, proof("CLOSED"))["status"],
                             "CLOSED")
        self.assertEqual(json.loads(run.read_text())["status"], "PASS")
        self.assertEqual(json.loads(capacity.read_text())["status"], "CLOSED")

    def test_legacy_output_recovery_cannot_rewrite_evidence_bound_record(self):
        identifier = "a" * 32
        path = self.write("run-" + identifier + ".json",
                          {"run": identifier, "pid": 123, "status": "UNKNOWN", "unverified": True})
        original = path.read_bytes()
        with patch.object(v1, "require_verified_transition"):
            with self.assertRaisesRegex(ValueError, "evidence-preserving"):
                recovery.reconcile("run", identifier, proof("FAIL"))
        self.assertEqual(path.read_bytes(), original)

    def test_missing_identity_changed_record_and_transition_gate_fail_closed(self):
        rid = "e" * 32
        path = self.write("run-" + rid + ".json", {"run": rid, "status": "UNKNOWN"})
        with self.assertRaisesRegex(ValueError, "transition"):
            recovery.reconcile("run", rid, proof("FAIL"))
        with patch.object(v1, "require_verified_transition"):
            self.assertEqual(recovery.reconcile("run", rid, proof("FAIL"))["reason"],
                             "missing_owner_identity")
            path.write_text(json.dumps({"run": rid, "status": "UNKNOWN", "pid": 123}))
            def mutate(kind, record):
                path.write_text(json.dumps({**record, "status": "RUNNING"}))
                return ("FAIL", "f" * 64)
            with self.assertRaisesRegex(ValueError, "changed"):
                recovery.reconcile("run", rid, mutate)
            self.assertEqual(json.loads(path.read_text())["status"], "RUNNING")
            def replace_identical(kind, record):
                v1.save(path, record)
                return ("FAIL", "f" * 64)
            with self.assertRaisesRegex(ValueError, "changed"):
                recovery.reconcile("run", rid, replace_identical)
            self.assertEqual(json.loads(path.read_text())["status"], "RUNNING")

    def test_slots_transition_through_owner_and_repeat(self):
        slots = AgentSlots(self.root / "slots.db")
        identifier = slots.reserve("project", "tree", verify=lambda *args: True)
        slots.transition(identifier, "UNKNOWN", verify=lambda *args: True)
        with patch.object(v1, "require_verified_transition"):
            with self.assertRaises(ValueError):
                recovery.reconcile_slot(slots, identifier, verify=lambda *args: False)
            self.assertEqual(recovery.reconcile_slot(
                slots, identifier, verify=lambda *args: True)["status"], "CLOSED")
            self.assertEqual(recovery.reconcile_slot(
                slots, identifier, verify=lambda *args: True)["status"], "CLOSED")

    def test_interrupted_save_is_idempotent_and_busy_lock_preserves_record(self):
        rid = "a" * 32
        path = self.write("run-" + rid + ".json", {"run": rid, "pid": 42, "status": "UNKNOWN"})
        real_save = v1.save
        def interrupted(path, record):
            real_save(path, record)
            raise OSError("interrupted after replacement")
        fd = os.open(self.state / "heavy.lock", os.O_RDWR)
        try:
            fcntl.flock(fd, fcntl.LOCK_EX)
            with patch.object(v1, "require_verified_transition"):
                with self.assertRaises(BlockingIOError):
                    recovery.reconcile("run", rid, proof("FAIL"))
            self.assertEqual(json.loads(path.read_text())["status"], "UNKNOWN")
        finally:
            os.close(fd)
        with patch.object(v1, "require_verified_transition"):
            with patch.object(v1, "save", side_effect=interrupted):
                with self.assertRaises(OSError):
                    recovery.reconcile("run", rid, proof("FAIL"))
            self.assertEqual(recovery.reconcile("run", rid, proof("FAIL"))["reason"],
                             "already_reconciled")
        self.assertEqual(json.loads(path.read_text())["recovery_evidence"], "f" * 64)


if __name__ == "__main__":
    unittest.main()
