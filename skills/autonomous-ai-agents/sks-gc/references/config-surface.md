# Config Surface GC

Read when the GC target is the agent's accumulated config — skills,
memory, hooks, permissions, MCP servers, scheduled jobs, caches — not
workspace or branch state. The body owns the doctrine (never
autonomous, soft-delete first, confirm each, log the run); this file
carries the channels and the scan shape.

## Channels

Each channel has its own staleness signal — never one rule everywhere.

- **Skills** (skill dirs): overlapping names; never triggered in
  recent use; domain mismatch with the actual work; broken or empty
  SKILL.md.
- **Memory** (memory files + index): multiple entries for one topic;
  contents contradicting newer entries; passed dates; orphans missing
  from the index; fragments that should merge.
- **Hooks** (hook scripts + config): scripts on disk referenced by no
  config; versions superseded by rewrites.
- **Permissions** (allow lists): duplicates; specific entries covered
  by a wildcard; one-off grants from past experiments.
- **MCP servers** (server configs): servers that fail to connect;
  functional duplicates; long-unused.
- **Scheduled jobs** (cron entries, reminders): fired one-shots older
  than 30 days; jobs whose target scripts no longer exist.
- **Caches and logs** (cache, history, snapshot dirs): sort by size
  and mtime; propose items >30 days old and large.

## Scan shape

1. Scan all channels, or the subset the operator names. Collect
   candidates with: path, channel, the signal that flagged it, size,
   last-modified.
2. Rank by confidence (broken/orphaned = high; merely old = low) and
   present as a numbered table; cap each run at ~20 candidates — GC is
   periodic, not exhaustive.
3. Confirm one by one. For each candidate show the evidence, then ask
   per item; the operator can stop at any point.
4. Soft-delete confirmed items: rename aside (a `.disabled` suffix for
   skills and hooks) or move to a dated trash dir. Config files that
   cannot carry comments (JSON): back the file up, record each removed
   entry verbatim in the log, then edit. Hard-delete only on explicit
   ask.
5. Log the run: timestamp, items actioned, undo instructions. Keep the
   log — "when did I disable that, and why" comes up more often than
   expected.
6. Report: reclaimed size, channels still healthy, suggested next
   review date.

## Anti-patterns

- **Bulk approval.** "Delete all 15? [y/n]" defeats the design. One
  item, one decision.
- **Hard-deleting on the first pass.** Without a trash copy or a
  rename-aside, the run did it wrong.
- **Treating "old" as "dead".** A skill untouched for 60 days may be
  seasonal. Age is a signal, not a verdict — that is why a human
  confirms.
- **Cleaning memory by truncation.** Merging two contradicting memory
  files means reading both and keeping the newer truth, not deleting
  the longer one.
- **Wandering outside the config surface.** Config GC never touches
  source trees — that is refactoring, a different skill.
- **Two overlapping skills.** Prefer disabling the one with the weaker
  trigger description — it is the one that was probably never firing.
