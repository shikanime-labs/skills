# Codebase Guides

Read this when producing a code walkthrough — a guided path for one named
reader — or an onboarding guide for an unfamiliar repo. Both are
reader-targeted artifacts built from real reconnaissance, never from
guesses.

## Contents

- [Walkthroughs](#walkthroughs)
- [The persona table](#the-persona-table)
- [Anchor verification](#anchor-verification)
- [Step shapes](#step-shapes)
- [The description rule](#the-description-rule)
- [Narrative arc](#narrative-arc)
- [Walkthrough anti-patterns](#walkthrough-anti-patterns)
- [Onboarding guides](#onboarding-guides)
- [Reconnaissance](#reconnaissance)
- [Guide template](#guide-template)
- [Guide rules](#guide-rules)

## Walkthroughs

A walkthrough is a narrative for a specific reader: what they are looking
at, why it matters, what path to follow next. It should feel like a path,
not an inventory.

Produce the walkthrough artifact only — never modify source code as part of
it. When the reader uses the CodeTour extension, emit
`.tours/<persona>-<focus>.tour` JSON files with a deterministic, readable
path; otherwise write the same steps as a markdown page in `docs/`.

## The persona table

Decide the persona and depth from the request:

| Request shape | Persona | Suggested depth |
| --- | --- | --- |
| "onboarding", "new joiner" | new joiner | 9-13 steps |
| "quick tour", "vibe check" | quick look | 5-8 steps |
| "architecture" | architect | 14-18 steps |
| "tour this PR" | PR reviewer | 7-11 steps |
| "why did this break" | RCA investigator | 7-11 steps |
| "security review" | security reviewer | 7-11 steps |
| "explain how this feature works" | feature explainer | 7-11 steps |
| "debug this path" | bug fixer | 7-11 steps |

Write for the actual reader, not a generic engineer. For a PR walkthrough,
cover the changed files first; in a monorepo, scope to the relevant
packages instead of touring everything.

## Anchor verification

Every file path and line anchor must be real: confirm the file exists, the
line numbers are in range, and a selection matches the exact block. For
volatile files, prefer a pattern anchor. Never guess line numbers. The
first step anchors to a real file or directory, never to prose alone.

When the artifact format ties steps to a revision (CodeTour's `ref`), pick
it deliberately: a PR walkthrough points at the PR branch — never the base
— because new files do not exist on the base yet, and every step on a new
file then fails to open. When unsure, leave the ref out so files are read
from disk.

## Step shapes

- **Directory** — orient the reader to a module.
- **File + line** — the default step: the file, the line, and why it
  matters.
- **Selection** — when one code block matters more than the whole file.
- **Pattern** — when exact lines may drift.
- **URI** — a PR, issue, or doc link, when helpful.
- **Content** — sparingly, usually only a closing step; never the first.

## The description rule

Each step description answers four things (SMIG): **S**ituation — what the
reader is looking at; **M**echanism — how it works; **I**mplication — why
it matters for this persona; **G**otcha — what a smart reader might miss.
Keep descriptions compact, specific, and grounded in the actual code.

## Narrative arc

1. Orientation.
2. Module map.
3. Core execution path.
4. One edge case or gotcha.
5. Closing — what the reader can now do, not a recap.

## Walkthrough anti-patterns

| Anti-pattern | Fix |
| --- | --- |
| Flat file listing | Tell a story with dependency between steps |
| Generic descriptions | Name the concrete code path or pattern |
| Guessed anchors | Verify every file and line first |
| Too many steps for a quick tour | Cut aggressively |
| First step is prose-only | Anchor the first step to a real file or directory |
| Persona mismatch | Write for the actual reader |

## Onboarding guides

An onboarding guide makes an unfamiliar repo legible in two minutes. It
adds structural insight the README lacks; it never copies the README.

## Reconnaissance

Gather signals without reading every file — glob and grep first, read
selectively only for ambiguous signals:

1. Package manifests: `package.json`, `go.mod`, `Cargo.toml`,
   `pyproject.toml`, `pom.xml`, `Gemfile`, and friends.
2. Framework fingerprints: framework config files at the repo root.
3. Entry points: `main.*`, `index.*`, `app.*`, `server.*`, `cmd/`,
   `src/main/`.
4. Directory snapshot: top two levels, ignoring generated and vendored
   directories.
5. Config and tooling: linters, formatters, task runners, containers, CI,
   env examples.
6. Test structure: test directories and config; the test file naming
   convention.

Then map: the tech stack (languages, frameworks, database, build tools,
CI); the architecture pattern (monolith, monorepo, services, serverless;
API style); each top-level directory to its purpose; and one request traced
end to end (entry → validation → business logic → database). Detect
conventions: file naming, error-handling style, async patterns, and — from
recent branches and commits — branch naming, commit style, and PR
workflow. Skip git-convention detection when the history is shallow or
absent, and say so.

## Guide template

```markdown
# Onboarding Guide: [Project]

## Overview
[Two or three sentences: what it does and who it serves]

## Tech Stack
| Layer | Technology | Version |

## Architecture
[Diagram or description of how components connect]

## Key Entry Points
- **API routes**: ...
- **UI pages**: ...
- **Database**: ...

## Directory Map
[Top-level directory → purpose]

## Request Lifecycle
[One request traced from entry to response]

## Conventions
[Naming, error handling, testing, git workflow]

## Common Tasks
[Dev server, tests, linter, migrations, build commands]

## Where to Look
| I want to... | Look at... |
```

## Guide rules

- Verify, don't guess: when a config says one framework and the code uses
  another, trust the code.
- Flag unknowns: "could not determine the test runner" beats a wrong
  answer.
- Stay concise: scannable in two minutes; details belong in the code, not
  the guide.
- Do not list every dependency — only the ones that shape how you write
  code; do not explain obvious directory names.
- The same reconnaissance feeds the repo's agent-instruction file: enhance
  an existing one rather than replacing it, call out what was added or
  changed, and keep it focused.
