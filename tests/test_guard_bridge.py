import io
import json
from pathlib import Path
import subprocess
import sys
import unittest
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import guard_bridge as bridge
import guard_contract as contract


def sample():
    return {
        "protocol_version": 1, "correlation_id": "req-1", "client": "OpenCode",
        "client_version": "2.5.1", "config": "fixture", "mode": "observe",
        "path": "tool", "native_permission": "allow",
        "operation": "download", "target": "package",
    }


def frame(data):
    return json.dumps(data).encode() + b"\n"


class BridgeTests(unittest.TestCase):
    def test_six_decisions(self):
        self.assertEqual({item.value for item in contract.Decision},
                         {"ALLOW", "DENY", "REUSE", "DEFER", "REQUIRE_APPROVAL", "UNKNOWN"})

    def test_fixed_evaluator_never_trusts_wire_fields(self):
        for permission, reason in (("allow", "unverified_identity"),
                                   ("ask", "unverified_identity"),
                                   ("deny", "native_denial"),
                                   ("unknown", "unknown_native_permission")):
            data = sample()
            data["native_permission"] = permission
            result = bridge.evaluate(frame(data))
            self.assertEqual((result["decision"], result["reason"]), ("DENY", reason))
            self.assertEqual(result["correlation_id"], "req-1")
            self.assertEqual(result["capability_status"], "UNKNOWN")
            self.assertEqual(result["observed_native_effect"], "not_observed")

    def test_invalid_fields_fail_closed(self):
        cases = []
        for key, value in (("protocol_version", True), ("protocol_version", 2),
                           ("operation", ""), ("target", "x" * 257),
                           ("client", "bad\nclient"), ("native_permission", "yes"),
                           ("config", None)):
            data = sample()
            data[key] = value
            cases.append(frame(data))
        extra = sample()
        extra["verified"] = True
        cases.extend([frame(extra), b"{}\n", b"\xff\n", b"{\n",
                      b'{"protocol_version":1,"protocol_version":1}\n',
                      b'{"x":NaN}\n'])
        for raw in cases:
            with self.subTest(raw=raw[:80]):
                result = bridge.evaluate(raw)
                self.assertEqual(result["decision"], "DENY")
                self.assertIsNone(result["correlation_id"])

    def test_unexpected_evaluator_failure_fails_closed(self):
        with mock.patch.object(contract, "decide", side_effect=RuntimeError("private")):
            result = bridge.evaluate(frame(sample()))
        self.assertEqual((result["decision"], result["reason"]),
                         ("DENY", "evaluator_failure"))

    def test_stream_framing_and_terminal_errors(self):
        for raw in (b"x" * (bridge.MAX_LINE_BYTES + 1), b"{}"):
            output = io.BytesIO()
            bridge.serve(io.BytesIO(raw), output)
            result = json.loads(output.getvalue())
            self.assertEqual(result["decision"], "DENY")
            self.assertEqual(result["reason"], "oversized_or_incomplete_frame")

    def test_real_stdio_multiple_frames(self):
        result = subprocess.run(
            [sys.executable, "-B", str(Path(bridge.__file__))],
            input=frame(sample()) + b"{}\n", capture_output=True, check=True,
        )
        replies = [json.loads(line) for line in result.stdout.splitlines()]
        self.assertEqual([reply["reason"] for reply in replies],
                         ["unverified_identity", "invalid_request"])
        self.assertEqual(result.stderr, b"")


if __name__ == "__main__":
    unittest.main()
