// Experimental OBSERVE-only adapter. No client configuration is installed here.
import { spawn } from "node:child_process";
import { randomUUID } from "node:crypto";
import { fileURLToPath } from "node:url";
import { createDecisionMapper } from "../decision-effect.mjs";

const bridge = fileURLToPath(new URL("../../scripts/guard_bridge.py", import.meta.url));
const MAX_BYTES = 4096;
const TIMEOUT_MS = 1000;
const decisions = new Set(["ALLOW", "DENY", "REUSE", "DEFER", "REQUIRE_APPROVAL", "UNKNOWN"]);
const responseKeys = ["capability_status", "correlation_id", "decision", "observed_native_effect", "protocol_version", "reason"];
const validId = (value) => typeof value === "string" && value.length > 0 && value.length <= 256;

// The bridge has a flat response. Reject duplicate JSON keys before parsing.
export function parseReply(bytes, id) {
  if (bytes.length > MAX_BYTES || bytes.at(-1) !== 10) throw new Error("invalid response");
  const text = new TextDecoder("utf-8", { fatal: true }).decode(bytes);
  if (text.slice(0, -1).includes("\n")) throw new Error("multiple responses");
  const keys = [...text.matchAll(/"((?:[^"\\]|\\.)*)"\s*:/g)].map((match) => JSON.parse(`"${match[1]}"`));
  if (new Set(keys).size !== keys.length) throw new Error("duplicate keys");
  const value = JSON.parse(text);
  if (!value || Array.isArray(value) || typeof value !== "object" ||
      JSON.stringify(Object.keys(value).sort()) !== JSON.stringify(responseKeys) ||
      value.protocol_version !== 1 || value.correlation_id !== id ||
      !decisions.has(value.decision) || typeof value.reason !== "string" ||
      !/^[a-z_]{1,64}$/.test(value.reason) || value.capability_status !== "UNKNOWN" ||
      value.observed_native_effect !== "not_observed") throw new Error("invalid response");
  return value;
}

export function evaluateBridge(request, timeout = TIMEOUT_MS) {
  return new Promise((resolve, reject) => {
    const child = spawn("python3", ["-B", bridge], { stdio: ["pipe", "pipe", "ignore"] });
    const chunks = [];
    let size = 0;
    let settled = false;
    const finish = (error, value) => {
      if (settled) return;
      settled = true;
      clearTimeout(timer);
      if (error) { child.kill(); reject(error); } else resolve(value);
    };
    const timer = setTimeout(() => finish(new Error("timeout")), timeout);
    child.on("error", () => finish(new Error("bridge unavailable")));
    child.stdin.on("error", () => finish(new Error("bridge input failure")));
    child.stdout.on("data", (chunk) => {
      size += chunk.length;
      if (size > MAX_BYTES) finish(new Error("oversized response"));
      else chunks.push(chunk);
    });
    child.on("close", (code) => {
      if (code !== 0) return finish(new Error("bridge failure"));
      try { finish(null, parseReply(Buffer.concat(chunks), request.correlation_id)); }
      catch { finish(new Error("invalid response")); }
    });
    child.stdin.end(JSON.stringify(request) + "\n");
  });
}

export function createAdapter(evaluator = evaluateBridge, timeout = TIMEOUT_MS) {
  const records = [];
  const calls = new Map();
  const mapDecision = createDecisionMapper();
  const record = (entry) => {
    records.push(entry);
    if (records.length > 256) records.shift();
  };
  return {
    records: () => records.map((item) => ({ ...item })),
    async permission(event) {
      const id = randomUUID();
      const native = ["allow", "ask", "deny"].includes(event?.effect) ? event.effect : "unknown";
      const request = { protocol_version: 1, correlation_id: id, client: "OpenCode",
        client_version: "2.5.1-unverified", config: "unverified", mode: "observe",
        path: "unknown", native_permission: native, operation: "unknown", target: "unknown" };
      try {
        let timer;
        const result = await Promise.race([
          Promise.resolve().then(() => evaluator(request)),
          new Promise((_, reject) => { timer = setTimeout(() => reject(new Error("timeout")), timeout); }),
        ]).finally(() => clearTimeout(timer));
        if (!result || result.correlation_id !== id || !decisions.has(result.decision) ||
            result.protocol_version !== 1 || result.capability_status !== "UNKNOWN" ||
            result.observed_native_effect !== "not_observed" || typeof result.reason !== "string" ||
            !/^[a-z_]{1,64}$/.test(result.reason)) throw new Error("invalid response");
        const mapping = mapDecision({ mode: "OBSERVE", nativeEffect: native, decision: result.decision });
        record({ kind: "permission", id, native, decision: result.decision, reason: result.reason, mapping: mapping.status,
          capability: "UNKNOWN", effect: "not_observed" });
      } catch {
        const mapping = mapDecision({ mode: "OBSERVE", nativeEffect: native, decision: "UNKNOWN" });
        record({ kind: "permission", id, native, decision: "UNKNOWN", reason: "bridge_failure", mapping: mapping.status,
          capability: "UNKNOWN", effect: "not_observed" });
      }
    },
    before(event) {
      if (!validId(event?.sessionID) || !validId(event?.id)) {
        record({ kind: "before", correlation: null, path: "unknown", effect: "not_observed" });
        return;
      }
      const key = JSON.stringify([event.sessionID, event.id]);
      if (calls.has(key)) {
        record({ kind: "duplicate_before", correlation: calls.get(key), path: "unknown", effect: "not_observed" });
        return;
      }
      if (calls.size >= 256) calls.delete(calls.keys().next().value);
      const correlation = randomUUID();
      calls.set(key, correlation);
      record({ kind: "before", correlation, path: event.codemode === true ? "code_mode" : "unknown",
        effect: "not_observed" });
    },
    after(event) {
      const key = validId(event?.sessionID) && validId(event?.id)
        ? JSON.stringify([event.sessionID, event.id]) : null;
      const correlation = key === null ? null : calls.get(key) ?? null;
      if (key !== null) calls.delete(key);
      record({ kind: "after", correlation, path: event?.codemode === true ? "code_mode" : "unknown",
        effect: event?.status === "completed" ? "completed" : event?.status === "error" ? "error" : "unknown" });
    },
  };
}

let activeAdapter;
export function observationSnapshot() {
  return activeAdapter?.records() ?? [];
}

export default {
  id: "lab-guard-observe",
  async setup(context) {
    const adapter = createAdapter();
    const registrations = [];
    try {
      registrations.push(await context.permission.hook("evaluate", adapter.permission));
      registrations.push(await context.tool.hook("execute.before", adapter.before));
      registrations.push(await context.tool.hook("execute.after", adapter.after));
      activeAdapter = adapter;
    } catch (error) {
      for (const registration of registrations.reverse()) await registration.dispose();
      throw error;
    }
    return async () => {
      if (activeAdapter === adapter) activeAdapter = undefined;
      for (const registration of registrations.reverse()) await registration.dispose();
    };
  },
};
