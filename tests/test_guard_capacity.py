import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from scripts import guard_capacity as capacity
from scripts import guard_runtime
from scripts import resource_guard as v1


class TransitionTests(unittest.TestCase):
    def test_no_production_transition_evidence_source_exists(self):
        with self.assertRaisesRegex(ValueError, "transition"):
            v1.require_verified_transition()


class CapacityTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.home = self.root / "lab"
        for item in (patch.object(v1, "HOME", self.home),
                     patch.object(v1, "STATE", self.home / "state"),
                     patch.object(v1, "require_verified_transition")):
            item.start()
            self.addCleanup(item.stop)
        self.usage = patch.object(guard_runtime, "_disk_usage_fd")
        self.disk = self.usage.start()
        self.addCleanup(self.usage.stop)
        self.disk.return_value = (400 * v1.GIB, 100 * v1.GIB)

    def reserve(self, kind="light", requirements=()):
        return capacity.reserve(kind, requirements, lambda kind, requirements: True)

    def test_cross_process_three_light_and_one_emulator(self):
        env = dict(os.environ, ENGINEERING_SKILLS_LAB_HOME=str(self.home),
                   PYTHONDONTWRITEBYTECODE="1")
        program = ("import sys\nfrom scripts import guard_capacity as c\n"
                   "c.v1.require_verified_transition=lambda:None  # fixture only\n"
                   "lease=c.reserve(sys.argv[1],(),lambda *args:True)\n"
                   "print('ready',flush=True)\nsys.stdin.readline()\n"
                   "c.finish(lease,lambda:True)\n")
        workers = []
        try:
            for kind in ("light", "light", "light", "emulator"):
                p = subprocess.Popen([sys.executable, "-c", program, kind], env=env,
                                     stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                     stderr=subprocess.PIPE, text=True)
                workers.append(p)
                self.assertEqual(p.stdout.readline().strip(), "ready")
            for kind in ("light", "emulator"):
                with self.assertRaisesRegex(ValueError, "slot"):
                    self.reserve(kind)
            with self.assertRaisesRegex(ValueError, "Another heavy operation"):
                with v1.reservation():
                    self.fail("Heavy lock must conflict with shared leases")
        finally:
            for p in workers:
                if p.poll() is None:
                    p.stdin.write("\n")
                    p.stdin.flush()
            for p in workers:
                p.communicate(timeout=10)
                self.assertEqual(p.returncode, 0)
        with v1.reservation():
            pass

    def test_heavy_lock_blocks_light_and_retains_inode(self):
        with v1.reservation():
            inode = (v1.STATE / "heavy.lock").stat().st_ino
            with self.assertRaisesRegex(ValueError, "Heavy operation"):
                self.reserve()
        lease = self.reserve()
        self.assertEqual((v1.STATE / "heavy.lock").stat().st_ino, inode)
        self.assertEqual(capacity.finish(lease, lambda: True), "CLOSED")

    def test_devices_deduplicated_and_ambiguous_overlap_deferred(self):
        other = self.root / "other"
        other.mkdir()
        pinned, grouped = capacity._pin_targets(((self.root, 4), (other, 6)))
        for target in pinned:
            os.close(target[1])
        self.assertEqual(len(grouped), 1)
        self.assertEqual(next(iter(grouped.values()))[1], 10)
        with self.assertRaisesRegex(ValueError, "duplicate"):
            capacity._pin_targets(((self.root, 1), (self.root, 2)))
        first = self.reserve(requirements=((self.root, 1),))
        try:
            with self.assertRaisesRegex(ValueError, "uncertain"):
                self.reserve(requirements=((other, 1),))
            def synthetic_pin(targets):
                fd = os.open(other, os.O_RDONLY | os.O_DIRECTORY)
                info = os.fstat(fd)
                target = (other, fd, info.st_dev, info.st_ino)
                return (target,), {"987654": [target, 1]}
            with patch.object(capacity, "_pin_targets", side_effect=synthetic_pin):
                second = self.reserve(requirements=((other, 1),))
            self.assertEqual(capacity.finish(second, lambda: True), "CLOSED")
        finally:
            capacity.finish(first, lambda: True)

    def test_disk_boundary_and_missing_verifier(self):
        self.disk.return_value = (400 * v1.GIB, 26 * v1.GIB)
        lease = self.reserve(requirements=((self.root, 6 * v1.GIB),))
        capacity.finish(lease, lambda: True)
        self.disk.return_value = (400 * v1.GIB, 26 * v1.GIB - 1)
        with self.assertRaisesRegex(ValueError, "Insufficient"):
            self.reserve(requirements=((self.root, 6 * v1.GIB),))
        with self.assertRaisesRegex(ValueError, "Unverified"):
            capacity.reserve("light", (), None)

    def test_capacity_target_swap_during_sample_is_rejected(self):
        target = self.root / "target"
        target.mkdir()
        original = target.stat()
        def swap(fd):
            info = os.fstat(fd)
            self.assertEqual((info.st_dev, info.st_ino), (original.st_dev, original.st_ino))
            target.rename(self.root / "old-target")
            target.mkdir()
            return (400 * v1.GIB, 100 * v1.GIB)
        self.disk.side_effect = swap
        with self.assertRaisesRegex(ValueError, "target changed"):
            self.reserve(requirements=((target, 1),))
        self.assertFalse(list(v1.STATE.glob("capacity-*.json")))

    def test_second_same_device_target_swap_before_spawn_is_rejected(self):
        first, second = self.root / "first", self.root / "second"
        first.mkdir()
        second.mkdir()
        marker = self.root / "marker"
        original_reserve = capacity.reserve
        def reserve(*args):
            lease = original_reserve(*args)
            second.rename(self.root / "old-second")
            second.mkdir()
            return lease
        command = [sys.executable, "-c", "from pathlib import Path;Path(%r).touch()" % str(marker)]
        with patch.object(capacity, "reserve", side_effect=reserve):
            with self.assertRaisesRegex(ValueError, "target changed"):
                capacity.run("light", ((first, 1), (second, 1)), command,
                             lambda *args: True, verify_no_handoff=lambda *args: True)
        self.assertFalse(marker.exists())

    def test_unknown_lease_blocks_v1_after_shared_lock_released(self):
        lease = self.reserve()
        self.assertEqual(capacity.finish(lease), "UNKNOWN")
        with self.assertRaisesRegex(ValueError, "unresolved capacity"):
            with v1.reservation():
                self.fail("Unknown lease must not be released")
        with self.assertRaisesRegex(ValueError, "Not the active"):
            capacity.finish(lease, lambda: True)

    def test_monitor_stops_owned_child_and_retains_uncertainty(self):
        self.disk.side_effect = [
            (400 * v1.GIB, 100 * v1.GIB),
            (400 * v1.GIB, 19 * v1.GIB),
        ]
        result = capacity.run("light", ((self.root, 1),),
                              [sys.executable, "-c", "import time; time.sleep(2)"],
                              lambda *args: True, lambda identity, observation: True,
                              verify_no_handoff=lambda command: True)
        self.assertEqual((result["outcome"], result["status"]), ("disk_limit", "UNKNOWN"))
        with self.assertRaisesRegex(ValueError, "unresolved capacity"):
            with v1.reservation():
                self.fail("Killed child does not prove descendant exit")

    def test_launch_failure_retains_unknown_record(self):
        with self.assertRaises(FileNotFoundError):
            capacity.run("light", (), [str(self.root / "missing")], lambda *args: True,
                         verify_no_handoff=lambda command: True)
        with self.assertRaisesRegex(ValueError, "unresolved capacity"):
            with v1.reservation():
                self.fail("Launch failure needs reconciliation")

    def test_unverified_containment_blocks_before_launch(self):
        marker = self.root / "marker"
        with self.assertRaisesRegex(ValueError, "containment"):
            capacity.run("light", (), [sys.executable, "-c",
                                       "open(%r,'w').close()" % str(marker)],
                         lambda *args: True)
        self.assertFalse(marker.exists())

    def test_unverified_transition_blocks_capacity_before_writes(self):
        with patch.object(v1, "require_verified_transition",
                          side_effect=ValueError("Launcher transition is not verified")):
            with self.assertRaisesRegex(ValueError, "transition"):
                self.reserve()
        self.assertFalse(self.home.exists())

    def test_unresolved_v1_and_v2_run_records_block_both_admissions(self):
        v1.private_dir(self.home)
        v1.private_dir(v1.STATE)
        for name, content in (("run-old.json", '{"status":"RUNNING"}'),
                              ("v2-run-new.json", '{"status":"UNKNOWN"}'),
                              ("run-corrupt.json", "{")):
            with self.subTest(name=name):
                path = v1.STATE / name
                path.write_text(content)
                try:
                    with self.assertRaises(ValueError):
                        self.reserve()
                    with self.assertRaises(ValueError):
                        with v1.reservation():
                            self.fail("Unresolved run must block heavy admission")
                finally:
                    path.unlink()


if __name__ == "__main__":
    unittest.main()
