# Issue Sweep: Staleness and Silence Detection

Read on an org-scope issue sweep, or on request. This is step 2b of
`SKILL.md`; it reads open issues only (PRs are a different surface) and
records per item: repo, number, class, age.

Classes:

- Unlabeled or unassigned older than 48h (triage assigns every unassigned
  item the default participant).
- Awaiting a first reply for 7+ days.
- Duplicate clusters on the same root cause or object reference — never on
  title similarity alone, spot-check each cluster.

Age gates apply to the LAST activity (`updatedAt`), never to `createdAt`
alone.

Completion check: repo enumeration pages every non-archived repo with
`--paginate`, because `--limit 100` silently truncates bigger orgs;
every actionable class is recorded with its age.

A pattern spanning issues or repos becomes ONE summary issue in the repo
where it belongs, linking its members — body shape per `sks-edit`
`references/github-text.md`. Field
assignment is step 3, not a summary issue. The sweep closes nothing;
answerable question comments route to `references/notification-sweep.md`
rules.

## Close discipline

Read the whole thread and sort each issue before asking anything:

| Finding | What to do |
| --- | --- |
| Done, and proven live now | propose the close, with the proof |
| Done, but the thread leaves closing to its owner | report it; its owner decides the close |
| Overtaken: the thing it names is gone or was replaced | propose "not planned", naming what replaced it |
| Small and clear | open the PR; the issue stays open until it lands and works |
| Needs a decision | one question with a recommendation |
| Still true | leave it, fix its metadata only |

A verdict of "definition met" is still a report line awaiting the user's
explicit close; state it as `close <N>` so the decision is one word. Put the
proposed closes in one question, grouped by row and each with its reason, so
that one answer settles them. An issue reserved to its owner joins the question
only when the person asked is that owner; otherwise it waits for the owner's
word. A request to sweep is not that answer. A bot account's comment is not the
owner's nod. When the go-ahead comes, re-read each
issue, since it may have moved, and close with the evidence that decided it:

- **Measure the claim live before closing.** Rule and mechanics are in
  `SKILL.md` Pitfalls ("Checked task-list items are measured, not read"):
  a criterion that names CI is settled by reading the workflow's runs,
  not by the ticket's narrative.
- **Close with a criteria table**: one row per criterion, met / not met,
  and the measurement; the residual the ticket does *not* cover is a
  separate line, never read as delivered. Then move the card — closing
  an issue does not, per `references/project-v2-cards.md`.

## Missing structure

When asked what structure is still missing, answer with a measurement:
count open issues citing another member by number and the milestone-less
share. One or no citation among the residue is a set of independent
units — say so and stop; never manufacture a grouping to give the report
a finding. What stays actionable is a re-parenting onto an existing epic
or a dependency edge the prose already states, both gated writes, never
a new epic. Name each unwritten gap with the decision it needs (which
milestone, which option) so the next message can be the answer — a gap
called "actionable" without the write is an open promise read as done.

Report what the sweep could not reach, such as a repo where the app is not
installed, apart from what it read and left alone.
