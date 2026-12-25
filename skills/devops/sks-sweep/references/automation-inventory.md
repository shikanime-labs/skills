# Automation Inventory

Read when the task is an evidence-first inventory of what automation is
live, broken, redundant, or missing — cron jobs, CI workflows, local
hooks, MCP servers, connectors, wrappers — before fixing anything. The
sweep is read-only unless the operator explicitly asked for fixes.

## Inventory the real surface

Read the live surface before theorizing: repo hooks and local hook
scripts, CI and scheduled workflows, MCP configs and enabled servers,
connector-backed integrations, wrapper scripts and automation
entrypoints. Group them by surface — local runtime, repo CI, connected
external systems, messaging, billing, monitoring — so overlap is
visible.

## Classify by live state

Every item gets a live-state category and a problem type:

- Live state: configured, authenticated, recently verified, stale or
  broken, missing.
- Problem: active breakage, auth outage, stale status, overlap or
  redundancy, missing capability.

Do not claim a tool is live just because a skill or config references
it — "present in config" is not "working".

## Trace the proof path

Back every important claim with a concrete source: file path, workflow
run, hook log, config entry, recent command output, exact failure
signature. When the current state is ambiguous, say so directly instead
of pretending the audit is complete.

## End with keep / merge / cut / fix-next

For each overlapping or suspect surface, return one call — keep, merge,
cut, fix next. The value is collapsing noisy automation into one
canonical lane, not preserving every historical path. Do not merge or
delete overlapping surfaces until the evidence table exists, and do not
fix lower-value redundancy before naming the broken high-signal path.

## Pitfalls

- Do not answer from memory when the live inventory can be read.
- Do not widen an inventory request into a rewrite — the operator asked
  for inventory first.
