// Uninstalled, OBSERVE-only Claude Code hook fixture.
import { randomUUID } from "node:crypto";
import { pathToFileURL } from "node:url";
import { evaluateBridge } from "../bridge-transport.mjs";
import { createDecisionMapper } from "../decision-effect.mjs";

const MAX_BYTES = 4096;
const TIMEOUT_MS = 1000;
const decisions = new Set(["ALLOW", "DENY", "REUSE", "DEFER", "REQUIRE_APPROVAL", "UNKNOWN"]);
const mapper = createDecisionMapper();
const validId = (v) => typeof v === "string" && v.length > 0 && v.length <= 256 && !/[\x00-\x1f]/.test(v);

// Duplicate keys anywhere make the whole event ambiguous. False positives in
// nested objects are deliberately rejected rather than interpreted as trust.
export function parseEvent(bytes) {
  if (bytes.length > MAX_BYTES) throw new Error("oversized event");
  const text = new TextDecoder("utf-8", { fatal: true }).decode(bytes);
  const keys = [...text.matchAll(/"((?:[^"\\]|\\.)*)"\s*:/g)].map((m) => JSON.parse(`"${m[1]}"`));
  if (new Set(keys).size !== keys.length) throw new Error("ambiguous event");
  const event = JSON.parse(text);
  if (!event || typeof event !== "object" || Array.isArray(event)) throw new Error("invalid event");
  return event;
}

function validReply(value, id) {
  return value && Object.keys(value).sort().join(",") ===
    "capability_status,correlation_id,decision,observed_native_effect,protocol_version,reason" &&
    value.protocol_version === 1 && value.correlation_id === id && decisions.has(value.decision) &&
    typeof value.reason === "string" && /^[a-z_]{1,64}$/.test(value.reason) &&
    value.capability_status === "UNKNOWN" && value.observed_native_effect === "not_observed";
}

export function createAdapter(evaluator = evaluateBridge, timeout = TIMEOUT_MS) {
  const pending = new Map();
  const entries = [];
  function record(entry) {
    entries.push(entry);
    if (entries.length > 256) entries.shift();
  }
  return {
    records: () => entries.map((entry) => ({ ...entry })),
    async handle(event, { signal } = {}) {
      const name = event?.hook_event_name;
      const key = validId(event?.session_id) && validId(event?.tool_use_id)
        ? JSON.stringify([event.session_id, event.tool_use_id]) : null;
      if (name === "PostToolUseFailure") {
        const correlation = key === null ? null : pending.get(key) ?? null;
        if (key !== null) pending.delete(key);
        record({ kind: "failure", correlation, effect: "unknown", capability: "UNKNOWN" });
        return;
      }
      if (name !== "PreToolUse" || key === null || !validId(event?.tool_name)) {
        record({ kind: "invalid_or_unmatched", decision: "UNKNOWN", capability: "UNKNOWN", effect: "not_observed" });
        return;
      }
      if (pending.has(key)) {
        record({ kind: "duplicate", correlation: pending.get(key), decision: "UNKNOWN", capability: "UNKNOWN", effect: "not_observed" });
        return;
      }
      const id = randomUUID();
      if (pending.size >= 256) pending.delete(pending.keys().next().value);
      pending.set(key, id);
      const request = { protocol_version: 1, correlation_id: id, client: "Claude Code",
        client_version: "2.1.236-unverified", config: "unverified", mode: "observe",
        path: "unknown", native_permission: "unknown", operation: "unknown", target: "unknown" };
      let result;
      let reason = "bridge_failure";
      let timer;
      let abort;
      try {
        const cancellation = new Promise((_, reject) => {
          abort = () => reject(new Error("cancelled"));
          if (signal?.aborted) abort();
          else signal?.addEventListener("abort", abort, { once: true });
        });
        result = await Promise.race([
          Promise.resolve().then(() => evaluator(request)),
          new Promise((_, reject) => { timer = setTimeout(() => reject(new Error("timeout")), timeout); }),
          cancellation,
        ]);
        if (!validReply(result, id)) throw new Error("invalid response");
        reason = result.reason;
      } catch {
        result = { decision: "UNKNOWN" };
        if (signal?.aborted) reason = "cancelled";
      } finally {
        clearTimeout(timer);
        signal?.removeEventListener("abort", abort);
      }
      const mapping = mapper({ mode: "OBSERVE", nativeEffect: "unknown", decision: result.decision });
      record({ kind: "pre", correlation: id, decision: result.decision, reason,
        mapping: mapping.status, capability: "UNKNOWN", effect: "not_observed" });
    },
  };
}

// No output means no permission decision, including on malformed input/failure.
// Diagnostic stderr is sanitized; it does not claim client behavior.
async function main() {
  const chunks = [];
  let size = 0;
  for await (const chunk of process.stdin) {
    size += chunk.length;
    if (size <= MAX_BYTES) chunks.push(chunk);
  }
  const adapter = createAdapter();
  try {
    if (size > MAX_BYTES) throw new Error("oversized event");
    await adapter.handle(parseEvent(Buffer.concat(chunks)));
  } catch {
    await adapter.handle(null);
  }
  process.stderr.write(JSON.stringify(adapter.records()) + "\n");
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  main().catch(() => { process.stderr.write('[{"decision":"UNKNOWN","capability":"UNKNOWN"}]\n'); });
}
