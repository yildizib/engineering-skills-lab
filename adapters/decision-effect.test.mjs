import { test } from "node:test";
import assert from "node:assert/strict";
import { createDecisionMapper } from "./decision-effect.mjs";

// Fixture identity models a host-owned fixed native tool, never a wire label.
const fixedRead = Object.freeze({ id: "read" });
const map = createDecisionMapper((tool) => tool === fixedRead);
const input = (changes = {}) => ({ mode: "PROTECT", nativeEffect: "ask",
  decision: "UNKNOWN", canHold: true, nativeTool: null, ...changes });

test("native denial and OBSERVE never become a Lab authorization", () => {
  for (const decision of ["ALLOW", "DENY", "REUSE", "DEFER", "REQUIRE_APPROVAL", "UNKNOWN", null]) {
    assert.equal(map(input({ decision, nativeEffect: "deny" })).action, "native_denial");
    assert.deepEqual(map(input({ mode: "OBSERVE", decision })),
      { action: "pass", status: "observe", nativeEffect: "ask" });
  }
});

test("PROTECT holds policy denial separately from unknown and failure", () => {
  assert.equal(map(input({ decision: "DENY" })).status, "policy_deny");
  for (const decision of ["UNKNOWN", null, "REUSE", "DEFER", "REQUIRE_APPROVAL", "bad"]) {
    assert.deepEqual(map(input({ decision })), { action: "hold", status: "unresolved", nativeEffect: "ask" });
    assert.equal(map(input({ decision, canHold: false })).status, "degraded");
  }
  assert.equal(map(input({ mode: "STRICT" })).status, "degraded");
});

test("only host-verified fixed native read leaves UNKNOWN to native flow", () => {
  for (const nativeEffect of ["ask", "allow"]) {
    const result = map(input({ nativeTool: fixedRead, nativeEffect }));
    assert.deepEqual(result, { action: "pass", status: "verified_read_no_objection", nativeEffect });
  }
  for (const nativeTool of ["read", { id: "read" }, "read;rm", null]) {
    assert.equal(map(input({ nativeTool })).action, "hold");
  }
  assert.equal(map(input({ nativeTool: fixedRead, nativeEffect: "deny" })).action, "native_denial");
  assert.equal(map(input({ nativeTool: fixedRead, nativeEffect: "unknown" })).action, "hold");
  assert.equal(createDecisionMapper(() => { throw Error(); })(input({ nativeTool: fixedRead })).action, "hold");
});

test("ALLOW does not rewrite ask and unknown native effect cannot authorize", () => {
  assert.deepEqual(map(input({ decision: "ALLOW" })),
    { action: "pass", status: "no_lab_objection", nativeEffect: "ask" });
  assert.equal(map(input({ decision: "ALLOW", nativeEffect: "unknown" })).action, "hold");
});

test("malformed response and timeout map to UNKNOWN in both modes", () => {
  for (const failure of ["malformed", "timeout"]) {
    const decision = failure ? "UNKNOWN" : null;
    assert.equal(map(input({ mode: "OBSERVE", decision })).action, "pass");
    assert.equal(map(input({ mode: "PROTECT", decision })).action, "hold");
    assert.equal(map(input({ mode: "PROTECT", decision, canHold: false })).status, "degraded");
  }
});
