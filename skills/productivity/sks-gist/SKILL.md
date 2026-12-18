---
name: sks-gist
description:
  Use when a verified command, script, config, or output would be retyped or
  re-derived later — publish it as a gist for DRY reuse and link it from the
  artifact that motivated it.
version: 0.1.0
author: Automata
license: Apache-2.0
metadata:
  hermes:
    tags:
      - gist
      - github
      - reuse
    related_skills:
      - sks-investigate
      - sks-issue
      - sks-discussion
      - sks-bulk
      - sks-adversarial
      - sks-context
platforms:
  - linux
  - macos
  - windows
---

# Gist Reuse

Turn a verified artifact (command sequence, script, config, probe output) into
a secret GitHub gist when it would otherwise be retyped or re-derived, and
link the gist from the issue, discussion, PR, or transcript that produced it.
One-way capture: reusable **content** ships as a gist; a reusable **procedure**
ships as a catalog skill via `sks-edit` SKILL.md
instead.

## When to Use

- An investigation (`sks-investigate`) ends with a runnable script or command
  sequence worth keeping.
- An issue, discussion, or review needs an artifact longer than a comment
  holds (multi-file snippet, log excerpt, config).
- The same snippet is being retyped a second time — that is the DRY trigger.
- A batch run (`sks-bulk`) needs a helper script reachable by URL.

## Procedure

1. Create the gist from files; it is SECRET by default — never pass `-p`
   unless reuse requires discoverability:

   ```bash
   gh gist create <file>... -d "<what + when to reuse>" | grep -o '[0-9a-f]\{32\}$'
   ```

2. Link it where the motivation lives, full URL: issue or PR comment,
   discussion RFC, or the agent transcript summary. An unlinked gist is
   indistinguishable from a lost one.

3. Maintain by edit, not re-create — the URL is stable:

   ```bash
   gh gist edit <id> -a <file>... -d "<updated description>"
   ```

4. Delete when superseded (explicit consent required in agent runs):

   ```bash
   gh gist delete <id> --yes
   ```

## Promotion path

- A snippet reused across three or more sessions: author it as a catalog
  skill (`sks-edit` SKILL.md), grounded in the gist's edit history.
- A one-shot probe: discard instead; a gist nobody links is clutter.

## Pitfalls

- There is no `--secret` flag — gists are secret unless `-p`; the
  unknown-flag error is the tell you were about to pass a no-op.
- **Secret means unlisted, not private** — anyone holding the URL reads it.
  Tokens, credentials, and internal hostnames never go into gists.
- **`edit -a` renames the file when the name differs** — a rename changes the
  raw URL any consumer already embeds.
- **`delete` refuses without `--yes`** when stdin is not a TTY — agent runs
  must pass it.
- **`gh search gists` only searches your own gists** and takes no `--limit`;
  it is not a discovery tool.
- The handle in URLs and every subcommand is the full 32-hex id — do not
  shorten it.

## Verification

```bash
gh gist view <id> --files      # file list matches what you published
```

## See also

- `sks-context` — environment and harness facts, tool choice; read it
  first. The mapping file `sks-context` routes to for the harness in
  use carries the concrete primitives (execution ledger, board,
  delegation, scheduler, operator surface).
- `sks-edit` SKILL.md — promotion path when a snippet
becomes a procedure.
- `sks-investigate` — common producer of reusable artifacts.
- `sks-issue` / `sks-discussion` — where gists get linked.
- `sks-bulk` — batch runs consuming a gist-hosted helper.
- `sks-tldr` — a stable destination to link a gist from when the loop
  closes.
- `sks-adversarial` — sandbox probes; publish only what survives.

## Execution ledger

Track the work in the execution ledger: one entry per work item (gate, review
round, investigation phase, issue, or hypothesis check; one plain entry for a
single short action), marked complete only when the item's gate has passed and
the read-back confirms it, and marked skipped with a reason when the item does
not apply — the ledger is the execution record; status prose only reports
outcomes. Read `sks-context` for the ledger toolset of the harness in use.
`sks-task` routes the task notion.
