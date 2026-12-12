// Shared bounded transport to the fixed local Guard evaluator.
import { spawn } from "node:child_process";
import { fileURLToPath } from "node:url";

const bridge = fileURLToPath(new URL("../scripts/guard_bridge.py", import.meta.url));
const MAX_BYTES = 4096;
const TIMEOUT_MS = 1000;
const decisions = new Set(["ALLOW", "DENY", "REUSE", "DEFER", "REQUIRE_APPROVAL", "UNKNOWN"]);
const responseKeys = ["capability_status", "correlation_id", "decision", "observed_native_effect", "protocol_version", "reason"];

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
