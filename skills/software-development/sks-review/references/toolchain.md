# Toolchain

The entrypoints are the scripts in `scripts/`; this file carries
their contracts, one section per script.

## Topic verification

`scripts/verify_topic.py` is the verification procedure every
knowledge-base topic ships behind. Run it before shipping a topic
change:

```bash
python3 scripts/verify_topic.py <topic> [--base <rev>] [--skill <path>]
```

The default target skill is `sks-edit`; `--skill` points the same
procedure at any knowledge-base skill laid out as
`references/<topic>.md` plus `evals/<topic>.json`.

## Stages

1. **rumdl** over `references/<topic>.md` (the repo markdown gate).
2. **Deterministic checks** — the eval file parses, names the base
   skill (`skill_name` equals the frontmatter `name`, which equals
   the directory), carries unique ids with non-empty
   prompt/expected_output/assertions, and every unattributed
   own-skill `` `references|scripts|evals/...` `` pointer in the
   topic file resolves on disk. Pointers attributed to another
   skill are that skill's own check.
3. **Contrastive probe** (only with `--base <rev>`) — the topic
   body at that revision against the current body over the topic's
   assertions; any regression fails the run.

Stage 2 never grades assertion truth — assertions are
judge-graded by design (see the probe section below). The procedure
proves the topic is well-formed and internally pointed; whether
the prose satisfies its assertions stays a judgement call.

## Contrastive probe

`scripts/probe.py` grades whether a rewrite regressed: it runs one
assertion set over an old body and a new body and reports
regressions (true to false) and gains (false to true).

```bash
python3 scripts/probe.py old.md new.md evals.json
python3 scripts/probe.py --self-check
```

## Grading semantics

Grading is literal containment: an assertion holds when every
content word of four or more letters appears in the body, with
code spans matched verbatim. Assertions in this catalog are
written for judged grading, so the probe never proves an assertion
true in the judged sense — it proves the words survived the
rewrite. Pre-check a new assertion with `probe.grade(body,
assertion)` before shipping it.

## Use

Run the probe after any restructure of a graded body: extract the
old body at the base revision (`jj file show`), grade both sides
with the unchanged assertion set, and treat regressions as
blocking until the missing words return naturally or the assertion
is deliberately rewritten. `verify_topic.py --base` runs this
stage for a topic; `sks-curate` owns the curation doctrine around
it.

## Eval harness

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
