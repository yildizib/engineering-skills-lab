# Changed executable Python line measurement

Run from the repository root with an exact committed candidate SHA:

```sh
python3 -B tests/coverage/python/measure.py \
  --candidate FULL_CANDIDATE_SHA -- \
  python3 -B -m unittest discover -s tests
```

The default base is `55657bd66e81181735733943fc7e7e8a4a774d7d`. An
explicit `--base FULL_BASE_SHA` is available for fixture validation. Both
IDs must be full commit IDs; the test command runs in a temporary `git archive`
of the candidate, not the current checkout. A failing command, no changed
executable Python lines, missing records, or invalid/mismatched records fails
the measurement. The JSON summary reports numerator, denominator, missed
lines by file and the number of reporting Python processes. Changed files
never imported are included as missed.

The tool derives changed candidate lines from zero-context Git diffs and
executable lines from recursively compiled Python bytecode. A temporary
`sitecustomize.py` uses the standard-library tracing API in Python processes
that inherit the environment, including children spawned through Node and
stdio. The output is Python-only; JavaScript requires its separate tool. Run the
fixture tests with:

```sh
python3 -B -m unittest discover -s tests/coverage/python -p 'test_measure.py'
```

## Limitations

The test runner must inherit `PYTHONPATH` and the `PY_COVERAGE_*` variables.
Python `-I`, `-S`, environment sanitization, alternate hosts, replacement of the
trace function, native extensions, abrupt termination (`os._exit`, signals),
and detached children can evade or lose records. A successful parent record
does not prove every child was instrumented: verify relevant child execution
and process counts separately. Concurrent processes get separate files; this
is not tamper-resistant against code in the tested process. The injected
`sitecustomize` takes precedence over a project's own module of that name.
Archive symlinks must resolve within the snapshot; hard links and other special
entries are rejected.
The interpreter running the tool determines bytecode line mapping, which can
vary by Python version. Tests must be offline and self-contained; dependencies,
clients, downloads and external services are not provisioned. The trace is
evidence for exercised lines, not behavior, branch or acceptance coverage.
