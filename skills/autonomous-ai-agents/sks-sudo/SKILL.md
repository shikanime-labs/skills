---
name: sks-sudo
description: >-
  Use when a gh operation must run under a different org identity: lock, switch
  to the agent account, confirm the flip, restore the operator.
version: 0.5.1
author: Automata
license: Apache-2.0
metadata:
  catalog:
    role: transient
    depends_on: []
  hermes:
    tags:
      - github
      - gh-cli
      - identity
    related_skills:
      - sks-dev
      - sks-pr
      - sks-land
      - sks-harness
platforms:
  - linux
  - macos
  - windows
---

# Identity Switch

Run a scoped `gh` operation under a different org identity. `gh` has no
`GH_USER` selection (<https://github.com/cli/cli/issues/12145>); switching
the active account is the only mechanism, and it is global — it rewrites
the shared config under every concurrent `gh` call on the machine. Never
switch outside the identity lock, never leave the flip past the restore.
Account inventory and the default identity live in
`references/shikanime.md`.

## When to Use

Transient: the skill whose step needs another identity loads it. A user asks
for that step, not for this skill.

- A push, PR post, comment, review, or API read must land under the agent
  identity while the operator identity is active — or the reverse.
- A workflow skill instructs an identity switch, e.g. `sks-land` Gate 3.

Not for git commit identity — the account switch does not touch
`user.email` or signing config. Token-only reads take the identity's token
without switching — the command lives in `references/github.md`.

## Procedure

The lock script with its restore trap, the switch, the two proof reads and
the token-only read live in `references/github.md` — read it before step 1.

Track the switched section in the execution ledger: one entry per procedure
step, marked complete only when the step's proof has run (the login read for
the flip, the status read for the restore), and marked skipped when a step
does not apply — the ledger is the execution record; status prose only
reports outcomes. Read `sks-task` for the ledger toolset.

1. Acquire the identity lock — a switched section without it races every
   concurrent `gh` call. The lock is a `mkdir` with a bounded wait (60 tries,
   0.5 s apart, then `BLOCKED: identity lock held` and exit 1) and an EXIT
   trap that restores the default identity and removes the lock.

2. Record the active identity — restoration is checked, not guessed. Read
   the account status; it names every logged-in account.

3. Switch explicitly to `<target identity>`, verify the flip — the login
   must read back as the target — operate: the scoped operation, and only
   that.

4. Restore immediately and verify — the trap is crash insurance, not the
   excuse. `<default identity>` is whatever step 2 showed active, never a
   hardcoded account: it differs per host (agent hosts run as the agent
   account, workstations as the operator).

## Pitfalls

- **Do the discovery before the lock.** Read PR state, authors, head SHAs
  and run inventories under the default identity; the switched section holds
  only the writes and their read-back. Every switched second widens the
  window in which a concurrent `gh` call contends for the lock, and a target
  discovered mid-section forces a second one.
- **A brief's stated state is a claim, not a fact.** Reconcile it with live
  reads (author, head SHA, review state, run count) before the switch and
  report each discrepancy in the result. A peer's "APPROVED", "one run per
  head" or "N items" can be stale; writing against the claim acts on the
  wrong scope. That includes the identity: a
  brief's "you are X" does not make X active — the login read decides, and
  a missing target account means report back, not improvise.
- **Scope batch writes by exact full SHA or id, never by list position.** A
  batch scoped to "these heads" must match full SHAs, or an unrelated
  pending item in the same listing gets written too.
- **Concurrent switched sections are the incident class.** If step 1 reports
  BLOCKED, another switched section is live — wait, never bypass the lock.
- **Success lines are not proof.** Only the login read proves the flip and
  the status read proves the restore.
- **`GH_ACCOUNT=` and inline `GH_TOKEN=` do not cover git.** The HTTPS
  credential helper follows the ACTIVE account; prefer a locked switch when
  git operations ride along.
- **Per-account `GH_CONFIG_DIR` dirs would drop the lock entirely**, but the
  shared keyring does not yield tokens to a copied `hosts.yml` —
  bootstrapping one needs an interactive login per account. Ask the
  operator before relying on it.
- **An exported `GH_TOKEN`/`GITHUB_TOKEN` in a persistent shell overrides
  the switch** — it reports success while every call still
  authenticates as the env token's account. Unset both `GH_TOKEN` and
  `GITHUB_TOKEN` before the switched section — either overrides the stored
  credentials — and prove the flip before operating, not only after.
- **Confirm the target account is logged in BEFORE scripting a flow that
  needs it** — the status read lists every account; discovering
  mid-procedure that the target identity is missing (approval gate already
  scripted around it) burns the whole setup. A host that carries only the
  operator account cannot self-approve its own PRs — request the approval
  from the user instead of switching.
- **The reviews API rejects APPROVE from the PR author** — prove the active
  login differs from the PR author before the approve call, not after the
  rejection (the error and the check live in `references/github.md`).

## Verification

The status read names the identity recorded in step 2 as the active account
— the read lives in `references/github.md`.

## See also

- `sks-harness` — environment and harness facts, tool choice; read it first. The
  mapping table in its `references/harness.md` names, per surface, the skill
  that carries the concrete primitives (execution ledger, board, delegation,
  scheduler, operator surface).
- `sks-land` — Gate 3 approver posting; the canonical switch consumer.
- `sks-pr` — push identity rules; pushes go to `origin` under the agent
  identity.
- `sks-dev` — the dev loop that scopes when a switch is warranted.
