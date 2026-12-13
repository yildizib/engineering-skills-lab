import io
import json
from dataclasses import replace
from pathlib import Path
import subprocess
import sys
import unittest
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import guard_bridge as bridge
import guard_contract as contract
from scripts import guard_bridge as host_bridge
from scripts import guard_contract as shared_contract
from scripts import guard_governance as governance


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

    def test_fixed_injected_host_path_and_combined_denial(self):
        data = {**sample(), "path": "direct", "operation": "targeted_check"}
        effect = governance.Effect("targeted_check", "package")
        invocation = governance.Invocation("project", "tree", "developer", "Developer",
                                           "candidate", "inputs", "direct", "allow",
                                           (effect,), False)
        binding = host_bridge.HostBinding(
            invocation, verify_binding=lambda frame, value: True,
            verify_invocation=lambda value: True, verify_authority=lambda invocation, effect, context: True)
        result = host_bridge.evaluate(frame(data), host_resolver=lambda frame: binding)
        self.assertEqual((result["decision"], result["reason"]), ("ALLOW", "verified_invocation"))
        self.assertEqual((result["capability_status"], result["observed_native_effect"]),
                         ("UNKNOWN", "not_observed"))
        extra = governance.Effect("product_record", "product")
        denied = replace(binding, invocation=replace(invocation, effects=(effect, extra)))
        result = host_bridge.evaluate(frame(data), host_resolver=lambda frame: denied)
        self.assertEqual((result["decision"], result["reason"]), ("DENY", "wrong_role"))
        self.assertIs(governance.guard_contract, shared_contract)
        self.assertIs(host_bridge.guard_contract, shared_contract)

    def test_binding_route_target_staleness_and_failures_deny(self):
        data = {**sample(), "path": "direct", "operation": "targeted_check"}
        invocation = governance.Invocation(
            "project", "tree", "developer", "Developer", "candidate", "inputs", "direct",
            "allow", (governance.Effect("targeted_check", "package"),), False)
        binding = host_bridge.HostBinding(
            invocation, verify_binding=lambda *args: True,
            verify_invocation=lambda *args: True, verify_authority=lambda *args: True)
        for changed in (replace(invocation, route="mcp"),
                        replace(invocation, effects=(governance.Effect("targeted_check", "other"),))):
            result = host_bridge.evaluate(frame(data), host_resolver=lambda frame: replace(binding, invocation=changed))
            self.assertEqual(result["reason"], "unverified_binding")
        stale = replace(binding, verify_binding=lambda *args: False)
        self.assertEqual(host_bridge.evaluate(frame(data), host_resolver=lambda frame: stale)["reason"],
                         "unverified_binding")
        def failed(frame):
            raise RuntimeError("private detail")
        self.assertEqual(host_bridge.evaluate(frame(data), host_resolver=failed)["reason"],
                         "evaluator_failure")
        self.assertEqual(host_bridge.evaluate(frame(data), host_resolver=lambda frame: {})["decision"], "DENY")

    def test_native_denial_and_invalid_frame_never_call_resolver(self):
        def forbidden(frame):
            self.fail("Resolver must not be called")
        data = {**sample(), "native_permission": "deny"}
        self.assertEqual(host_bridge.evaluate(frame(data), host_resolver=forbidden)["reason"], "native_denial")
        self.assertEqual(host_bridge.evaluate(b"x" * 4097, host_resolver=forbidden)["reason"],
                         "oversized_or_incomplete_frame")
        self.assertEqual(host_bridge.evaluate(b'{"bad":1}\n', host_resolver=forbidden)["decision"], "DENY")

    def test_favorable_frame_still_denied_by_real_stdio(self):
        data = {**sample(), "path": "direct", "operation": "targeted_check"}
        result = subprocess.run([sys.executable, "-B", str(Path(bridge.__file__))],
                                input=frame(data), capture_output=True, check=True)
        reply = json.loads(result.stdout)
        self.assertEqual((reply["decision"], reply["reason"]), ("DENY", "unverified_identity"))

    def test_injected_resource_gate_uses_shared_t2_types(self):
        data = {**sample(), "path": "direct"}
        identity = shared_contract.Identity("project", "tree", "Developer", "candidate", "gate", True)
        request = shared_contract.Request(
            1, "req-1", "allow", "", identity, operation="download", operation_verified=True,
            target="package", target_version="v1", target_verified=True,
            transferred_bytes=0, reserved_bytes=0, requested_bytes=10)
        effect = governance.Effect("download", "package")
        invocation = governance.Invocation("project", "tree", "developer", "Developer", "candidate",
                                           "inputs", "direct", "allow", (effect,), False)
        binding = host_bridge.HostBinding(
            invocation, resources=(governance.ResourceGate(effect, request),),
            verify_binding=lambda *args: True, verify_invocation=lambda *args: True,
            verify_authority=lambda *args: True, verify_resource=lambda *args: True)
        self.assertEqual(host_bridge.evaluate(frame(data), host_resolver=lambda frame: binding)["decision"], "ALLOW")

    def test_compound_git_authority_is_checked_per_exact_effect(self):
        data = {**sample(), "path": "direct", "operation": "git_commit", "target": "same-target"}
        commit = governance.Effect("git_commit", "same-target")
        branch = governance.Effect("git_branch", "same-target")
        invocation = governance.Invocation("project", "tree", "developer", "Developer", "candidate",
                                           "inputs", "direct", "allow", (commit, branch), False)

        def authority(*args):
            return len(args) == 1 or (args[0] == invocation and args[1] == commit)

        binding = host_bridge.HostBinding(
            invocation, verify_binding=lambda *args: True, verify_invocation=lambda *args: True,
            verify_authority=authority)
        result = host_bridge.evaluate(frame(data), host_resolver=lambda frame: binding)
        self.assertEqual((result["decision"], result["reason"]), ("DENY", "unverified_authority"))


if __name__ == "__main__":
    unittest.main()
