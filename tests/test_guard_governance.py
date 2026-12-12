import concurrent.futures
from dataclasses import replace
from pathlib import Path
import tempfile
import unittest

from scripts.guard_contract import CONTRACT_VERSION, Decision, Identity, Request
from scripts.guard_governance import AgentSlots, Context, Evidence, decide, decide_request


def yes(*args):
    return True


class GovernanceTests(unittest.TestCase):
    def setUp(self):
        self.context = Context("project", "tree", "developer", "Developer",
                               "sha", "inputs", "merge", "main")
        self.evidence = [
            Evidence(kind, "project", "tree", "sha", "inputs", actor, role,
                     "PASS", kind + "-ref", "preliminary_test-ref" if kind == "ci" else "")
            for kind, actor, role in (
                ("review", "reviewer", "Reviewer"),
                ("build", "developer", "Developer"),
                ("preliminary_test", "tester", "Tester"),
                ("ci", "developer", "Developer"),
                ("final_test", "tester", "Tester"),
                ("qa", "quality", "QA"),
                ("accept", "owner", "PO"),
                ("merge", "developer", "Developer"),
            )
        ]

    def decision(self, context=None, evidence=None, **kwargs):
        options = dict(verify_context=yes, verify_authority=yes, verify_evidence=yes,
                       expected_head="sha")
        options.update(kwargs)
        return decide(context or self.context, self.evidence if evidence is None else evidence,
                      **options)

    def test_merge_and_authority(self):
        self.assertEqual(self.decision().decision, Decision.ALLOW)
        self.assertEqual(decide(self.context, self.evidence).decision, Decision.DENY)
        self.assertEqual(self.decision(verify_authority=lambda *_: False).decision, Decision.DENY)
        self.assertEqual(self.decision(expected_head="other").reason, "candidate_head_mismatch")
        self.assertEqual(self.decision(replace(self.context, role="PO")).reason, "wrong_role")
        self.assertEqual(self.decision(verify_evidence=lambda *_: False).reason, "invalid_review")

    def test_order_and_ci_trigger(self):
        for operation, expected in (
            ("review", Decision.ALLOW), ("build", Decision.DENY),
            ("preliminary_test", Decision.DENY), ("ci", Decision.DENY),
            ("final_test", Decision.DENY), ("qa", Decision.DENY),
            ("accept", Decision.DENY), ("merge", Decision.DENY),
        ):
            role = {"review": "Reviewer", "preliminary_test": "Tester",
                    "final_test": "Tester", "qa": "QA", "accept": "PO"}.get(operation, "Developer")
            ctx = replace(self.context, operation=operation, role=role)
            self.assertEqual(self.decision(ctx, []).decision, expected, operation)
        push = replace(self.context, operation="push")
        self.assertEqual(self.decision(push, [], ci_trigger=False).decision, Decision.ALLOW)
        self.assertEqual(self.decision(push, [], ci_trigger=True).decision, Decision.DENY)
        self.assertEqual(self.decision(push, ci_trigger=None).reason, "unknown_ci_trigger")
        self.assertEqual(self.decision(push, ci_trigger=True).decision, Decision.ALLOW)
    def test_verified_gate_paths_and_unknown_operation(self):
        for operation, role, actor in (
            ("targeted_check", "Developer", "developer"),
            ("review", "Reviewer", "reviewer"),
            ("build", "Developer", "developer"),
            ("preliminary_test", "Tester", "tester"),
            ("ci", "Developer", "developer"),
            ("final_test", "Tester", "tester"),
            ("qa", "QA", "quality"),
            ("accept", "PO", "owner"),
            ("closure", "Developer", "developer"),
        ):
            with self.subTest(operation=operation):
                ctx = replace(self.context, operation=operation, role=role, actor=actor)
                self.assertEqual(self.decision(ctx).decision, Decision.ALLOW)
        self.assertEqual(self.decision(replace(self.context, operation="shell")).reason,
                         "unverified_context")
        self.assertEqual(self.decision(verify_context=lambda *_: False).reason,
                         "unverified_context")

    def test_candidate_independence_and_invalidation(self):
        for field, value in (("candidate", "old"), ("inputs", "old"), ("project", "other"),
                             ("role", "Developer"), ("result", "FAIL"), ("reference", "")):
            altered = [replace(self.evidence[0], **{field: value})] + self.evidence[1:]
            self.assertEqual(self.decision(evidence=altered).decision, Decision.DENY, field)
        altered = [replace(self.evidence[0], actor="developer")] + self.evidence[1:]
        self.assertEqual(self.decision(evidence=altered).reason, "nonindependent_review")
        altered = list(self.evidence)
        altered[2] = replace(altered[2], actor="reviewer")
        self.assertEqual(self.decision(evidence=altered).reason, "nonindependent_tester")
        altered = list(self.evidence)
        altered[3] = replace(altered[3], prerequisite="old-approval")
        self.assertEqual(self.decision(evidence=altered).reason, "stale_ci")
        self.assertEqual(self.decision(evidence=self.evidence + [self.evidence[0]]).decision, Decision.DENY)
        self.assertEqual(self.decision(risk_requires_architect=True).reason,
                         "missing_or_ambiguous_architecture_review")

    def test_not_applicable_and_specialist_requirement(self):
        evidence = list(self.evidence)
        evidence[3] = replace(evidence[3], result="NOT_APPLICABLE")
        self.assertEqual(self.decision(evidence=evidence).decision, Decision.ALLOW)
        evidence[0] = replace(evidence[0], result="NOT_APPLICABLE")
        self.assertEqual(self.decision(evidence=evidence).decision, Decision.DENY)
    def test_build_requires_independent_reviewer_and_architect(self):
        build = replace(self.context, operation="build", actor="reviewer")
        self.assertEqual(self.decision(build).reason, "nonindependent_review")
        architect = Evidence("architecture_review", "project", "tree", "sha", "inputs",
                             "developer", "Architect", "PASS", "architect-ref")
        build = replace(self.context, operation="build")
        self.assertEqual(self.decision(build, self.evidence + [architect],
                                       risk_requires_architect=True).reason,
                         "nonindependent_architect")
        architect = replace(architect, actor="architect")
        self.assertEqual(self.decision(build, self.evidence + [architect],
                                       risk_requires_architect=True).decision, Decision.ALLOW)
    def test_closure_requires_verified_delivery(self):
        closure = replace(self.context, operation="closure")
        self.assertEqual(self.decision(closure).decision, Decision.ALLOW)
        self.assertEqual(self.decision(closure, self.evidence[:-1]).reason,
                         "missing_or_ambiguous_merge")
        stale = self.evidence[:-1] + [replace(self.evidence[-1], candidate="old")]
        self.assertEqual(self.decision(closure, stale).reason, "invalid_merge")
        self.assertEqual(self.decision(closure, verify_evidence=lambda e, c: e.kind != "merge").reason,
                         "invalid_merge")
    def test_evidence_references_must_be_strings(self):
        evidence = [replace(self.evidence[0], reference=123)] + self.evidence[1:]
        self.assertEqual(self.decision(evidence=evidence).reason, "invalid_review")


class SlotTests(unittest.TestCase):
    def test_capacity_and_uncertainty(self):
        with tempfile.TemporaryDirectory() as directory:
            slots = AgentSlots(Path(directory) / "slots.db")
            with self.assertRaises(ValueError):
                slots.reserve("p", "t")
            first = slots.reserve("p", "t", verify=yes)
            second = slots.reserve("p", "t", verify=yes)
            third = slots.reserve("p", "t", verify=yes)
            self.assertIsNone(slots.reserve("p", "t", verify=yes))
            slots.transition(first, "UNKNOWN", verify=yes)
            self.assertIsNone(slots.reserve("p", "t", verify=yes))
            with self.assertRaises(ValueError):
                slots.transition(first, "CLOSED")
            slots.transition(first, "CLOSED", verify=yes)
            self.assertIsNotNone(slots.reserve("p", "t", verify=yes))
            slots.transition(second, "ACTIVE", verify=yes)
            slots.transition(third, "CLOSED", verify=yes)
            with self.assertRaises(ValueError):
                slots.transition(third, "ACTIVE", verify=yes)

    def test_contending_for_last_slot(self):
        with tempfile.TemporaryDirectory() as directory:
            slots = AgentSlots(Path(directory) / "slots.db")
            slots.reserve("p", "t", verify=yes)
            slots.reserve("p", "t", verify=yes)
            with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
                results = list(pool.map(lambda _: slots.reserve("p", "t", verify=yes), range(8)))
            self.assertEqual(sum(item is not None for item in results), 1)
            self.assertIsNotNone(slots.reserve("p", "other-tree", verify=yes))


class IntegratedDecisionTests(unittest.TestCase):
    def setUp(self):
        self.context = Context("project", "tree", "developer", "Developer",
                               "sha", "inputs", "ci", "artifact")
        identity = Identity("project", "tree", "Developer", "sha", "ci", True)
        self.request = Request(CONTRACT_VERSION, "request", "allow", "", identity,
                               "download", True, "artifact", "v1", True, 0, 0, 1)
        self.evidence = [
            Evidence(kind, "project", "tree", "sha", "inputs", actor, role,
                     "PASS", kind + "-ref")
            for kind, actor, role in (
                ("review", "reviewer", "Reviewer"),
                ("build", "developer", "Developer"),
                ("preliminary_test", "tester", "Tester"),
            )
        ]
        # Host-owned fixture: exact authenticated records, chronology and invocation.
        self.times = {"review-ref": 1, "build-ref": 2, "preliminary_test-ref": 3}

    def options(self):
        def evidence_verified(item, context):
            refs = [e.reference for e in self.evidence]
            times = [self.times.get(ref, 0) for ref in refs]
            return (item in self.evidence and context == self.context
                    and all(times) and times == sorted(times) and len(set(times)) == len(times))

        return {
            "verify_binding": lambda r, c: r == self.request and c == self.context,
            "verify_context": lambda c, risk, trigger, head: (
                c == self.context and risk is False and trigger is None and head is None),
            "verify_authority": lambda c: c == self.context,
            "verify_evidence": evidence_verified,
        }

    def call(self, request=None, context=None, evidence=None, **overrides):
        options = self.options()
        options.update(overrides)
        return decide_request(request or self.request, context or self.context,
                              self.evidence if evidence is None else evidence, **options)

    def test_shared_contract_and_default_deny(self):
        self.assertEqual(self.call().decision, Decision.ALLOW)
        self.assertEqual(decide_request(self.request, self.context, self.evidence).decision,
                         Decision.DENY)
        self.assertEqual(self.call(replace(self.request, native_permission="deny")).reason,
                         "native_denial")
        read = replace(self.request, operation="", command="pwd")
        self.assertEqual(self.call(read).reason, "unsupported_protected_operation")
        git = replace(self.request, operation="merge")
        self.assertEqual(self.call(git).decision, Decision.DENY)

    def test_identity_authority_and_binding_mismatches(self):
        for identity in (None, replace(self.request.identity, role="PO"),
                         replace(self.request.identity, candidate="old"),
                         replace(self.request.identity, gate="old"),
                         replace(self.request.identity, verified=False)):
            self.assertEqual(self.call(replace(self.request, identity=identity)).decision,
                             Decision.DENY)
        for name in ("verify_binding", "verify_context", "verify_authority", "verify_evidence"):
            self.assertEqual(self.call(**{name: None}).decision, Decision.DENY, name)
        self.assertEqual(self.call(context=replace(self.context, candidate="old")).decision,
                         Decision.DENY)

    def test_stale_and_out_of_order_evidence(self):
        stale = list(self.evidence)
        stale[0] = replace(stale[0], candidate="old")
        self.assertEqual(self.call(evidence=stale).decision, Decision.DENY)
        self.times["preliminary_test-ref"] = 1
        self.assertEqual(self.call().decision, Decision.DENY)
        self.times["preliminary_test-ref"] = 3
        self.assertEqual(self.call(evidence=self.evidence[:-1]).decision, Decision.DENY)

    def test_ci_must_follow_current_preliminary_approval(self):
        self.context = replace(self.context, actor="tester", role="Tester", operation="final_test")
        identity = replace(self.request.identity, role="Tester", gate="final_test")
        self.request = replace(self.request, identity=identity)
        ci = Evidence("ci", "project", "tree", "sha", "inputs", "developer",
                      "Developer", "PASS", "ci-ref", "preliminary_test-ref")
        self.evidence.append(ci)
        self.times["ci-ref"] = 4
        self.assertEqual(self.call().decision, Decision.ALLOW)
        stale = self.evidence[:-1] + [replace(ci, prerequisite="old-approval")]
        self.assertEqual(self.call(evidence=stale).decision, Decision.DENY)
        self.times["ci-ref"] = 2
        self.assertEqual(self.call().decision, Decision.DENY)

    def test_cancellation_retains_uncertain_slot_until_verified(self):
        with tempfile.TemporaryDirectory() as directory:
            slots = AgentSlots(Path(directory) / "slots.db")
            tokens = [slots.reserve("project", "tree", verify=yes) for _ in range(3)]
            slots.transition(tokens[0], "ACTIVE", verify=yes)
            slots.transition(tokens[0], "UNKNOWN", verify=yes)
            with self.assertRaises(ValueError):
                slots.transition(tokens[0], "CLOSED", verify=lambda *_: False)
            self.assertIsNone(slots.reserve("project", "tree", verify=yes))
            slots.transition(tokens[0], "CLOSED", verify=yes)
            self.assertIsNotNone(slots.reserve("project", "tree", verify=yes))


if __name__ == "__main__":
    unittest.main()
