---
name: sks-check
description: "Use when verifying a knowledge-base skill topic or writing a staged eval runner: topic verification checks, contrastive probe grading, the shared eval harness."
version: 0.1.0
author: Automata
license: Apache-2.0
metadata:
  hermes:
    tags:
      - testing
      - evals
      - verification
      - probe
    related_skills:
      - sks-edit
      - sks-audit
      - sks-curate
      - sks-dev
platforms:
  - linux
  - macos
  - windows
---

# Testing Toolchain

The shared Python toolchain every knowledge-base skill verifies
with. Surface fixtures stay with the surface skill — sweep scripts
in `sks-audit` `scripts/`, per-surface runners in `sks-audit`
`evals/` — this skill owns only the shared machinery under
`scripts/`: `probe.py`, `verify_topic.py`, `eval_harness.py`.

## Mental model

- Deterministic checks need no judgement: rumdl over the topic
  file, eval-file schema well-formed, every own-skill pointer
  resolving on disk.
- Assertions are judge-graded by design. The contrastive probe
  grades literal containment only to detect regressions between
  two revisions of a body.
- Runners stage offline fixtures, assert expected behaviour,
  print `EVAL PASS`, and clean up their own scratch state.

## Identify the need (match table)

| Need | Topic |
| --- | --- |
| Verify a topic before shipping | `references/verify.md` |
| Grade assertions across a rewrite | `references/probe.md` |
| Write a staged eval runner | `references/harness.md` |

## Ownership boundary

One owner per check: topic verification is `scripts/verify_topic.py`,
contrastive grading is `scripts/probe.py`, runner staging is
`scripts/eval_harness.py`. A skill that needs a check points at the
owner here and never copies the logic. Fixtures and assertions stay
per-surface; only the machinery mutualizes.

## Verification

`scripts/probe.py --self-check` passes, and
`scripts/verify_topic.py <topic>` (default target `sks-edit`) passes
for every topic before a toolchain change ships. This skill carries
no topic evals of its own shape — its base `evals/evals.json` grades
the routing above.

## See also

`sks-edit` (authoring conventions the checks enforce), `sks-audit`
(surface runners on this harness), `sks-curate` (probe doctrine),
`sks-dev` (the dev loop that runs verification).
