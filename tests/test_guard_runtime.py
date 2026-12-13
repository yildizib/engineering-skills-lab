import argparse
from dataclasses import replace
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

from scripts import guard_contract as contract
from scripts import guard_runtime as runtime
from scripts import resource_guard as v1


class RuntimeBoundary(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()
        self.home = self.root / "lab"
        for item in (patch.object(v1, "HOME", self.home),
                     patch.object(v1, "STATE", self.home / "state"),
                     patch.object(v1, "require_verified_transition"),
                     patch.object(tempfile, "tempdir", str(self.root))):
            item.start()
            self.addCleanup(item.stop)
        usage = patch.object(v1.shutil, "disk_usage")
        self.disk = usage.start()
        self.addCleanup(usage.stop)
        self.disk.return_value = argparse.Namespace(total=400 * v1.GIB, free=100 * v1.GIB)
        fd_usage = patch.object(runtime, "_disk_usage_fd", return_value=(400 * v1.GIB, 100 * v1.GIB))
        self.fd_disk = fd_usage.start()
        self.addCleanup(fd_usage.stop)
        identity = contract.Identity("project", "parent", "developer", "candidate", "gate", True)
        self.request = contract.Request(
            1, "one", "ask", "", identity, operation="download",
            operation_verified=True, target="fixture", target_version="1", target_verified=True,
            requested_bytes=600_000_000,
        )
        self.marker = self.root / "marker"
        self.command = [sys.executable, "-c",
                        "from pathlib import Path; Path(%r).write_text('once')" % str(self.marker)]

    def execute(self, request=None, **options):
        options.setdefault("verify_request", lambda request, command: True)
        options.setdefault("verify_no_handoff", lambda command: True)
        options.setdefault("verify_quiescent", lambda identity, observation: True)
        return runtime.run(request or self.request, self.command, 1, **options)

    def test_no_authority_or_native_denial_cannot_execute(self):
        result = runtime.run(self.request, self.command, 1)
        self.assertEqual(result["reason"], "missing_trusted_request_or_command")
        self.assertEqual(runtime.run(self.request, self.command, 1,
                                     verify_request=lambda *args: True)["reason"],
                         "unverified_process_containment")
        self.assertEqual(self.execute(verify_request=lambda request, command: False)["reason"],
                         "untrusted_request_evidence")
        self.assertEqual(self.execute(replace(self.request, native_permission="deny"))["reason"],
                         "native_denial")
        self.assertFalse(self.marker.exists())

    def test_unverified_transition_blocks_before_execution(self):
        with patch.object(v1, "require_verified_transition",
                          side_effect=ValueError("unverified")):
            result = self.execute()
        self.assertEqual(result["reason"], "unverified_launcher_transition")
        self.assertFalse(self.marker.exists())
        self.assertFalse(self.home.exists())

    def test_verified_fixture_runs_once_and_duplicate_cannot_run_again(self):
        result = self.execute()
        self.assertEqual((result["exit_code"], result["process_state"]), (0, "PASS"))
        self.assertEqual(self.marker.read_text(), "once")
        self.assertEqual(self.execute()["reason"], "duplicate_request")

    def test_budget_accumulates_across_requests_and_approval_is_single_use(self):
        self.assertEqual(self.execute()["decision"], "ALLOW")
        second = replace(self.request, request_id="two", requested_bytes=400_000_000)
        self.assertEqual(self.execute(second)["decision"], "ALLOW")
        third = replace(self.request, request_id="three", requested_bytes=1)
        self.assertEqual(self.execute(third)["decision"], "REQUIRE_APPROVAL")
        fake_approval = contract.Approval("project", "parent", "download", "fixture", "1",
                                         1, int(time.time()) + 100, "fixture-approval", "user", 1)
        verify = lambda approval: True  # Fixture verifier, not a user approval.
        self.assertEqual(self.execute(third, approval=fake_approval, now=1,
                                      verify_user_approval=verify)["decision"], "ALLOW")
        fourth = replace(third, request_id="four")
        self.assertEqual(self.execute(fourth, approval=fake_approval, now=1,
                                      verify_user_approval=verify)["reason"],
                         "approval_already_consumed")

    def test_planning_timestamp_cannot_authorize_expired_approval(self):
        request = replace(self.request, requested_bytes=1_000_000_001)
        approval = contract.Approval("project", "parent", "download", "fixture", "1",
                                     request.requested_bytes, int(time.time()) - 1,
                                     "expired", "user", 1)
        result = self.execute(request, approval=approval, now=1,
                              verify_user_approval=lambda approval: True)
        self.assertEqual(result["decision"], "REQUIRE_APPROVAL")
        self.assertFalse(self.marker.exists())
        self.assertFalse(list(v1.STATE.glob("v2-budget-*")))

    def test_approval_expiring_during_preflight_is_not_consumed(self):
        request = replace(self.request, requested_bytes=1_000_000_001)
        approval = contract.Approval("project", "parent", "download", "fixture", "1",
                                     request.requested_bytes, 150, "fixture", "user", 1)
        with patch.object(runtime.time, "time", side_effect=[100, 150]):
            result = self.execute(request, approval=approval, now=1,
                                  verify_user_approval=lambda approval: True)
        self.assertEqual(result["decision"], "REQUIRE_APPROVAL")
        self.assertFalse(self.marker.exists())
        self.assertFalse(list(v1.STATE.glob("v2-budget-*")))

    def test_approval_expiring_during_verification_is_not_consumed(self):
        request = replace(self.request, requested_bytes=1_000_000_001)
        approval = contract.Approval("project", "parent", "download", "fixture", "1",
                                     request.requested_bytes, 150, "fixture", "user", 1)
        with patch.object(runtime.time, "time", side_effect=[100, 100, 150]):
            result = self.execute(request, approval=approval,
                                  verify_user_approval=lambda approval: True)
        self.assertEqual(result["decision"], "REQUIRE_APPROVAL")
        self.assertFalse(self.marker.exists())
        self.assertFalse(list(v1.STATE.glob("v2-budget-*")))

    def test_approval_expiring_during_persistence_does_not_launch_or_consume(self):
        request = replace(self.request, requested_bytes=1_000_000_001)
        approval = contract.Approval("project", "parent", "download", "fixture", "1",
                                     request.requested_bytes, 150, "fixture", "user", 1)
        clock = [100]
        original_save = v1.save
        def save(path, value):
            original_save(path, value)
            if path.name.startswith("v2-run-") and value.get("status") == "RUNNING":
                clock[0] = 150
        with patch.object(runtime.time, "time", side_effect=lambda: clock[0]), \
             patch.object(v1, "save", side_effect=save):
            result = self.execute(request, approval=approval,
                                  verify_user_approval=lambda approval: True)
        self.assertEqual(result["decision"], "REQUIRE_APPROVAL")
        self.assertFalse(self.marker.exists())
        ledger = json.loads(next(v1.STATE.glob("v2-budget-*")).read_text())
        self.assertEqual((ledger["charged"], ledger["requests"], ledger["approvals"]),
                         (0, {runtime.key(request.request_id): 0}, []))
        record = json.loads(next(v1.STATE.glob("v2-run-*")).read_text())
        self.assertEqual((record["status"], record["launched"]), ("FAIL", False))
        self.assertEqual(self.execute(request, approval=approval,
                                      verify_user_approval=lambda approval: True)["reason"],
                         "duplicate_request")

    def test_target_swap_during_sample_never_launches(self):
        target = self.root / "disk-target"
        target.mkdir()
        original = target.stat()
        def swap(fd):
            info = os.fstat(fd)
            self.assertEqual((info.st_dev, info.st_ino), (original.st_dev, original.st_ino))
            target.rename(self.root / "original-target")
            target.mkdir()
            return (400 * v1.GIB, 100 * v1.GIB)
        self.fd_disk.side_effect = swap
        with patch.object(runtime.Path, "cwd", return_value=target):
            result = self.execute()
        self.assertEqual(result["reason"], "disk_target_unverified")
        self.assertFalse(self.marker.exists())
        self.assertFalse(list(v1.STATE.glob("v2-budget-*")))

    def test_target_swap_after_persistence_refunds_without_launch(self):
        target = self.root / "disk-target"
        target.mkdir()
        original_save = v1.save
        def save(path, value):
            original_save(path, value)
            if path.name.startswith("v2-run-") and value.get("status") == "RUNNING":
                target.rename(self.root / "original-target")
                target.mkdir()
        with patch.object(runtime.Path, "cwd", return_value=target), \
             patch.object(v1, "save", side_effect=save):
            result = self.execute()
        self.assertEqual(result["reason"], "disk_target_changed")
        self.assertFalse(self.marker.exists())
        ledger = json.loads(next(v1.STATE.glob("v2-budget-*")).read_text())
        self.assertEqual(ledger["charged"], 0)
        record = json.loads(next(v1.STATE.glob("v2-run-*")).read_text())
        self.assertEqual((record["status"], record["launched"]), ("FAIL", False))

    def test_final_approval_verifier_cannot_swap_target(self):
        target = self.root / "disk-target"
        target.mkdir()
        request = replace(self.request, requested_bytes=1_000_000_001)
        approval = contract.Approval("project", "parent", "download", "fixture", "1",
                                     request.requested_bytes, int(time.time()) + 100,
                                     "fixture", "user", 1)
        calls = []
        def verify(value):
            calls.append(value)
            if len(calls) == 3:
                target.rename(self.root / "original-target")
                target.mkdir()
            return True
        with patch.object(runtime.Path, "cwd", return_value=target):
            result = self.execute(request, approval=approval, verify_user_approval=verify)
        self.assertEqual(len(calls), 3)
        self.assertEqual(result["reason"], "disk_target_changed")
        self.assertFalse(self.marker.exists())
        self.assertEqual(json.loads(next(v1.STATE.glob("v2-budget-*")).read_text())["charged"], 0)

    def test_approval_expiry_after_last_target_recheck_blocks_dispatch(self):
        request = replace(self.request, requested_bytes=1_000_000_001)
        approval = contract.Approval("project", "parent", "download", "fixture", "1",
                                     request.requested_bytes, 150, "fixture", "user", 1)
        clock, verified = [100], []
        check = runtime._check_target
        def verify(value):
            verified.append(value)
            return True
        def check_and_expire(target):
            check(target)
            if len(verified) == 3:
                clock[0] = 150
        with patch.object(runtime.time, "time", side_effect=lambda: clock[0]), \
             patch.object(runtime, "_check_target", side_effect=check_and_expire):
            result = self.execute(request, approval=approval, verify_user_approval=verify)
        self.assertEqual(result["decision"], "REQUIRE_APPROVAL")
        self.assertFalse(self.marker.exists())
        self.assertEqual(json.loads(next(v1.STATE.glob("v2-budget-*")).read_text())["charged"], 0)

    def test_disk_denial_does_not_charge_budget_or_launch(self):
        self.fd_disk.return_value = (512 * v1.GIB, 25 * v1.GIB)
        self.assertEqual(self.execute()["reason"], "disk_budget")
        self.assertFalse(self.marker.exists())
        self.assertFalse(list(v1.STATE.glob("v2-budget-*")))

    def test_disk_reserve_equality_passes_and_one_byte_less_fails(self):
        self.disk.return_value = argparse.Namespace(total=400 * v1.GIB, free=26 * v1.GIB)
        self.assertTrue(v1.preflight(6, [], download=True)["allowed"])
        self.disk.return_value = argparse.Namespace(total=400 * v1.GIB, free=26 * v1.GIB - 1)
        self.assertFalse(v1.preflight(6, [], download=True)["allowed"])

    def test_unknown_completion_and_timeout_keep_budget_and_block_next_run(self):
        result = self.execute(verify_quiescent=None)
        self.assertEqual(result["decision"], "UNKNOWN")
        with self.assertRaisesRegex(ValueError, "reconciliation"):
            self.execute(replace(self.request, request_id="two"))
        records = list(v1.STATE.glob("v2-run-*"))
        self.assertEqual(json.loads(records[0].read_text())["status"], "UNKNOWN")
        ledger = json.loads(next(v1.STATE.glob("v2-budget-*")).read_text())
        self.assertEqual(ledger["charged"], 600_000_000)

    def test_timeout_preserves_unknown_record(self):
        slow = [sys.executable, "-c", "import time; time.sleep(2)"]
        result = runtime.run(self.request, slow, 1, timeout=0.05,
                             verify_request=lambda request, command: True,
                             verify_no_handoff=lambda command: True)
        self.assertEqual(result["reason"], "timeout")
        self.assertEqual(json.loads(next(v1.STATE.glob("v2-run-*")).read_text())["status"],
                         "UNKNOWN")

    def test_disk_exhaustion_cancels_real_owned_worker_and_retains_charge(self):
        worker = [sys.executable, "-c",
                  "from pathlib import Path;import time;Path(%r).write_text('ready');time.sleep(10)"
                  % str(self.marker)]
        safe = (400 * v1.GIB, 100 * v1.GIB)
        low = (400 * v1.GIB, 19 * v1.GIB)
        self.fd_disk.side_effect = lambda fd: low if self.marker.exists() else safe
        result = runtime.run(self.request, worker, 1, timeout=5,
                             verify_request=lambda *args: True,
                             verify_no_handoff=lambda command: True)
        self.assertEqual(result["reason"], "disk_limit")
        record = json.loads(next(v1.STATE.glob("v2-run-*")).read_text())
        self.assertEqual(record["status"], "UNKNOWN")
        self.assertEqual(record["observation"]["reason"], "child_reaped_descendants_unverified")
        with self.assertRaises(ProcessLookupError):
            os.kill(record["child_pid"], 0)
        self.assertEqual(json.loads(next(v1.STATE.glob("v2-budget-*")).read_text())["charged"],
                         600_000_000)
        with self.assertRaisesRegex(ValueError, "reconciliation"):
            self.execute(replace(self.request, request_id="later"))

    def test_unknown_disk_capacity_cancels_real_owned_worker(self):
        worker = [sys.executable, "-c",
                  "from pathlib import Path;import time;Path(%r).write_text('ready');time.sleep(10)"
                  % str(self.marker)]
        safe = (400 * v1.GIB, 100 * v1.GIB)
        def disk(fd):
            if self.marker.exists():
                raise OSError("fixture capacity unavailable")
            return safe
        self.fd_disk.side_effect = disk
        result = runtime.run(self.request, worker, 1, timeout=5,
                             verify_request=lambda *args: True,
                             verify_no_handoff=lambda command: True)
        self.assertEqual(result["reason"], "disk_unknown")
        record = json.loads(next(v1.STATE.glob("v2-run-*")).read_text())
        self.assertEqual(record["status"], "UNKNOWN")
        self.assertEqual(record["observation"]["reason"], "child_reaped_descendants_unverified")

    def test_live_descendant_prevents_completion_despite_fixture_callback(self):
        child = ("import subprocess,sys,time\n"
                 "subprocess.Popen([sys.executable,'-c','import time; time.sleep(0.6)'])\n"
                 "time.sleep(0.05)\n")
        try:
            result = runtime.run(self.request, [sys.executable, "-c", child], 1,
                                 verify_request=lambda *args: True,
                                 verify_no_handoff=lambda command: True,
                                 verify_quiescent=lambda identity, observation: True)
            self.assertEqual(result["process_state"], "UNKNOWN")
            record = json.loads(next(v1.STATE.glob("v2-run-*")).read_text())
            self.assertEqual(record["observation"]["status"], "LIVE")
        finally:
            time.sleep(0.7)  # Let this disposable, non-detached child finish.

    def test_legacy_lock_contends_across_processes(self):
        env = dict(os.environ, ENGINEERING_SKILLS_LAB_HOME=str(self.home),
                   PYTHONDONTWRITEBYTECODE="1")
        command = [sys.executable, "-c",
                   "from scripts import resource_guard as g\n"
                   "with g.reservation(): print('unexpected')"]
        with v1.reservation():
            result = subprocess.run(command, env=env, capture_output=True, text=True, timeout=10)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Another heavy operation is active", result.stderr)
        self.assertEqual((v1.STATE / "heavy.lock").stat().st_nlink, 1)

    def test_inherited_lock_survives_owner_death_until_child_exits(self):
        env = dict(os.environ, ENGINEERING_SKILLS_LAB_HOME=str(self.home),
                   PYTHONDONTWRITEBYTECODE="1")
        child = "import time; print('ready',flush=True); time.sleep(1.5)"
        owner = ("import subprocess,sys\nfrom scripts import resource_guard as g\n"
                 "with g.reservation() as fd:\n"
                 " p=subprocess.Popen([sys.executable,'-c',%r],pass_fds=(fd,))\n"
                 " p.wait()\n") % child
        process = subprocess.Popen([sys.executable, "-c", owner], env=env,
                                   stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        try:
            self.assertEqual(process.stdout.readline().strip(), "ready")
            inode = (v1.STATE / "heavy.lock").stat().st_ino
            process.kill()
            process.wait(timeout=5)
            with self.assertRaisesRegex(ValueError, "Another heavy operation"):
                with v1.reservation():
                    self.fail("Child still owns the inherited lock")
            process.communicate(timeout=5)
            with v1.reservation():
                self.assertEqual((v1.STATE / "heavy.lock").stat().st_ino, inode)
        finally:
            if process.poll() is None:
                process.kill()
            process.communicate(timeout=5)

    def test_corrupt_ledger_and_unfinished_legacy_record_fail_closed(self):
        self.execute()
        ledger = next(v1.STATE.glob("v2-budget-*"))
        ledger.write_text("{")
        with self.assertRaises(ValueError):
            self.execute(replace(self.request, request_id="two"))
        ledger.unlink()
        (v1.STATE / "run-fixture.json").write_text('{"status":"RUNNING"}')
        with self.assertRaisesRegex(ValueError, "reconciliation"):
            self.execute(replace(self.request, request_id="two"))

    def test_invalid_parameters_do_not_launch(self):
        self.assertEqual(runtime.run(self.request, self.command, 0,
                                     verify_request=lambda *args: True,
                                     verify_no_handoff=lambda command: True)["reason"], "invalid_peak")
        self.assertEqual(self.execute(timeout=float("nan"))["reason"], "invalid_timeout")
        self.assertEqual(self.execute(replace(self.request, requested_bytes=None))["reason"],
                         "unknown_or_invalid_cost")
        self.assertFalse(self.marker.exists())

    def test_launch_failure_preserves_charge_and_unresolved_record(self):
        command = [str(self.root / "missing-executable")]
        with self.assertRaises(FileNotFoundError):
            runtime.run(self.request, command, 1, verify_request=lambda *args: True,
                        verify_no_handoff=lambda command: True)
        self.assertEqual(json.loads(next(v1.STATE.glob("v2-run-*")).read_text())["status"],
                         "UNKNOWN")
        self.assertEqual(json.loads(next(v1.STATE.glob("v2-budget-*")).read_text())["charged"],
                         600_000_000)


if __name__ == "__main__":
    unittest.main()
