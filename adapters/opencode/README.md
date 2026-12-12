# OpenCode OBSERVE fixture adapter

This uninstalled experiment uses the V2 promise plugin hook shape found in
locally cached `@opencode/plugin` 2.4.2. The installed OpenCode 2.5.1 binary
does not expose its matching public declarations locally; compatibility and
plugin loading on 2.5.1 are unverified. No settings or client are changed.

`permission.evaluate` never mutates its event, including on failure or timeout.
It sends only fixed non-sensitive labels, the native effect and a random ID to
the bounded fixed Python bridge. A bounded in-memory snapshot holds the last
256 sanitized observations; it is neither durable logging nor capability
evidence. No input, result, command, target, agent or session identifier is
recorded. Execute before/after events are correlated using an internal bounded
map, not linked to permission events: the available permission hook has no
tool-call ID. Missing events, duplicate events and evictions remain unknown.
Only a true `codemode` flag is labeled; direct, agent, MCP and nested paths
cannot be authenticated from these hooks and remain unknown. Tool completion
is an observed hook status, not proof of native permission or real coverage.
No PROTECT or STRICT mode is activated.

Offline fixtures: `node --test adapters/opencode/adapter.test.mjs`. This is
not an installation, real-client test, or security boundary.
