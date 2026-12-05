---
name: sks-audit-workload-auth
description:
  "Use when auditing workload authentication failures: restartCount deltas checked for phrase-anchored auth markers in previous-container logs."
version: 0.1.0
author: Shikanime Deva, Hermes Agent
license: Apache-2.0
metadata:
  hermes:
    tags:
      - audit
    related_skills:
      - sks-audit
      - sks-audit-kubernetes-events
      - sks-issue
      - sks-fastlane
platforms:
  - linux
  - macos
  - windows
---

# Workload Auth Failures

`scripts/sweep-auth-failures.py` implements the surface; run it with the
fleet kubeconfig and `GH_TOKEN` set. Read: `kubectl get pods -A -o json`,
build a per-container restartCount map, and diff it against the previous
run's snapshot at
`/var/lib/hermes/.hermes/triage-state/auth-sweep-state.json` (first run
records the baseline and files nothing). For every container whose delta is
non-zero, grep `kubectl logs <pod> -n <ns> -c <container> --previous` for
the phrase-anchored marker set —
`Unauthorized|image pull access denied|authentication required|no basic auth
credentials|x509|certificate signed by unknown authority`. Bare `401`/`403`
numerals are forbidden markers: as substrings they hit UUIDs, klog
timestamps and byte counts in ordinary logs — measured 10/20 false
positives at refine time. Dedup on namespace plus workload identity (pod
name with its hash suffix stripped), and file one comment per new identity
on shikanime-labs/manifests#3628 (a new issue referencing #3628 if it is
closed); the snapshot is updated at the end of every run. Findings surface
a class the phase/restart-based surfaces miss by construction: pods
oscillating Running with auth-failing containers emit no Warning events.

Completion check: every non-zero restart delta carries a marker verdict, and
the snapshot file reflects the run.

Deep-dive commands: read `references/workload-auth.md` when investigating a
finding, filing, or running the synthetic-reproduction eval.
