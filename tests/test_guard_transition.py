import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from scripts import guard_transition as transition
from scripts import resource_guard as v1


class TransitionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name).resolve()
        self.home = self.base / "lab"
        self.state = self.home / "state"
        self.home.mkdir(mode=0o700)
        self.state.mkdir(mode=0o700)
        (self.state / "heavy.lock").touch(mode=0o600)
        self.source = self.base / "source"
        self.output = self.base / "output"
        self.source.write_bytes(b"local fixture")
        self.output.write_bytes(b"")
        self.pair = (os.open(self.source, os.O_RDONLY), os.open(self.output, os.O_WRONLY))
        for fd in self.pair:
            self.addCleanup(os.close, fd)
        for p in (patch.object(v1, "HOME", self.home), patch.object(v1, "STATE", self.state)):
            p.start()
            self.addCleanup(p.stop)
        self.identifier = "a" * 32
        self.verifiers = {"authority": lambda scope: "b" * 64,
                          "environment": lambda scope: True,
                          "descriptors": lambda scope: True}

    def prepare(self, **kwargs):
        options = dict(self.verifiers)
        options.update(kwargs)
        return transition.prepare(self.identifier, [self.pair], 100, **options)

    def rollback(self, **kwargs):
        options = dict(self.verifiers)
        options.update(kwargs)
        return transition.rollback(self.identifier, [self.pair], 100, **options)

    def test_default_gate_and_missing_authority_never_write(self):
        with self.assertRaisesRegex(ValueError, "transition"):
            self.prepare()
        with patch.object(v1, "require_verified_transition"):
            for options in ({"authority": None}, {"authority": lambda scope: "self-asserted"},
                            {"environment": lambda scope: False},
                            {"descriptors": lambda scope: False}):
                with self.assertRaises(ValueError):
                    self.prepare(**options)
        self.assertEqual(list(self.state.glob("transition-*.json")), [])

    def test_prepare_blocks_reservations_and_verified_rollback_preserves_ledger(self):
        key = "c" * 64
        ledger = self.state / ("v2-budget-" + key + ".json")
        ledger.write_text(json.dumps({"version": 1, "charged": 9,
                                      "requests": {key: 9}, "approvals": []}))
        before = ledger.read_bytes()
        lock_before = (self.state / "heavy.lock").stat().st_ino
        with patch.object(v1, "require_verified_transition"):
            self.assertEqual(self.prepare(), "PREPARED")
            with self.assertRaisesRegex(ValueError, "transition"):
                with v1.reservation():
                    self.fail("Unfinished transition must block")
            self.assertEqual(self.rollback(), "ROLLED_BACK")
            self.assertEqual(self.rollback(), "ROLLED_BACK")
            with v1.reservation():
                pass
        self.assertEqual(ledger.read_bytes(), before)
        self.assertEqual((self.state / "heavy.lock").stat().st_ino, lock_before)
        self.assertEqual(self.output.read_bytes(), b"")

    def test_unresolved_records_and_corrupt_journal_are_preserved(self):
        run = self.state / ("v2-run-" + "f" * 64 + ".json")
        run.write_text('{"status":"UNKNOWN"}')
        with patch.object(v1, "require_verified_transition"):
            with self.assertRaisesRegex(ValueError, "Unresolved run"):
                self.prepare()
            run.unlink()
            journal = self.state / ("transition-" + self.identifier + ".json")
            journal.write_text("{")
            with self.assertRaises(ValueError):
                self.prepare()
            with self.assertRaises(ValueError):
                with v1.reservation():
                    self.fail("Corrupt record must block")
            self.assertEqual(journal.read_text(), "{")

    def test_active_resource_and_changed_descriptor_refuse_transition(self):
        resource = self.state / ("resource-" + "d" * 24 + ".json")
        resource.write_text('{"status":"ACTIVE","consumers":["fixture"]}')
        with patch.object(v1, "require_verified_transition"):
            with self.assertRaisesRegex(ValueError, "active or uncertain"):
                self.prepare()
            resource.unlink()
            def change(scope):
                os.lseek(self.pair[0], 1, os.SEEK_SET)
                return True
            with self.assertRaises(ValueError):
                self.prepare(descriptors=change)
        self.assertFalse(list(self.state.glob("transition-*.json")))

    def test_lock_and_root_swap_are_detected_before_journal(self):
        def swap_lock(scope):
            (self.state / "heavy.lock").rename(self.state / "original.lock")
            (self.state / "heavy.lock").touch(mode=0o600)
            return True
        with patch.object(v1, "require_verified_transition"):
            with self.assertRaisesRegex(ValueError, "identity changed"):
                self.prepare(environment=swap_lock)
        self.assertFalse(list(self.state.glob("transition-*.json")))
        (self.state / "heavy.lock").unlink()
        (self.state / "original.lock").rename(self.state / "heavy.lock")
        def swap_root(scope):
            self.home.rename(self.base / "old-lab")
            self.home.mkdir(mode=0o700)
            (self.home / "state").mkdir(mode=0o700)
            return True
        with patch.object(v1, "require_verified_transition"):
            with self.assertRaisesRegex(ValueError, "identity changed"):
                self.prepare(environment=swap_root)
        self.assertEqual(list((self.home / "state").iterdir()), [])

    def test_interrupted_rollback_retries_and_scope_changes_are_denied(self):
        with patch.object(v1, "require_verified_transition"):
            self.prepare()
            with self.assertRaises(ValueError):
                transition.rollback(self.identifier, [self.pair], 101, **self.verifiers)
            real = transition._save
            def interrupted(*args):
                real(*args)
                raise OSError("fixture interruption")
            with patch.object(transition, "_save", side_effect=interrupted):
                with self.assertRaises(OSError):
                    self.rollback()
            self.assertEqual(self.rollback(), "ROLLED_BACK")

    def test_interrupted_journal_is_retained_as_blocker(self):
        def partial(record, stream, **kwargs):
            stream.write("{")
            raise OSError("fixture interruption")
        with patch.object(v1, "require_verified_transition"):
            with patch.object(transition.json, "dump", side_effect=partial):
                with self.assertRaises(OSError):
                    self.prepare()
            journal = self.state / ("transition-" + self.identifier + ".json")
            self.assertEqual(journal.read_text(), "{")
            with self.assertRaises(ValueError):
                with v1.reservation():
                    self.fail("Uncertain transition must block")
            with self.assertRaises(ValueError):
                self.rollback()
            self.assertTrue(journal.exists())

    def test_authority_receives_exact_action_and_bounds(self):
        seen = []
        def authority(scope):
            seen.append(scope)
            return "b" * 64
        with patch.object(v1, "require_verified_transition"):
            self.prepare(authority=authority)
            self.rollback(authority=authority)
        self.assertEqual([scope.action for scope in seen], ["prepare", "rollback"])
        self.assertTrue(all(scope.max_bytes == 100 and scope.descriptors[0][:2] == self.pair
                            for scope in seen))
        info = (self.state / "heavy.lock").stat()
        self.assertEqual(seen[0].lock_identity, (info.st_dev, info.st_ino))

    def test_corrupt_terminal_records_do_not_grant_quiescence(self):
        rid = "e" * 32
        run = self.state / ("run-" + rid + ".json")
        run.write_text('{"status":"PASS"}')
        with patch.object(v1, "require_verified_transition"):
            with self.assertRaisesRegex(ValueError, "Unverifiable run"):
                self.prepare()
            run.unlink()
            journal = self.state / ("transition-" + self.identifier + ".json")
            journal.write_text(json.dumps({"version": 1, "id": self.identifier,
                                           "status": "ROLLED_BACK"}))
            with self.assertRaisesRegex(ValueError, "unverifiable transition"):
                with v1.reservation():
                    self.fail("Incomplete closed journal must block")


if __name__ == "__main__":
    unittest.main()
