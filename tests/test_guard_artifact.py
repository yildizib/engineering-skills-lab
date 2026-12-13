import hashlib
from dataclasses import replace
from pathlib import Path
import tempfile
import time
import unittest
from unittest.mock import patch

from scripts import guard_artifact as artifact
from scripts import resource_guard as v1


class ArtifactTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()
        self.source = self.root / "source"
        self.output = self.root / "output"
        self.source.write_bytes(b"real temporary artifact" * 20000)
        self.request = artifact.CopyRequest(
            str(self.source), str(self.output), artifact.identity(self.source.stat()),
            hashlib.sha256(self.source.read_bytes()).hexdigest(), self.source.stat().st_size)
        for p in (patch.object(v1, "HOME", self.root / "home"),
                  patch.object(v1, "STATE", self.root / "home" / "state"),
                  patch.object(v1, "require_verified_transition"),
                  patch.object(artifact, "_space", return_value=True)):
            p.start()
            self.addCleanup(p.stop)

    def run_copy(self, request=None, **kwargs):
        return artifact.copy_or_reuse(request or self.request, verify_request=lambda r: r == self.request,
                                      **kwargs)

    def test_real_copy_and_checksum_reuse(self):
        copied = self.run_copy()
        self.assertEqual(copied["decision"], "COPY")
        self.assertEqual(self.output.read_bytes(), self.source.read_bytes())
        reused = self.run_copy()
        self.assertEqual(reused["decision"], "REUSE")
        self.assertEqual(reused["fingerprint"], copied["fingerprint"])
        self.assertEqual(reused["sha256"], self.request.source_sha256)

    def test_gate_and_authority_fail_closed(self):
        with self.assertRaisesRegex(ValueError, "Untrusted"):
            artifact.copy_or_reuse(self.request)
        with patch.object(v1, "require_verified_transition", side_effect=ValueError("transition")):
            with self.assertRaisesRegex(ValueError, "transition"):
                self.run_copy()
        self.assertFalse(self.output.exists())

    def test_source_change_corrupt_output_and_non_output_purpose(self):
        self.run_copy()
        self.output.write_bytes(b"corrupt")
        with self.assertRaisesRegex(ValueError, "not verified"):
            self.run_copy()
        self.assertEqual(self.output.read_bytes(), b"corrupt")
        self.source.write_bytes(b"changed")
        with self.assertRaisesRegex(ValueError, "Source"):
            self.run_copy()
        for purpose in ("test", "CI"):
            request = replace(self.request, purpose=purpose)
            with self.assertRaisesRegex(ValueError, "Invalid"):
                artifact.copy_or_reuse(request, verify_request=lambda r: True)

    def test_symlink_and_bounds_rejected(self):
        link = self.root / "link"
        link.symlink_to(self.source)
        for request in (replace(self.request, source=str(link)),
                        replace(self.request, max_bytes=1)):
            with self.assertRaises((ValueError, OSError)):
                artifact.copy_or_reuse(request, verify_request=lambda r: True)
        self.assertFalse(self.output.exists())

    def test_monitor_cancels_and_reaps_worker(self):
        def slow_worker(*args):
            time.sleep(5)
        with patch.object(artifact, "_worker", slow_worker):
            with self.assertRaises(TimeoutError):
                self.run_copy(timeout=0.05, interval=0.01)
        self.assertFalse(self.output.exists())
        self.assertEqual(list(self.root.glob(".guard-copy-*")), [])
        with patch.object(artifact, "_space", side_effect=[True, False]):
            with self.assertRaisesRegex(ValueError, "exhausted"):
                self.run_copy()
        self.assertFalse(self.output.exists())

    def test_destination_never_clobbered(self):
        self.output.write_bytes(b"other")
        with self.assertRaises(ValueError):
            self.run_copy()
        self.assertEqual(self.output.read_bytes(), b"other")

    def test_worker_failure_never_publishes(self):
        def fail(*args):
            raise OSError("fixture failure")
        with patch.object(artifact, "_worker", fail):
            with self.assertRaisesRegex(ValueError, "worker failed"):
                self.run_copy()
        self.assertFalse(self.output.exists())
        self.assertEqual(list(self.root.glob(".guard-copy-*")), [])

    def test_destination_created_during_copy_is_not_clobbered(self):
        link = artifact.os.link

        def competing_publish(*args, **kwargs):
            self.output.write_bytes(b"competitor")
            return link(*args, **kwargs)

        with patch.object(artifact.os, "link", side_effect=competing_publish):
            with self.assertRaises(FileExistsError):
                self.run_copy()
        self.assertEqual(self.output.read_bytes(), b"competitor")


if __name__ == "__main__":
    unittest.main()
