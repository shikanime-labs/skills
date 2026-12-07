# Eval Harness

`scripts/eval_harness.py` is the shared staging contract for
surface eval runners. A runner stages offline fixtures against
the surface sweep or tool, asserts the expected behaviour per
stage, prints `EVAL PASS`, and deletes its scratch state.

## API

- `fail(message)` — print the failure and exit non-zero.
- `stage(n, title)` — print a stage banner.
- `passed(message)` — print the `EVAL PASS` line.
- `load_sweep(path)` — import a sweep script as a module for
  in-process stage checks.
- `run_sweep(sweep, py, state, out_path)` — run the sweep as a
  subprocess (`--state`, `--dry-run`), output captured to a file.

## Runner shape

```python
work = Path(tempfile.mkdtemp())
try:
    stage(1, "...")
    # fixtures via Path.write_text, assertions via fail()
finally:
    shutil.rmtree(work, ignore_errors=True)
passed("...")
```

Runners live with their surface (`evals/run-eval-<topic>.py` in
the owning skill) and import the harness from this skill's
`scripts/`. Fixtures and assertions stay per-surface; a runner
that re-implements parsing, matching, or detection outside the
tool it exercises violates the boundary — flag it in the PR.
