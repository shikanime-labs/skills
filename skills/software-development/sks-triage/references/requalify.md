# Requalify a Previously Triaged Item

Loaded by `sks-triage` step 4 when requalifying a previously triaged
item (Requalify #N, or evidence moved).

Per-item procedure lives in the per-kind skill; the invariants below bind
requalification on every kind and are not restated there.

Fill-empty and requalify are the two modes of steps 2–3. An item already
carrying metadata re-enters triage when its **evidence moved**: the body
edited after triage, comments stating facts the metadata predates, a linked
PR's diff outgrowing its labels, or — discussions — replies changing the
lifecycle state. Per-kind evidence classes live in the child skills.

Requalification runs the same discover-first guard and meaning-match rules,
over the current evidence, changing only fields whose derivation changed.
Two rules distinguish it from fill:

- **Never silent.** Every changed field posts a trail comment on the item —
  field, old value and new value, and the evidence that forced it. Fill
  only adds; requalification mutates metadata a reader may have relied on.
  The trail comment also lists the fields deliberately kept unchanged with
  the reason — a reader cannot distinguish "re-derived and kept" from
  "missed".

- **State is a field too.** Study first; the verdict drives the acceptance
  ledger before any close. Ticks come only from verified evidence
  (Gate 2 in `sks-converge/references/pr-resolve.md`); impossible criteria
  are struck with a comment,
  never dropped (`sks-issue`). During a sweep report the verdict and close
  nothing — deliberate closure is `issue-scope.md` + `issue-close.md`
  territory.

  - ready — metadata set, card Status `Ready`; ledger stays open.
  - **completed** / **duplicate** / **not planned** / **blocked by another
    issue** — report the verdict only. Verdict mechanics, criterion strikes,
    close reasons, blocked-by links and card moves belong to
    `issue-scope.md`.

- **Links move too.** The issue↔PR Development link is metadata like the
  rest: requalification re-derives it from the current evidence — stale
  link removed (`removeCloseIssueReferences`), missing link added
  (`addCloseIssueReferences`), trail comment old → new. Mechanics in
  `pr-scope.md` (Development link) and `references/issue.md`.
  The parent link is re-derived the same way: read the parent's
  `state`/`stateReason` in the same pass — a closed parent (e.g. closed
  `duplicate` of a canonical epic) makes the link stale; re-parent to the
  verifiably open successor (`removeSubIssue` + `addSubIssue`, trail comment
  first, REST `sub_issues` read-back; mechanics in `references/issue.md`
  and `references/issue-clustering.md`).

- **Report old and new.** Step 5 lists each requalified field with both
  values and the evidence; items whose evidence did not move are reported
  as untouched no-ops.

**Prove the ordering before re-deriving**: metadata-set events
timestamped before the newest comment or body edit are the moved-evidence
signal; when nothing postdates the last metadata event, the item is an
untouched no-op. The cheapest probe is the envelope itself (`updated_at`
vs `created_at` vs the newest comment). Three rules from the grounding
playbook in `references/evidence-grounding.md` bind every requalification:

- A no-op still cites the evidence — report the check WITH the moved
  evidence cited; a silent skip reads as "evidence not looked at". A
  verification comment that corrects the body's measurements supersedes
  the body.
- **A human-decision gate outranks execution** — when the moved evidence
  defers disposition to a human, the closure is a REPORTED candidate even
  on an explicit requalify dispatch.
- **A closure note is not proof the successor lives** — "moved to #M" /
  "tracked in #M": resolve #M's state in the same pass; only a successor
  verifiably open counts as the work continuing.
