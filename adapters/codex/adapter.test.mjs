import test from "node:test";
import assert from "node:assert/strict";
import { Readable, Writable } from "node:stream";
import { spawnSync } from "node:child_process";
import { observe, run } from "./index.mjs";

const reply = (request, decision = "DENY") => ({ protocol_version: 1,
  correlation_id: request.correlation_id, decision, reason: "unverified_identity",
  capability_status: "UNKNOWN", observed_native_effect: "not_observed" });
const pre = { hook_event_name: "PreToolUse" };
function sink() {
  let text = "";
  return { stream: new Writable({ write(chunk, _, done) { text += chunk; done(); } }),
    value: () => text };
}

test("real shared bridge produces a nonblocking observation", async () => {
  const record = await observe(pre);
  assert.equal(record.decision, "DENY");
  assert.equal(record.reason, "unknown_native_permission");
  assert.equal(record.mapping, "observe");
  assert.equal(record.coverage, "DEGRADED");
});

test("wire claims and configuration cannot select authority or leak data", async () => {
  for (const tool of ["write_stdin", "Agent", "mcp__server__tool", "shell"]) {
    let request;
    const record = await observe({ ...pre, tool_name: tool, native_permission: "deny",
      mode: "PROTECT", config: "trusted", onFailure: "block", secret: "private" }, (value) => {
      request = value;
      return reply(value, "ALLOW");
    });
    assert.equal(request.native_permission, "unknown");
    assert.equal(request.mode, "observe");
    assert.equal(request.path, "unknown");
    assert.equal(JSON.stringify(request).includes(tool), false);
    assert.equal(JSON.stringify(record).includes("private"), false);
    assert.equal(record.mapping, "observe");
    assert.equal(record.effect, "not_observed");
  }
});

test("all decisions, invalid replies, failures and timeout remain OBSERVE", async () => {
  for (const decision of ["ALLOW", "DENY", "REUSE", "DEFER", "REQUIRE_APPROVAL", "UNKNOWN"]) {
    const record = await observe(pre, (request) => reply(request, decision));
    assert.equal(record.mapping, "observe");
    assert.equal(record.decision, decision);
  }
  for (const evaluator of [() => { throw Error(); }, () => ({}),
    (request) => ({ ...reply(request), correlation_id: "wrong" }),
    () => new Promise(() => {})]) {
    const record = await observe(pre, evaluator, 5);
    assert.equal(record.decision, "UNKNOWN");
    assert.equal(record.reason, "bridge_failure");
    assert.equal(record.mapping, "observe");
  }
});

test("post, cancellation, duplicate and malformed input never imply native outcome", async () => {
  const post = await observe({ hook_event_name: "PostToolUse", tool_response: "success" });
  assert.equal(post.effect, "not_observed");
  for (const data of ['{"hook_event_name":"PreToolUse","hook_event_name":"PostToolUse"}',
    "{", "", '"cancelled"', '{"hook_event_name":"Interrupt"}', "x".repeat(65537)]) {
    const out = sink(), err = sink();
    await run(Readable.from([data]), out.stream, err.stream);
    assert.equal(out.value(), "{}\n");
    assert.equal(JSON.parse(err.value()).decision, "UNKNOWN");
  }
  const first = await observe(pre, (r) => reply(r));
  const second = await observe(pre, (r) => reply(r));
  assert.equal(first.effect, "not_observed");
  assert.equal(second.effect, "not_observed");
});

test("standalone hook uses real evaluator and emits empty native response", () => {
  const result = spawnSync(process.execPath, ["adapters/codex/index.mjs"], {
    input: JSON.stringify(pre), encoding: "utf8", timeout: 5000,
  });
  assert.equal(result.status, 0);
  assert.equal(result.stdout, "{}\n");
  assert.equal(JSON.parse(result.stderr).decision, "DENY");
});
