import unittest
from dataclasses import replace

from scripts import guard_contract as contract


class DecisionContract(unittest.TestCase):
    def setUp(self):
        self.identity = contract.Identity("project", "work", "developer", "commit", "gate", True)
        self.request = contract.Request(
            1, "request", "ask", "", self.identity,
            operation="download", operation_verified=True,
            target="sdk", target_version="1", target_verified=True,
            transferred_bytes=600_000_000, reserved_bytes=0, requested_bytes=400_000_000,
        )
        self.approval = contract.Approval(
            "project", "work", "download", "sdk", "1", 400_000_001, 100,
            "approval", "user", 1,
        )

    def decision(self, request=None, **kwargs):
        kwargs.setdefault("verify_request", lambda _: True)
        return contract.decide(request or self.request, **kwargs)

    def test_native_denial_wins_even_with_approval_and_invalid_contract(self):
        request = replace(self.request, native_permission="deny", contract_version=999)
        self.assertEqual(self.decision(request, approval=self.approval, now=1,
                                       verify_user_approval=lambda _: True).reason, "native_denial")

    def test_read_only_fast_path_is_strict_and_preserves_native_flow(self):
        for command in ("pwd", "git status", "git status --short"):
            request = contract.Request(1, "r", "ask", command)
            self.assertEqual(self.decision(request).reason, "normal_permission_flow")
        for command in ("git status && make release", "pwd; touch x", "git status > x",
                        "git status\nrm x", "git status $(touch x)", "git status | cat",
                        "git status --ignored", "rtk git status", "pwd '", "echo *", ""):
            with self.subTest(command=command):
                self.assertEqual(contract.classify_command(command), "unknown")
                self.assertEqual(self.decision(contract.Request(1, "r", "ask", command)).decision,
                                 contract.Decision.DENY)
        self.assertEqual(contract.classify_command(None), "unknown")

    def test_invalid_contract_native_state_and_missing_identity(self):
        for request, reason in (
            (replace(self.request, contract_version=2), "invalid_contract"),
            (replace(self.request, request_id=""), "invalid_contract"),
            (replace(self.request, native_permission="unknown"), "unknown_native_permission"),
            (replace(self.request, identity=None), "unverified_identity"),
            (replace(self.request, identity=replace(self.identity, verified=False)), "unverified_identity"),
            (replace(self.request, identity=replace(self.identity, candidate="")), "unverified_identity"),
            (replace(self.request, identity=replace(self.identity, gate="")), "unverified_identity"),
            (replace(self.request, identity=replace(self.identity, parent="")), "unverified_identity"),
        ):
            with self.subTest(reason=reason, request=request):
                self.assertEqual(self.decision(request).reason, reason)

    def test_structured_operation_and_target_must_be_verified(self):
        for request, reason in (
            (replace(self.request, command="git status && make release"), "opaque_command"),
            (replace(self.request, operation_verified=False), "unverified_operation"),
            (replace(self.request, operation="shell"), "unverified_operation"),
            (replace(self.request, target_verified=False), "unverified_target"),
            (replace(self.request, target=""), "unverified_target"),
            (replace(self.request, target_version=""), "unverified_target"),
        ):
            with self.subTest(request=request):
                self.assertEqual(self.decision(request).reason, reason)
        self.assertEqual(contract.decide(self.request).reason, "untrusted_request_evidence")
        self.assertEqual(self.decision(verify_request=lambda _: False).reason,
                         "untrusted_request_evidence")

    def test_cumulative_limit_and_unknown_cost(self):
        self.assertEqual(self.decision().decision, contract.Decision.ALLOW)
        self.assertEqual(self.decision(replace(self.request, reserved_bytes=1)).decision,
                         contract.Decision.REQUIRE_APPROVAL)
        for value in (None, -1, True, 1.2):
            for field in ("transferred_bytes", "reserved_bytes", "requested_bytes"):
                with self.subTest(field=field, value=value):
                    self.assertEqual(self.decision(replace(self.request, **{field: value})).reason,
                                     "unknown_or_invalid_cost")
        self.assertEqual(self.decision(replace(self.request, operation="install")).decision,
                         contract.Decision.REQUIRE_APPROVAL)

    def test_approval_needs_trusted_verifier_and_exact_live_scope(self):
        request = replace(self.request, requested_bytes=400_000_001)
        self.assertEqual(self.decision(request, approval=self.approval, now=1).decision,
                         contract.Decision.REQUIRE_APPROVAL)
        self.assertEqual(self.decision(request, approval=self.approval, now=1,
                                       verify_user_approval=lambda _: False).decision,
                         contract.Decision.REQUIRE_APPROVAL)
        self.assertEqual(self.decision(request, approval=self.approval, now=1,
                                       verify_user_approval=lambda _: True).decision,
                         contract.Decision.ALLOW)
        for approval in (
            replace(self.approval, issuer="agent"), replace(self.approval, approval_id=""),
            replace(self.approval, project="other"), replace(self.approval, parent="other"),
            replace(self.approval, operation="install"), replace(self.approval, target="other"),
            replace(self.approval, version="2"), replace(self.approval, max_bytes=400_000_000),
            replace(self.approval, max_bytes=-1), replace(self.approval, expires_at=1),
            replace(self.approval, expires_at=-1), replace(self.approval, remaining_uses=0),
            replace(self.approval, remaining_uses=True),
        ):
            with self.subTest(approval=approval):
                self.assertEqual(self.decision(request, approval=approval, now=1,
                                               verify_user_approval=lambda _: True).decision,
                                 contract.Decision.REQUIRE_APPROVAL)
        for now in (None, -1, True):
            self.assertEqual(self.decision(request, approval=self.approval, now=now,
                                           verify_user_approval=lambda _: True).decision,
                             contract.Decision.REQUIRE_APPROVAL)

    def test_retry_requires_known_transient_failure_and_total_attempts(self):
        for count in (1, 2):
            self.assertTrue(contract.retry_allowed("transient_network", count))
        for count in (None, 0, 3, 4, -1, True):
            self.assertFalse(contract.retry_allowed("transient_network", count))
        self.assertFalse(contract.retry_allowed("permission", 1))
        self.assertFalse(contract.retry_allowed("deterministic", 1))

    def test_capability_and_effect_are_not_policy_decisions(self):
        capability = contract.CapabilityEvidence("client", "1", "config", "observe",
                                                 "tool", "UNKNOWN", "none")
        effect = contract.ObservedEffect("request", "not_observed", "none")
        self.assertEqual((capability.status, effect.outcome), ("UNKNOWN", "not_observed"))
        self.assertEqual(self.decision().decision, contract.Decision.ALLOW)


if __name__ == "__main__":
    unittest.main()
