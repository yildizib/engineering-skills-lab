# Claude Code 2.1.236 OBSERVE hook fixture

This is an uninstalled, offline experiment, not a client integration or security
boundary. `index.mjs` accepts one synthetic native hook JSON object on stdin,
emits no stdout permission decision and exits without intentionally blocking.
Sanitized diagnostic records go to stderr; they are not durable audit logs.
No settings, hook ordering or other hooks are modified. Run fixture tests with
`node --test adapters/claude-code/adapter.test.mjs`.

PreToolUse sends only fixed, unverified labels and a random ID to the actual
shared stdio evaluator. Neither the tool name, agent metadata, permission
claims nor the evaluator response can grant native permission or select mode.
Native denial remains native: no allow response or override is emitted.
PostToolUseFailure is an observed hook event, not proof of native denial,
cancellation or a particular effect. Missing, malformed, duplicate and
out-of-order events are UNKNOWN. Repeated keys, including identical keys in
different nested objects, are conservatively rejected.

In-memory correlation is bounded and only available when multiple synthetic
events are passed to one adapter instance; separate native hook processes do
not share it. Evictions and missing events are unknown. Agent/subagent and MCP
visibility and tool identity cannot be established from wire fields. A bridge
failure, invalid response, timeout or synthetic cancellation records UNKNOWN
and leaves OBSERVE unchanged. Cancelling an evaluator promise does not prove
its underlying work stopped. An absent or killed hook cannot record itself.
The adapter does not assume blocking-on-hook-error or Interrupt support.

T1 did not execute native hooks on 2.1.236: ordering, actual native denial,
failure, cancellation and tool-path coverage are UNKNOWN; effective protection
is DEGRADED. No PROTECT or STRICT mode is enabled. Fixture results and
diagnostics are not evidence of live-client behavior.
