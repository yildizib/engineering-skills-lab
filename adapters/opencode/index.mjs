// Experimental OBSERVE-only adapter. No client configuration is installed here.
import { randomUUID } from "node:crypto";
import { createDecisionMapper } from "../decision-effect.mjs";
import { evaluateBridge } from "../bridge-transport.mjs";
export { evaluateBridge, parseReply } from "../bridge-transport.mjs";

const TIMEOUT_MS = 1000;
const decisions = new Set(["ALLOW", "DENY", "REUSE", "DEFER", "REQUIRE_APPROVAL", "UNKNOWN"]);
const validId = (value) => typeof value === "string" && value.length > 0 && value.length <= 256;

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
      const cleanupErrors = [];
      for (const registration of registrations.reverse()) {
        try {
          await registration.dispose();
        } catch (cleanupError) {
          cleanupErrors.push(cleanupError);
        }
      }
      if (cleanupErrors.length) {
        throw new AggregateError([error, ...cleanupErrors], "Hook registration and cleanup failed");
      }
      throw error;
    }
    return async () => {
      if (activeAdapter === adapter) activeAdapter = undefined;
      const cleanupErrors = [];
      for (const registration of registrations.reverse()) {
        try {
          await registration.dispose();
        } catch (error) {
          cleanupErrors.push(error);
        }
      }
      if (cleanupErrors.length) throw new AggregateError(cleanupErrors, "Hook cleanup failed");
    };
  },
};
