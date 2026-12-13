import test from "node:test";
import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { fileURLToPath } from "node:url";
import { createAdapter, parseEvent } from "./index.mjs";

const script = fileURLToPath(new URL("./index.mjs", import.meta.url));
const pre = (tool_name = "Bash", tool_use_id = "call") =>
  ({ hook_event_name: "PreToolUse", session_id: "session", tool_use_id, tool_name });
const failure = (tool_use_id = "call") =>
  ({ hook_event_name: "PostToolUseFailure", session_id: "session", tool_use_id });
const reply = (request, decision = "DENY") => ({ protocol_version: 1,
  correlation_id: request.correlation_id, decision, reason: "native_denial",
  capability_status: "UNKNOWN", observed_native_effect: "not_observed" });

test("real shared stdio evaluator observes without granting or denying", async () => {
  const adapter = createAdapter();
  await adapter.handle(pre());
  const [entry] = adapter.records();
  assert.equal(entry.decision, "DENY");
  assert.equal(entry.reason, "unknown_native_permission");
  assert.equal(entry.mapping, "observe");
  assert.equal(entry.effect, "not_observed");
});

test("native hook CLI is silent for valid, malformed and duplicate input", () => {
  for (const input of [JSON.stringify(pre()), "{", '{"hook_event_name":"PreToolUse","hook_event_name":"other"}']) {
    const run = spawnSync(process.execPath, [script], { input, encoding: "utf8" });
    assert.equal(run.status, 0);
    assert.equal(run.stdout, "");
    assert.equal(JSON.parse(run.stderr)[0].capability, "UNKNOWN");
  }
});

test("Agent, subagent and MCP labels never establish identity or permission", async () => {
  const requests = [];
  const adapter = createAdapter((request) => { requests.push(request); return reply(request, "ALLOW"); });
  for (const [i, name] of ["Agent", "mcp__server__tool", "Read"].entries()) {
    await adapter.handle({ ...pre(name, String(i)), agent_id: "untrusted", permission: "deny" });
  }
  assert.equal(requests.length, 3);
  for (const request of requests) {
    assert.equal(request.native_permission, "unknown");
    assert.equal(request.path, "unknown");
    assert.equal(request.operation, "unknown");
    assert.equal(request.mode, "observe");
  }
  assert.ok(adapter.records().every((record) => record.mapping === "observe"));
});

test("failure ordering, duplicate and missing events do not invent effects", async () => {
  const adapter = createAdapter((request) => reply(request));
  await adapter.handle(failure());
  await adapter.handle(pre());
  await adapter.handle(pre());
  await adapter.handle(failure());
  await adapter.handle(failure());
  const records = adapter.records();
  assert.equal(records[0].correlation, null);
  assert.equal(records[2].kind, "duplicate");
  assert.equal(records[3].correlation, records[1].correlation);
  assert.equal(records[3].effect, "unknown");
  assert.equal(records[4].correlation, null);
});

test("unavailable, failed, timeout, invalid and cancelled evaluator remain OBSERVE", async () => {
  const cancelled = new AbortController();
  cancelled.abort();
  const evaluators = [
    () => { throw Error("missing"); },
    () => Promise.reject(Error("failed")),
    () => new Promise(() => {}),
    (request) => ({ ...reply(request), correlation_id: "wrong" }),
    () => new Promise(() => {}),
  ];
  for (const [i, evaluator] of evaluators.entries()) {
    const adapter = createAdapter(evaluator, 5);
    await adapter.handle(pre(), i === 4 ? { signal: cancelled.signal } : {});
    assert.equal(adapter.records()[0].decision, "UNKNOWN");
    assert.equal(adapter.records()[0].mapping, "observe");
    assert.equal(adapter.records()[0].reason, i === 4 ? "cancelled" : "bridge_failure");
  }
});

test("wire values cannot choose mode or native denial; input remains unchanged", async () => {
  const event = { ...pre(), mode: "PROTECT", native_permission: "deny", tool_input: { command: "secret" } };
  const before = structuredClone(event);
  const adapter = createAdapter((request) => reply(request));
  await adapter.handle(event);
  assert.deepEqual(event, before);
  assert.equal(adapter.records()[0].mapping, "observe");
  assert.ok(!JSON.stringify(adapter.records()).includes("secret"));
});

test("malformed and oversized events are unknown", async () => {
  for (const input of ['{"x":1,"x":2}', "[]", Buffer.from([0xff]), "x".repeat(4097)]) {
    assert.throws(() => parseEvent(Buffer.from(input)));
  }
  const adapter = createAdapter();
  await adapter.handle(null);
  await adapter.handle({ ...pre(), tool_use_id: "" });
  assert.ok(adapter.records().every((entry) => entry.decision === "UNKNOWN"));
});
