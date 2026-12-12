# Guard bridge protocol v1

This is a proposed shared interface for thin OpenCode, Codex and Claude Code
adapters, not an installed integration or evidence of client behavior. Run
`python3 -B scripts/guard_bridge.py` locally with binary UTF-8 JSON Lines on
stdin and stdout. Each complete input line, including its newline, is limited
to 4096 bytes. Each complete line produces one compact JSON response. The
process stops after an oversized or unterminated frame; malformed complete
frames receive a denial and processing may continue. EOF exits. An adapter
must treat timeout, missing/invalid output, process failure, unsupported version
or an uninterpretable response as `UNKNOWN`, not an authorization or a policy
denial. In OBSERVE it records the failure and leaves the original operation
and native permission untouched. In PROTECT it holds potentially protected
work where the client supports that; otherwise it reports `DEGRADED`, not an
observed denial. No mode may turn Lab `ALLOW` into native permission.

The request is exactly the following fields, without extras or duplicate
keys: `protocol_version` is the integer `1` (not a boolean); all others are
nonempty strings of at most 256 Unicode characters without ASCII control
characters. `native_permission` is `allow`, `ask`, `deny`, or `unknown`.
`operation` and `target` are adapter-normalized labels, not executable
commands. `path` identifies the client tool path, not necessarily a file
path. The metadata and normalization are untrusted claims, not identity,
authorization, verification, capability evidence, or observed effects.
Avoid secrets, raw commands, prompts and personal paths in the fields.

The response always has exactly `protocol_version` (1), `correlation_id`
(the validated request value, otherwise null), `decision`, `reason`,
`capability_status` and `observed_native_effect`. The decision vocabulary is
`ALLOW`, `DENY`, `REUSE`, `DEFER`, `REQUIRE_APPROVAL`, `UNKNOWN`; the current
bridge only returns `DENY`: native denial wins and other input cannot establish
verified identity. Reasons include `native_denial`, `unverified_identity`,
`unknown_native_permission`, `invalid_request`, `unsupported_version`,
`oversized_or_incomplete_frame` and `evaluator_failure`. Capability is
always `UNKNOWN` and the observed effect always `not_observed`. They are
separate from the Lab decision, not client observations. No approval,
reservation or work is created. Even a future `ALLOW` would mean only no Lab
objection, never a native permission grant. In PROTECT, unsupported `REUSE` or
`DEFER` must hold where possible and communicate the reason, never fake
success or poll; OBSERVE only records them.

The shared pure mapping and reusable fixtures are `adapters/decision-effect.mjs`
and `adapters/decision-effect.test.mjs`. Only the trusted host integration may
select effective mode or establish the identity of a fixed native read tool.
Wire labels, user-supplied names and shell words are not verification. A
verified read with `UNKNOWN` has no Lab objection but still follows native
ask/allow/deny. The mapping is not activation of PROTECT or STRICT; real
client hold capability, tool identity and integration remain unverified.

Illustrative requests (each is one line):

OpenCode:
```json
{"protocol_version":1,"correlation_id":"oc-1","client":"OpenCode","client_version":"2.5.1","config":"fixture","mode":"observe","path":"tool","native_permission":"allow","operation":"download","target":"package"}
```
```json
{"protocol_version":1,"correlation_id":"oc-1","decision":"DENY","reason":"unverified_identity","capability_status":"UNKNOWN","observed_native_effect":"not_observed"}
```

Codex:
```json
{"protocol_version":1,"correlation_id":"cx-1","client":"Codex","client_version":"0.175.0","config":"fixture","mode":"observe","path":"tool","native_permission":"deny","operation":"install","target":"package"}
```
```json
{"protocol_version":1,"correlation_id":"cx-1","decision":"DENY","reason":"native_denial","capability_status":"UNKNOWN","observed_native_effect":"not_observed"}
```

Claude Code:
```json
{"protocol_version":1,"correlation_id":"cc-1","client":"Claude Code","client_version":"2.1.236","config":"fixture","mode":"observe","path":"tool","native_permission":"unknown","operation":"download","target":"package"}
```
```json
{"protocol_version":1,"correlation_id":"cc-1","decision":"DENY","reason":"unknown_native_permission","capability_status":"UNKNOWN","observed_native_effect":"not_observed"}
```
