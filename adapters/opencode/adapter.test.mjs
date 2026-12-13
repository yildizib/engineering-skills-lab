import { test } from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { spawnSync } from "node:child_process";
import plugin, { createAdapter, evaluateBridge, observationSnapshot, parseReply } from "./index.mjs";

const answer = (request, decision = "DENY") => ({
  protocol_version: 1, correlation_id: request.correlation_id, decision,
  reason: "unverified_identity", capability_status: "UNKNOWN", observed_native_effect: "not_observed",
});

test("observe never changes native effects or leaks input to evaluator", async () => {
  const requests = [];
  const adapter = createAdapter(async (request) => { requests.push(request); return answer(request, "ALLOW"); });
  for (const effect of ["allow", "ask", "deny"]) {
    const event = { effect, action: "secret-command", resources: ["/private/secret"] };
    await adapter.permission(event);
    assert.equal(event.effect, effect);
    assert.equal(event.action, "secret-command");
  }
  assert.deepEqual(requests.map((request) => request.native_permission), ["allow", "ask", "deny"]);
  assert.ok(!JSON.stringify(requests).includes("secret"));
  assert.ok(!JSON.stringify(adapter.records()).includes("secret"));
});

test("unknown, rejected, malformed, timeout preserve native ask", async () => {
  for (const evaluator of [async () => { throw Error(); }, async () => ({}), () => new Promise(() => {})]) {
    const adapter = createAdapter(evaluator, 5);
    const event = { effect: "ask" };
    await adapter.permission(event);
    assert.equal(event.effect, "ask");
    assert.equal(adapter.records()[0].decision, "UNKNOWN");
  }
});

test("actual stdio bridge denies untrusted input", async () => {
  const adapter = createAdapter();
  await adapter.permission({ effect: "allow" });
  assert.equal(adapter.records()[0].decision, "DENY");
  assert.equal(adapter.records()[0].reason, "unverified_identity");
});

test("malformed subprocess response on successful close is rejected", () => {
  const directory = fs.mkdtempSync(path.join(os.tmpdir(), "lab-fake-python-"));
  try {
    fs.writeFileSync(path.join(directory, "python3"), "#!/bin/sh\nprintf 'invalid\\n'\n", { mode: 0o755 });
    const script = `
      import { evaluateBridge } from ${JSON.stringify(new URL("../bridge-transport.mjs", import.meta.url).href)};
      try { await evaluateBridge({ correlation_id: "fixture" }); process.exitCode = 1; }
      catch (error) { if (error.message !== "invalid response") process.exitCode = 2; }
    `;
    const run = spawnSync(process.execPath, ["--input-type=module", "-e", script], {
      env: { ...process.env, PATH: `${directory}${path.delimiter}${process.env.PATH}` }, encoding: "utf8",
    });
    assert.equal(run.status, 0, run.stderr);
  } finally {
    fs.rmSync(directory, { recursive: true, force: true });
  }
});

test("strict response framing rejects duplicate, malformed, oversized, mismatched and extra", () => {
  const request = { correlation_id: "id" };
  const valid = JSON.stringify(answer(request)) + "\n";
  assert.equal(parseReply(Buffer.from(valid), "id").decision, "DENY");
  for (const raw of ["{}\n", valid + valid, valid.replace('"decision":', '"decision":"ALLOW","decision":'),
    valid.replace('"id"', '"other"'), valid.replace("}\n", ',"extra":1}\n'), "x".repeat(4097)]) {
    assert.throws(() => parseReply(Buffer.from(raw), "id"));
  }
});

test("tool events correlate and never expose inputs; missing, duplicate and separate paths", () => {
  const adapter = createAdapter();
  for (const [index, path] of ["direct", "agent", "code_mode", "mcp", "nested"].entries()) {
    const event = { sessionID: "private", id: String(index), codemode: path === "code_mode", input: "secret" };
    adapter.before(event);
    adapter.before(event);
    adapter.after({ ...event, status: "completed", result: "secret" });
  }
  adapter.after({ sessionID: "other", id: "missing", status: "error" });
  adapter.before({});
  const records = adapter.records();
  for (let i = 0; i < 15; i += 3) {
    assert.equal(records[i].correlation, records[i + 1].correlation);
    assert.equal(records[i].correlation, records[i + 2].correlation);
  }
  assert.equal(records[6].path, "code_mode");
  assert.equal(records[9].path, "unknown");
  assert.equal(records[15].correlation, null);
  assert.equal(records[16].correlation, null);
  assert.ok(!JSON.stringify(records).includes("secret"));
});

test("V2 hooks register and dispose without client config", async () => {
  const hooks = new Map();
  let disposed = 0;
  const hook = async (name, callback) => { hooks.set(name, callback); return { dispose: async () => { disposed++; } }; };
  const cleanup = await plugin.setup({ permission: { hook }, tool: { hook } });
  assert.deepEqual([...hooks.keys()], ["evaluate", "execute.before", "execute.after"]);
  await hooks.get("evaluate")({ effect: "deny" });
  assert.equal(observationSnapshot()[0].native, "deny");
  await cleanup();
  assert.equal(disposed, 3);
  assert.deepEqual(observationSnapshot(), []);
});

test("normal teardown attempts every disposer in reverse order and aggregates failures", async () => {
  const hooks = new Map();
  const calls = [];
  const afterFailure = new Error("after disposal failed");
  const beforeFailure = new Error("before disposal failed");
  const hook = async (name, callback) => {
    hooks.set(name, callback);
    return { dispose: async () => {
      calls.push(name);
      if (name === "execute.after") throw afterFailure;
      if (name === "execute.before") throw beforeFailure;
      hooks.delete(name);
    } };
  };
  const cleanup = await plugin.setup({ permission: { hook }, tool: { hook } });
  await hooks.get("evaluate")({ effect: "deny" });
  assert.equal(observationSnapshot().length, 1);
  await assert.rejects(cleanup(), (error) =>
    error instanceof AggregateError &&
    error.message === "Hook cleanup failed" &&
    error.errors.length === 2 && error.errors[0] === afterFailure && error.errors[1] === beforeFailure);
  assert.deepEqual(calls, ["execute.after", "execute.before", "evaluate"]);
  assert.deepEqual([...hooks.keys()], ["execute.before", "execute.after"]);
  assert.deepEqual(observationSnapshot(), []);
});

test("partial hook registration failure removes earlier hooks and propagates the original error", async () => {
  const hooks = new Map();
  const calls = [];
  const failure = new Error("fixture registration failure");
  const event = { effect: "ask", action: "unchanged" };
  const hook = async (name, callback) => {
    calls.push(`register:${name}`);
    if (name === "execute.after") throw failure;
    hooks.set(name, callback);
    return { dispose: async () => { calls.push(`dispose:${name}`); hooks.delete(name); } };
  };
  await assert.rejects(plugin.setup({ permission: { hook }, tool: { hook } }), (error) => error === failure);
  assert.deepEqual(calls, ["register:evaluate", "register:execute.before", "register:execute.after",
    "dispose:execute.before", "dispose:evaluate"]);
  assert.equal(hooks.size, 0);
  assert.deepEqual(event, { effect: "ask", action: "unchanged" });
  assert.deepEqual(observationSnapshot(), []);
});

test("failed disposal still attempts all cleanup and reports both errors", async () => {
  const hooks = new Map();
  const disposed = [];
  const failure = new Error("fixture registration failure");
  const cleanupFailure = new Error("fixture disposal failure");
  const hook = async (name, callback) => {
    if (name === "execute.after") throw failure;
    hooks.set(name, callback);
    return { dispose: async () => {
      disposed.push(name);
      if (name === "execute.before") throw cleanupFailure;
      hooks.delete(name);
    } };
  };
  await assert.rejects(plugin.setup({ permission: { hook }, tool: { hook } }), (error) =>
    error instanceof AggregateError && error.errors[0] === failure && error.errors[1] === cleanupFailure);
  assert.deepEqual(disposed, ["execute.before", "evaluate"]);
  assert.deepEqual([...hooks.keys()], ["execute.before"]);
  assert.deepEqual(observationSnapshot(), []);
});
