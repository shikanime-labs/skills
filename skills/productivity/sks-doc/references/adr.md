# Architecture Decision Records

Read this when recording an architecture decision, reading an existing one
("why did we choose X?"), or setting up `docs/adr/` for the first time.

## Contents

- [Format](#format)
- [Directory and index](#directory-and-index)
- [Capture workflow](#capture-workflow)
- [Reading existing ADRs](#reading-existing-adrs)
- [Detection signals](#detection-signals)
- [Do and don't](#do-and-dont)
- [Categories worth recording](#categories-worth-recording)

## Format

One decision per file, readable in two minutes, present tense ("We use X",
not "We will use X"):

```markdown
# ADR-NNNN: [Decision Title]

**Date**: YYYY-MM-DD
**Status**: proposed | accepted | deprecated | superseded by ADR-NNNN
**Deciders**: [who was involved]

## Context

What is the issue motivating this decision or change? Two to five
sentences: the situation, the constraints, the forces at play.

## Decision

What is the change we are proposing and/or doing? One to three sentences.

## Alternatives Considered

### Alternative 1: [Name]
- **Pros**: [benefits]
- **Cons**: [drawbacks]
- **Why not**: [specific reason this was rejected]

## Consequences

### Positive
- [benefits]

### Negative
- [trade-offs]

### Risks
- [risk and mitigation]
```

Lifecycle: `proposed → accepted → deprecated | superseded by ADR-NNNN`. A
superseded ADR always links its replacement; it is never deleted.

## Directory and index

```text
docs/
└── adr/
    ├── README.md              ← index of all ADRs
    ├── 0001-use-nextjs.md
    ├── 0002-postgres.md
    └── template.md            ← blank template for manual use
```

The index is a table in `docs/adr/README.md`:

```markdown
| ADR | Title | Status | Date |
| --- | --- | --- | --- |
| [0001](0001-use-nextjs.md) | Use Next.js as frontend | accepted | 2026-01-15 |
| [0002](0002-postgres.md) | PostgreSQL over MongoDB | accepted | 2026-01-20 |
```

## Capture workflow

1. **Initialize (first time only).** If `docs/adr/` does not exist, ask the
   user for confirmation before creating the directory, an index README,
   and a blank `template.md`. Never create files without explicit consent.
2. **Identify the decision** — extract the core architectural choice.
3. **Gather context** — what problem prompted it, what constraints exist.
4. **Document alternatives** — what else was considered and why each was
   rejected. "We just picked it" is not a rationale.
5. **State consequences** — what becomes easier, what gets harder, what is
   risky.
6. **Assign a number** — scan `docs/adr/` and increment.
7. **Confirm and write** — present the draft; write
   `docs/adr/NNNN-decision-title.md` only after explicit approval. If the
   user declines, discard the draft without writing any files.
8. **Update the index** — append the row to `docs/adr/README.md`.

## Reading existing ADRs

When asked "why did we choose X?": scan the index for relevant entries,
read the matching files, and present the Context and Decision sections. If
`docs/adr/` does not exist, say so and offer to start recording. If no ADR
matches, say so and offer to record one now.

## Detection signals

Explicit: "let's go with X", "we should use X instead of Y", "the trade-off
is worth it because...", "record this as an ADR".

Implicit — suggest recording, never auto-create: comparing frameworks or
libraries to a conclusion; a schema design choice with stated rationale;
an architecture pattern choice (monolith vs services, REST vs GraphQL); an
authentication or authorization strategy; a deployment choice made after
evaluating alternatives.

## Do and don't

- Be specific — "Use Prisma ORM", not "use an ORM".
- Record the why; the rationale matters more than the what.
- Include rejected alternatives; future readers need them.
- State consequences honestly; every decision has trade-offs.
- Keep it short — a Context section over ten lines is too long.
- Do not record trivial decisions — naming and formatting do not need
  ADRs.
- Backfilled records of past decisions note the original date.
- Superseded decisions link their replacement; they never go stale silent.

## Categories worth recording

| Category | Examples |
| --- | --- |
| Technology choices | Framework, language, database, cloud provider |
| Architecture patterns | Monolith vs services, event-driven, CQRS |
| API design | REST vs GraphQL, versioning, auth mechanism |
| Data modeling | Schema design, normalization, caching strategy |
| Infrastructure | Deployment model, CI/CD, monitoring stack |
| Security | Auth strategy, encryption, secret management |
| Testing | Test framework, coverage targets, E2E vs integration balance |
| Process | Branching strategy, review process, release cadence |
