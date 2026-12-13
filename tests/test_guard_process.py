from dataclasses import replace
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch

from scripts import guard_process as guard
from scripts import resource_guard as v1


class ProcessEvidence(unittest.TestCase):
    def setUp(self):
        self.identity = guard.Identity(123, os.getuid(), 123, 123, 100, 1)

    def test_reused_pid_and_unavailable_identity_never_signal(self):
        process = Mock(pid=123)
        process.poll.return_value = None
        source = Mock()
        source.identity.return_value = replace(self.identity, start_usec=2)
        self.assertEqual(guard.cancel_child(process, self.identity, source, 1)["reason"],
                         "identity_mismatch")
        process.terminate.assert_not_called()
        source.identity.side_effect = OSError("unavailable")
        self.assertEqual(guard.cancel_child(process, self.identity, source, 1)["reason"],
                         "identity_unavailable")
        process.terminate.assert_not_called()

    def test_group_mismatch_and_absence_are_unknown(self):
        source = Mock()
        source.group.return_value = (123,)
        source.identity.return_value = replace(self.identity, start_sec=101)
        self.assertEqual(guard.observe_group(self.identity, source)["reason"], "identity_mismatch")
        source.group.return_value = ()
        self.assertEqual(guard.observe_group(self.identity, source)["reason"],
                         "absence_not_containment")
        source.group.side_effect = OSError("unavailable")
        self.assertEqual(guard.observe_group(self.identity, source)["reason"],
                         "observation_unavailable")

    def test_termination_timeout_does_not_claim_quiescence(self):
        process = Mock(pid=123)
        process.poll.return_value = None
        process.wait.side_effect = subprocess.TimeoutExpired("fixture", 0.01)
        source = Mock()
        source.identity.return_value = self.identity
        self.assertEqual(guard.cancel_child(process, self.identity, source, 0.01)["reason"],
                         "termination_timeout")

    def test_evidence_writes_only_to_private_fixture_state(self):
        with tempfile.TemporaryDirectory() as d:
            state = Path(d).resolve()
            with patch.object(v1, "STATE", state):
                guard.save_evidence("a" * 32, self.identity, {"status": "UNKNOWN"})
                value = json.loads((state / ("process-" + "a" * 32 + ".json")).read_text())
                self.assertEqual(value["identity"]["start_usec"], 1)
                with self.assertRaises(ValueError):
                    guard.save_evidence("../unsafe", self.identity, {})

    @unittest.skipUnless(sys.platform == "darwin", "macOS libproc only")
    def test_owned_child_identity_and_cancellation(self):
        source = guard.MacProcessSource()
        p = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(4)"],
                             start_new_session=True)
        try:
            identity = guard.capture(p, source)
            self.assertEqual(identity.pid, identity.sid)
            self.assertEqual(guard.observe_group(identity, source)["status"], "LIVE")
            result = guard.cancel_child(p, identity, source, 3)
            self.assertEqual(result["reason"], "child_reaped_descendants_unverified")
            self.assertIsNotNone(p.returncode)
        finally:
            if p.poll() is None:
                p.kill()
                p.wait()

    @unittest.skipUnless(sys.platform == "darwin", "macOS libproc only")
    def test_parent_exit_does_not_hide_live_group_child(self):
        source = guard.MacProcessSource()
        child = ("import subprocess,sys\n"
                 "input()\n"
                 "subprocess.Popen([sys.executable,'-c','import time; time.sleep(1.5)'])\n")
        p = subprocess.Popen([sys.executable, "-c", child], start_new_session=True,
                             stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                             stderr=subprocess.PIPE, text=True)
        try:
            identity = guard.capture(p, source)
            p.stdin.write("\n")
            p.stdin.flush()
            p.wait(timeout=5)
            result = guard.observe_group(identity, source)
            self.assertEqual(result["status"], "LIVE")
            self.assertTrue(any(member["pid"] != identity.pid for member in result["members"]))
            p.communicate(timeout=5)
        finally:
            if p.poll() is None:
                p.kill()
            p.communicate(timeout=5)


if __name__ == "__main__":
    unittest.main()
