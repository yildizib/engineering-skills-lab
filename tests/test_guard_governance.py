import concurrent.futures
from dataclasses import replace
from pathlib import Path
import tempfile
import unittest

from scripts.guard_contract import Decision
from scripts.guard_governance import AgentSlots, Context, Evidence, decide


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


if __name__ == "__main__":
    unittest.main()
