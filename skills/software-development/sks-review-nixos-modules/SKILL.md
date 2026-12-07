---
name: sks-review-nixos-modules
description:
  "Use when reviewing a NixOS-module repo PR (knix, machines,
  manifests class): file-relative path literals, stub-module
  claims, sops recipients."
version: 0.1.0
author: Automata
license: Apache-2.0
metadata:
  hermes:
    tags:
      - code-review
      - nixos
      - nix
      - pull-requests
    related_skills:
      - sks-review
      - sks-edit-nix
platforms:
  - linux
  - macos
  - windows
---

# NixOS Module Review

The NixOS-module slice of the `sks-review` family: the generic
pass misses these repos, so their path literals, stub-module eval
claims, and sops recipients get their own checks. The detail
lives in `references/nixos-modules.md`; this skill routes to it
and holds the load-bearing rules inline.

## When to Use

- PRs in NixOS-module repos (knix, machines, manifests class)
- A diff adds `sopsFile`, `secretGenerator`, or other path
  literals inside a Nix module

Don't use for upstream NixOS/nixpkgs PRs — `sks-review-nixpkgs`
owns those.

## Procedure

1. Load `references/nixos-modules.md` and run every section.
   Done when each section records a pass or a posted finding.
2. Path literals resolve relative to the file's own directory.
   Prove each by realizing with `builtins.path`, never by eyeballing.
   Done when every touched literal realizes cleanly.
3. `nix flake check` never instantiates `nixosModule` and
   proves nothing about the module; a stub-module eval claim
   does not cover path literals. Done when realization, not
   eval, is the cited proof.
4. Audit sops recipients host by host against the machines
   checkout. Done when every new recipient is accounted for per
   host, or the claim is posted as unverified.

## Pitfalls

- A stubbed `sops.secrets` option passes `sopsFile` through as a
  plain value and never realizes it, so a broken path evaluates
  cleanly and breaks only at `nixos-rebuild` time.

## Verification

Done when every touched path literal is realized, every sops
recipient is checked host by host, and each failure is posted as
a finding under the `sks-review` flag test.

## See also

- `sks-review` — the core PR pass this slice supplements.
- `sks-edit-nix` — the authoring conventions for the same repos.
