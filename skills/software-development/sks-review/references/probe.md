# Contrastive Probe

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
