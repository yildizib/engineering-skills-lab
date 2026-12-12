# Offline changed-executable-line coverage

Requires Git and a local Node version supporting `node:test`, V8 coverage,
Inspector `Debugger.getPossibleBreakpoints`, and `vm.SourceTextModule`
(tested with Node 26.8.2). No package installation or client is required.
Run from the repository root:

```sh
node --no-warnings --experimental-vm-modules --test tests/coverage/coverage.test.mjs
node --no-warnings --experimental-vm-modules tests/coverage/changed.mjs \
  55657bd66e81181735733943fc7e7e8a4a774d7d <full-clean-candidate-sha>
```

The second command requires that exact candidate as clean HEAD and an ancestor
base. It discovers all changed production `adapters/**/*.mjs` (excluding
`*.test.mjs`), maps V8 possible breakpoints without running adapter modules,
and runs all adapter fixtures with `NODE_V8_COVERAGE` in a fresh temporary
directory. For each breakpoint, it uses the smallest containing V8 range; a
line is hit if any of its breakpoints was hit in any process. It intersects
those executable lines with added lines in the base-to-candidate diff.

An unloaded mapped file is reported as `UNLOADED`, with all executable lines
missed. Empty source lists, mappings, coverage, missing mapped coverage across
all sources, empty changed-executable totals, failed fixtures and dirty or
incorrect candidates are errors. Temporary coverage is removed on exit.
The negative controls verify an uncovered branch and uncalled function, an
unloaded file and empty reports. V8 executable lines are not physical lines;
multiple branches on one line may be partially missed even if the line is hit.
The range attribution is a lightweight V8 method, not independently validated
against a separate coverage engine. It does not measure Python or real clients.
