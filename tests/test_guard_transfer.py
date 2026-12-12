from dataclasses import replace
import errno
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from scripts import guard_contract as contract
from scripts import guard_runtime as runtime
from scripts import guard_transfer as transfer
from scripts import resource_guard as v1

REAL_SPACE = transfer._space


class TransferTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()
        self.home = self.root / "lab"
        for item in (patch.object(v1, "HOME", self.home),
                     patch.object(v1, "STATE", self.home / "state"),
                     patch.object(v1, "require_verified_transition"),
                     patch.object(transfer, "_space", return_value=True)):
            item.start()
            self.addCleanup(item.stop)
        identity = contract.Identity("project", "parent", "developer", "candidate", "gate", True)
        self.request = contract.Request(
            1, "one", "ask", "", identity, operation="download",
            operation_verified=True, target="fixture", target_version="1",
            target_verified=True, requested_bytes=10,
        )
        self.counter = 0

    def pair(self, content):
        self.counter += 1
        source = self.root / ("source-" + str(self.counter))
        destination = self.root / ("destination-" + str(self.counter))
        source.write_bytes(content)
        destination.write_bytes(b"")
        read_fd = os.open(source, os.O_RDONLY)
        write_fd = os.open(destination, os.O_WRONLY)
        self.addCleanup(os.close, read_fd)
        self.addCleanup(os.close, write_fd)
        return (read_fd, write_fd), destination

    def run_transfer(self, pairs, request=None, **kwargs):
        kwargs.setdefault("verify_request", lambda request, descriptors: True)
        kwargs.setdefault("verify_descriptors", lambda request, descriptors: True)
        return transfer.transfer(request or self.request, pairs, **kwargs)

    def ledger(self):
        return json.loads(next(v1.STATE.glob("v2-budget-*.json")).read_text())

    def test_actual_file_descriptors_are_counted_settled_and_replay_denied(self):
        pair, destination = self.pair(b"abcd")
        result = self.run_transfer([pair])
        self.assertEqual((result["reason"], result["transferred_bytes"]), ("complete", 4))
        self.assertEqual(destination.read_bytes(), b"abcd")
        self.assertEqual(self.ledger()["charged"], 4)
        self.assertEqual(self.run_transfer([pair])["reason"], "duplicate_request")
        self.assertEqual(self.ledger()["charged"], 4)

    def test_local_eagain_does_not_masquerade_as_network_retry(self):
        first, first_output = self.pair(b"abcd")
        second, second_output = self.pair(b"abcd")
        real_read = os.read
        calls = 0

        def read(fd, size):
            nonlocal calls
            if fd == first[0]:
                calls += 1
                if calls == 1:
                    return real_read(fd, min(size, 2))
                raise BlockingIOError(errno.EAGAIN, "fixture transient")
            return real_read(fd, size)

        with patch.object(transfer.os, "read", side_effect=read):
            result = self.run_transfer([first, second])
        self.assertEqual((result["attempts"], result["transferred_bytes"]), (1, 2))
        self.assertEqual(result["reason"], "read_failure")
        self.assertEqual(first_output.read_bytes(), b"ab")
        self.assertEqual(second_output.read_bytes(), b"")
        self.assertEqual(self.ledger()["charged"], 2)

    def test_local_failure_stops_before_additional_attempt(self):
        first, _ = self.pair(b"abcd")
        second, _ = self.pair(b"abcd")
        real_read = os.read
        calls = 0

        def read(fd, size):
            nonlocal calls
            if fd == first[0]:
                calls += 1
                if calls == 1:
                    return real_read(fd, min(size, 2))
                raise BlockingIOError(errno.EAGAIN, "fixture transient")
            return real_read(fd, size)

        with patch.object(transfer.os, "read", side_effect=read):
            result = self.run_transfer([first, second], replace(self.request, requested_bytes=5))
        self.assertEqual((result["reason"], result["transferred_bytes"]), ("read_failure", 2))
        self.assertEqual(self.ledger()["charged"], 2)

    def test_partial_write_failure_charges_each_read_byte_once(self):
        pair, destination = self.pair(b"abcd")
        real_write = os.write
        calls = 0

        def write(fd, data):
            nonlocal calls
            calls += 1
            if calls == 1:
                return real_write(fd, data[:2])
            raise OSError(errno.EIO, "fixture write failure")

        with patch.object(transfer.os, "write", side_effect=write):
            result = self.run_transfer([pair])
        self.assertEqual((result["reason"], result["transferred_bytes"]), ("write_failure", 4))
        self.assertEqual(destination.read_bytes(), b"ab")
        self.assertEqual(self.ledger()["charged"], 4)

    def test_local_errors_do_not_retry(self):
        first, _ = self.pair(b"a")
        second, _ = self.pair(b"b")
        for failure, request_id in (
            (BlockingIOError(errno.EAGAIN, "transient"), "eagain"),
            (OSError(errno.EACCES, "deterministic"), "access"),
        ):
            with self.subTest(request_id=request_id):
                request = replace(self.request, request_id=request_id)
                read = os.read
                def fail_source(fd, size):
                    if fd == first[0]:
                        raise failure
                    return read(fd, size)
                with patch.object(transfer.os, "read", side_effect=fail_source):
                    result = self.run_transfer([first, second], request)
                self.assertEqual((result["reason"], result["attempts"]), ("read_failure", 1))

    def test_local_failures_never_auto_retry(self):
        pairs = [self.pair(b"a")[0] for _ in range(3)]
        read = os.read
        def fail_source(fd, size):
            if fd == pairs[0][0]:
                raise BlockingIOError(errno.EAGAIN, "transient")
            return read(fd, size)
        with patch.object(transfer.os, "read", side_effect=fail_source):
            result = self.run_transfer(pairs)
        self.assertEqual((result["attempts"], result["transferred_bytes"]), (1, 0))
        request = replace(self.request, request_id="native")
        with patch.object(transfer.os, "read", side_effect=fail_source):
            result = self.run_transfer(pairs, request)
        self.assertEqual(result["attempts"], 1)

    def test_approval_scope_and_single_consumption(self):
        first, _ = self.pair(b"abcdef")
        second, _ = self.pair(b"abcdef")
        approval = contract.Approval("project", "parent", "download", "fixture", "1",
                                     6, int(time.time()) + 60, "approval", "user", 1)
        request = replace(self.request, requested_bytes=6)
        with patch.object(contract, "DOWNLOAD_LIMIT", 5):
            denied = self.run_transfer([first], request, approval=approval)
            self.assertEqual(denied["decision"], "REQUIRE_APPROVAL")
            result = self.run_transfer([first], request, approval=approval,
                                       verify_user_approval=lambda approval: True)
            self.assertEqual(result["transferred_bytes"], 6)
            second_request = replace(request, request_id="second")
            reused = self.run_transfer([second], second_request, approval=approval,
                                       verify_user_approval=lambda approval: True)
            self.assertEqual(reused["reason"], "approval_already_consumed")
        self.assertEqual(len(self.ledger()["approvals"]), 1)

    def test_threshold_aggregates_settled_requests_for_parent(self):
        first, _ = self.pair(b"abc")
        second, _ = self.pair(b"de")
        third, _ = self.pair(b"f")
        with patch.object(contract, "DOWNLOAD_LIMIT", 5):
            self.assertEqual(self.run_transfer([first], replace(self.request, requested_bytes=3))["reason"],
                             "complete")
            self.assertEqual(self.run_transfer([second], replace(self.request, request_id="two",
                                                                  requested_bytes=2))["reason"],
                             "complete")
            pending = self.run_transfer([third], replace(self.request, request_id="three",
                                                          requested_bytes=1))
        self.assertEqual(pending["decision"], "REQUIRE_APPROVAL")
        self.assertEqual(self.ledger()["charged"], 5)

    def test_expired_or_wrong_target_approval_does_not_reserve(self):
        pair, _ = self.pair(b"x")
        request = replace(self.request, requested_bytes=1)
        approval = contract.Approval("project", "parent", "download", "other", "1",
                                     1, int(time.time()) - 1, "approval", "user", 1)
        with patch.object(contract, "DOWNLOAD_LIMIT", 0):
            result = self.run_transfer([pair], request, approval=approval,
                                       verify_user_approval=lambda approval: True)
        self.assertEqual(result["decision"], "REQUIRE_APPROVAL")
        self.assertFalse(list(v1.STATE.glob("v2-budget-*.json")))

    def test_uncertain_interruption_retains_full_charge_and_prevents_replay(self):
        pair, _ = self.pair(b"abcd")
        real_read = os.read
        calls = 0

        def read(fd, size):
            nonlocal calls
            calls += 1
            if calls == 1:
                return real_read(fd, 2)
            raise KeyboardInterrupt()

        with patch.object(transfer.os, "read", side_effect=read):
            with self.assertRaises(KeyboardInterrupt):
                self.run_transfer([pair])
        self.assertEqual(self.ledger()["charged"], 10)
        with self.assertRaisesRegex(ValueError, "reconciliation"):
            self.run_transfer([pair])

    def test_changed_source_retains_reservation(self):
        pair, _ = self.pair(b"abcd")
        source = self.root / "source-1"
        real_read = os.read

        def read(fd, size):
            data = real_read(fd, 2)
            source.write_bytes(b"changed")
            return data

        with patch.object(transfer.os, "read", side_effect=read):
            with self.assertRaisesRegex(ValueError, "changed"):
                self.run_transfer([pair])
        self.assertEqual(self.ledger()["charged"], 10)

    def test_no_verifier_and_nonregular_fd_cannot_start(self):
        pair, _ = self.pair(b"abc")
        self.assertEqual(transfer.transfer(self.request, [pair])["reason"], "unverified_request")
        read_fd, write_fd = os.pipe()
        self.addCleanup(os.close, read_fd)
        self.addCleanup(os.close, write_fd)
        with self.assertRaisesRegex(ValueError, "regular"):
            self.run_transfer([(read_fd, pair[1])])
        self.assertFalse(list(v1.STATE.glob("v2-budget-*.json")))

    def test_descriptor_trust_gate_binds_exact_identity_and_bounds(self):
        pair, destination = self.pair(b"abc")
        seen = []
        def verify(request, descriptors):
            seen.append((request.requested_bytes, descriptors))
            return False
        result = self.run_transfer([pair], verify_descriptors=verify)
        self.assertEqual(result["reason"], "unverified_descriptors")
        self.assertEqual(seen[0][0], 10)
        self.assertEqual(seen[0][1][0][:2], pair)
        self.assertEqual(destination.read_bytes(), b"")
        self.assertFalse(list(v1.STATE.glob("v2-budget-*.json")))
        self.assertEqual(transfer.transfer(self.request, [pair],
                                           verify_request=lambda *args: True)["reason"],
                         "unverified_request")

    def test_verifier_cannot_change_offset_between_binding_and_execution(self):
        pair, destination = self.pair(b"abc")
        def mutate(request, descriptors):
            os.lseek(pair[0], 1, os.SEEK_SET)
            return True
        with self.assertRaisesRegex(ValueError, "offset zero"):
            self.run_transfer([pair], verify_descriptors=mutate)
        self.assertEqual(destination.read_bytes(), b"")
        self.assertFalse(list(v1.STATE.glob("v2-budget-*.json")))

    def test_unsafe_output_and_alias_are_rejected(self):
        pair, destination = self.pair(b"abc")
        destination.write_bytes(b"existing")
        with self.assertRaisesRegex(ValueError, "empty"):
            self.run_transfer([pair])
        self.assertEqual(destination.read_bytes(), b"existing")
        other, _ = self.pair(b"def")
        with self.assertRaisesRegex(ValueError, "Duplicate output"):
            self.run_transfer([other, other])
        self.assertFalse(list(v1.STATE.glob("v2-budget-*.json")))

    def test_disk_preflight_and_active_monitor(self):
        pair, destination = self.pair(b"abc")
        with patch.object(transfer, "_space", return_value=False):
            self.assertEqual(self.run_transfer([pair])["reason"], "disk_budget")
        self.assertFalse(list(v1.STATE.glob("v2-budget-*.json")))
        with patch.object(transfer, "_space", side_effect=[True, False]):
            self.assertEqual(self.run_transfer([pair])["reason"], "disk_limit")
        self.assertEqual(destination.read_bytes(), b"")
        self.assertEqual(self.ledger()["charged"], 0)

    def test_disk_floor_and_percent_boundary(self):
        usage = SimpleNamespace(f_bavail=30 * v1.GIB, f_frsize=1, f_blocks=400 * v1.GIB)
        with patch.object(transfer.os, "fstatvfs", return_value=usage), \
             patch.object(v1, "disk_limits", return_value=(10, 5)):
            self.assertTrue(REAL_SPACE(0, 10 * v1.GIB))
            self.assertFalse(REAL_SPACE(0, 10 * v1.GIB + 1))

    def test_native_denial_and_transition_remain_closed(self):
        pair, destination = self.pair(b"abc")
        denied = replace(self.request, native_permission="deny")
        self.assertEqual(self.run_transfer([pair], denied)["reason"], "native_denial")
        with patch.object(v1, "require_verified_transition", side_effect=ValueError("transition")):
            with self.assertRaisesRegex(ValueError, "transition"):
                self.run_transfer([pair])
        self.assertEqual(destination.read_bytes(), b"")

    def test_lock_contention_does_not_reserve(self):
        pair, _ = self.pair(b"abc")
        with v1.reservation():
            with self.assertRaisesRegex(ValueError, "Another heavy operation"):
                self.run_transfer([pair])
        self.assertFalse(list(v1.STATE.glob("v2-budget-*.json")))

    def test_cross_process_contention_then_replay(self):
        pair, destination = self.pair(b"abc")
        code = (
            "import sys\n"
            "from scripts import guard_contract as c,guard_transfer as t,resource_guard as g\n"
            "g.require_verified_transition=lambda:None  # fixture only\n"
            "t._space=lambda *args:True  # disposable fixture only\n"
            "i=c.Identity('project','parent','developer','candidate','gate',True)\n"
            "r=c.Request(1,'process','ask','',i,operation='download',operation_verified=True,"
            "target='fixture',target_version='1',target_verified=True,requested_bytes=10)\n"
            "try:\n"
            " print(t.transfer(r,[(int(sys.argv[1]),int(sys.argv[2]))],"
            "verify_request=lambda *args:True,verify_descriptors=lambda *args:True)['reason'])\n"
            "except ValueError:\n print('blocked')\n"
        )
        env = dict(os.environ, ENGINEERING_SKILLS_LAB_HOME=str(self.home),
                   PYTHONDONTWRITEBYTECODE="1")
        command = [sys.executable, "-c", code, str(pair[0]), str(pair[1])]
        with v1.reservation():
            blocked = subprocess.run(command, env=env, pass_fds=pair, capture_output=True,
                                     text=True, timeout=10)
        self.assertEqual((blocked.returncode, blocked.stdout.strip()), (0, "blocked"))
        completed = subprocess.run(command, env=env, pass_fds=pair, capture_output=True,
                                   text=True, timeout=10)
        replayed = subprocess.run(command, env=env, pass_fds=pair, capture_output=True,
                                  text=True, timeout=10)
        self.assertEqual((completed.returncode, completed.stdout.strip()), (0, "complete"))
        self.assertEqual((replayed.returncode, replayed.stdout.strip()), (0, "duplicate_request"))
        self.assertEqual(destination.read_bytes(), b"abc")
        self.assertEqual(self.ledger()["charged"], 3)

    def test_process_death_preserves_reservation_and_blocks_replay(self):
        pair, _ = self.pair(b"abc")
        code = (
            "import os,sys\n"
            "from scripts import guard_contract as c,guard_transfer as t,resource_guard as g\n"
            "g.require_verified_transition=lambda:None  # fixture only\n"
            "t._space=lambda *args:True  # disposable fixture only\n"
            "i=c.Identity('project','parent','developer','candidate','gate',True)\n"
            "r=c.Request(1,'crash','ask','',i,operation='download',operation_verified=True,"
            "target='fixture',target_version='1',target_verified=True,requested_bytes=10)\n"
            "t.os.read=lambda *args:os._exit(77)\n"
            "t.transfer(r,[(int(sys.argv[1]),int(sys.argv[2]))],"
            "verify_request=lambda *args:True,verify_descriptors=lambda *args:True)\n"
        )
        env = dict(os.environ, ENGINEERING_SKILLS_LAB_HOME=str(self.home),
                   PYTHONDONTWRITEBYTECODE="1")
        crashed = subprocess.run([sys.executable, "-c", code, str(pair[0]), str(pair[1])],
                                 env=env, pass_fds=pair, timeout=10)
        self.assertEqual(crashed.returncode, 77)
        self.assertEqual(self.ledger()["charged"], 10)
        with self.assertRaisesRegex(ValueError, "reconciliation"):
            self.run_transfer([pair], replace(self.request, request_id="crash"))

    def test_concurrent_processes_cannot_consume_one_approval_twice(self):
        first, _ = self.pair(b"a")
        second, _ = self.pair(b"b")
        code = (
            "import sys,time\n"
            "from scripts import guard_contract as c,guard_transfer as t,resource_guard as g\n"
            "g.require_verified_transition=lambda:None  # fixture only\n"
            "t._space=lambda *args:True  # disposable fixture only\n"
            "c.DOWNLOAD_LIMIT=0\n"
            "i=c.Identity('project','parent','developer','candidate','gate',True)\n"
            "r=c.Request(1,sys.argv[3],'ask','',i,operation='download',operation_verified=True,"
            "target='fixture',target_version='1',target_verified=True,requested_bytes=1)\n"
            "a=c.Approval('project','parent','download','fixture','1',1,"
            "int(time.time())+60,'shared','user',1)\n"
            "try:\n"
            " print(t.transfer(r,[(int(sys.argv[1]),int(sys.argv[2]))],approval=a,"
            "verify_request=lambda *args:True,verify_descriptors=lambda *args:True,"
            "verify_user_approval=lambda *args:True)['reason'])\n"
            "except ValueError:\n print('lock_busy')\n"
        )
        env = dict(os.environ, ENGINEERING_SKILLS_LAB_HOME=str(self.home),
                   PYTHONDONTWRITEBYTECODE="1")
        commands = [[sys.executable, "-c", code, str(pair[0]), str(pair[1]), name]
                    for pair, name in ((first, "first"), (second, "second"))]
        children = [subprocess.Popen(command, env=env, pass_fds=pair, stdout=subprocess.PIPE,
                                     stderr=subprocess.PIPE, text=True)
                    for command, pair in zip(commands, (first, second))]
        results = [child.communicate(timeout=10) for child in children]
        self.assertTrue(all(child.returncode == 0 for child in children))
        reasons = [stdout.strip() for stdout, _ in results]
        self.assertEqual(reasons.count("complete"), 1)
        self.assertEqual(len(self.ledger()["approvals"]), 1)
        if "lock_busy" in reasons:
            index = reasons.index("lock_busy")
            result = subprocess.run(commands[index], env=env,
                                    pass_fds=(first, second)[index], capture_output=True,
                                    text=True, timeout=10)
            self.assertEqual(result.stdout.strip(), "approval_already_consumed")
        else:
            self.assertIn("approval_already_consumed", reasons)


if __name__ == "__main__":
    unittest.main()
