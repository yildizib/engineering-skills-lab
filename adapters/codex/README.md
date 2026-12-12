# Codex OBSERVE fixture hook

This is an uninstalled, offline experiment for the Codex 0.175.0 command-hook
shape. It reads one JSON event from stdin, emits `{}` and writes a sanitized
observation to stderr. It does not configure or launch Codex. Both the hook
schema and `{}` behavior on this version are unverified; synthetic tests do not
prove that Codex invokes the hook, respects the response, or preserves native
permissions. Never use this fixture as a protection boundary.

`PreToolUse` calls the real shared stdio evaluator with fixed anonymous labels
and native permission `unknown`; `PostToolUse` and other events remain unknown.
No event field, tool name, configuration, response, or approval is trusted as
authority. The shared mapper runs only in OBSERVE. No request or raw tool input
is logged. Records have no cross-process correlation: duplicate, missing,
cancelled and reordered events cannot establish a native effect. `write_stdin`,
Agent, MCP, hosted tools, subagents, cancellation, native denial, and all
coverage remain UNKNOWN/DEGRADED, even if an event names them.

The handler catches bridge failures and timeouts and returns the same empty
response. Absent hooks, failure to start the process, process termination, broken
stdout, and client-enforced `onFailure: block` are outside its control. In
particular, a blocking failure policy cannot guarantee OBSERVE; trusted and
untrusted configurations and failure policies have not been exercised in a
client. Do not configure `onFailure: block` for this OBSERVE fixture or claim
failure safety when the hook cannot run. PROTECT, STRICT, read exceptions,
native denial precedence and capability promotion are not implemented.

Run offline: `node --test adapters/codex/adapter.test.mjs`. This requires the
existing Node and Python runtimes and the repository's shared bridge; it has no
package or independent distribution artifact. No client, settings, network,
credentials, installation or rollback are tested.
