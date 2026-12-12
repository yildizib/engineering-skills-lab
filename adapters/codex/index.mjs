// Uninstalled, OBSERVE-only command hook. Event fields are untrusted claims.
import { randomUUID } from "node:crypto";
import { pathToFileURL } from "node:url";
import { createDecisionMapper } from "../decision-effect.mjs";
import { evaluateBridge } from "../bridge-transport.mjs";

const MAX_INPUT = 65536;
const TIMEOUT = 1000;
const decisions = new Set(["ALLOW", "DENY", "REUSE", "DEFER", "REQUIRE_APPROVAL", "UNKNOWN"]);
const mapDecision = createDecisionMapper();

// A single invocation cannot reliably correlate events across hook processes.
export async function observe(event, evaluator = evaluateBridge, timeout = TIMEOUT) {
  const kind = event && !Array.isArray(event) && typeof event === "object" &&
    ["PreToolUse", "PostToolUse"].includes(event.hook_event_name)
    ? event.hook_event_name : "unknown";
  const record = { event: kind, decision: "UNKNOWN", reason: "unsupported_event",
    mapping: "observe", capability: "UNKNOWN", coverage: "DEGRADED", effect: "not_observed" };
  if (kind !== "PreToolUse") return record;
  const id = randomUUID();
  const request = { protocol_version: 1, correlation_id: id, client: "Codex",
    client_version: "0.175.0-unverified", config: "unverified", mode: "observe",
    path: "unknown", native_permission: "unknown", operation: "unknown", target: "unknown" };
  try {
    let timer;
    const result = await Promise.race([
      Promise.resolve().then(() => evaluator(request)),
      new Promise((_, reject) => { timer = setTimeout(() => reject(new Error("timeout")), timeout); }),
    ]).finally(() => clearTimeout(timer));
    if (!result || result.protocol_version !== 1 || result.correlation_id !== id ||
        !decisions.has(result.decision) || typeof result.reason !== "string" ||
        !/^[a-z_]{1,64}$/.test(result.reason) || result.capability_status !== "UNKNOWN" ||
        result.observed_native_effect !== "not_observed") throw new Error("invalid reply");
    record.decision = result.decision;
    record.reason = result.reason;
  } catch {
    record.reason = "bridge_failure";
  }
  record.mapping = mapDecision({ mode: "OBSERVE", nativeEffect: "unknown",
    decision: record.decision }).status;
  return record;
}

export async function run(input, output, diagnostic, evaluator = evaluateBridge) {
  let chunks = [];
  let size = 0;
  let overflow = false;
  try {
    for await (const chunk of input) {
      const bytes = Buffer.from(chunk);
      size += bytes.length;
      if (size > MAX_INPUT) { overflow = true; chunks = []; break; }
      chunks.push(bytes);
    }
    let event;
    if (!overflow) {
      const text = new TextDecoder("utf-8", { fatal: true }).decode(Buffer.concat(chunks));
      // Duplicate keys cannot establish even the event type.
      const keys = [...text.matchAll(/"((?:[^"\\]|\\.)*)"\s*:/g)].map((m) => JSON.parse(`"${m[1]}"`));
      if (new Set(keys).size === keys.length) event = JSON.parse(text);
    }
    const record = await observe(event, evaluator);
    diagnostic.write(JSON.stringify(record) + "\n");
  } catch {
    // Malformed input, I/O and evaluator failures never become a hook denial.
    try { diagnostic.write('{"event":"unknown","decision":"UNKNOWN","coverage":"DEGRADED"}\n'); } catch {}
  }
  output.write("{}\n");
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  await run(process.stdin, process.stdout, process.stderr);
}
