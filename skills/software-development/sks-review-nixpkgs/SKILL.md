---
name: sks-review-nixpkgs
description:
  "Use when reviewing an upstream NixOS/nixpkgs PR: build every
  changed package with nixpkgs-review and check the diff against
  nixpkgs conventions."
version: 0.1.0
author: Automata
license: Apache-2.0
metadata:
  hermes:
    tags:
      - code-review
      - nixpkgs
      - pull-requests
    related_skills:
      - sks-review
platforms:
  - linux
  - macos
  - windows
---

# Nixpkgs Review

The upstream NixOS/nixpkgs strategy of the `sks-review` family:
build every changed package with `nixpkgs-review`, then check the
diff against nixpkgs conventions before deciding on approval.
Reports only — never auto-approve or merge an upstream PR without
the maintainer's go-ahead. The procedure detail lives in
`references/nixpkgs.md`; this skill routes to it and holds the
invariants.

## When to Use

- "review this nixpkgs PR", "is this package update good to merge"
- Requested as a reviewer on an upstream NixOS/nixpkgs PR
- Any PR touching `pkgs/`, `pkgs/by-name/`, `nixos/modules/`,
  `lib/`, `pkgs/test/`, or `nixos/tests/` in nixpkgs

Don't use for org-repo PRs — `sks-review` owns the core pass there.

## Procedure

1. Load `references/nixpkgs.md` and follow its Procedure and
   Pitfalls sections. Done when every changed package is built and
   an added test hook has actually run.
2. Apply the `sks-review` invariants: severity labels, the flag
   discipline, and reports only. Done when the verdict names the
   build evidence (`built`/`failed` counts, exact PR number).

## Pitfalls

- A test that did not run is often a missing hook, not a missing
  test. The full pitfall list lives in `references/nixpkgs.md`.

## Verification

Done when the diff passes the convention checks in the reference,
`nixpkgs-review pr <N>` reports the changed packages built with
any added tests passing, and the built binaries were exercised.

## See also

- `sks-review` — the core PR pass and its invariants.
