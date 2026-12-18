# GitHub Text Authoring

Single home for the prose rules every GitHub surface repeats: body
formatting, mention escaping, link hygiene, evidence style, template
detection, report-block delivery, and the org identity envelope.
`sks-commit` (commit message), `sks-issue` (issue body/comments),
`sks-pr` (PR body), and `sks-discussion` (RFC) own their surface's
structure and procedure; they hand the writing rules to this skill
instead of restating them. `sks-comment` owns the comment mechanism —
extraction, the directed-value bar, look-back loop, update/rectification
— and hands its prose rules here.

## When to Use

- Writing or editing ANY GitHub text in the org: commit, issue, PR,
  discussion, review or issue comment.
- Reviewing an existing draft against the org's prose rules.

## Universal prose rules (every surface, every repo)

- **Language**: per the org's convention; org specifics (the shikanime
  family's English-everywhere rule and the French console twin) live in
  the sections below.
- **Free text, never wrapped**: GitHub bodies and messages render as-is.
  Never insert hard line breaks at a column width; write natural paragraphs,
  a blank line separates them. NEVER run `nix fmt` / `mdformat` over a body
  or message — those tools enforce an 80-column wrap that does not apply to
  GitHub text. Exception: some orgs' repos require an 80-col wrapped
  commit body — a repo-enforced override, see below.
- **Mention escaping**: a bare `@name` in prose pings that user/team. Wrap
  any literal `@` — NestJS `@Inject(x)`, decorators, config keys — in a code
  span or fenced block; only code disables mention parsing.
- **Parentheses**: never in prose. One is legal only as a code span or a
  verbatim quoted string; anything else is an aside — name the thing
  directly or cut it. File-side mechanics live in `sks-edit`
  references/markdown-prose.md.
- **Labeled fields are comma-separated under one label**: when a line carries
  multiple values (`Design:`, `Related:`, `Issue:`), write `Xxx: yyy, zzz` —
  never repeat the label (`Xxx: yyy` + `Xxx: zzz` is a defect).
- **Standalone refs use `#N`**: when a reference stands alone (own line,
  list item, or `Related:` field), `#N` renders as a rich link — the
  interface expands it to show the issue title text. Prefer it over a URL.
  Cross-repo refs carry their owner: full URL or `owner/repo#N`. Mid-sentence
  `#N` only highlights, which is fine — leave it.
- **Clickable links**: a real URL in prose is an inline Markdown link, never
  a bare URL or a URL inside a code span — those do not render as links. Put
  the URL in the link text (`[https://...](https://...)`) when the URL is the
  reference, so the displayed text is clickable; a shorter descriptive label
  is fine when clearer. Placeholder and template URLs (`<org>`, `OWNER/REPO`,
  `<host>`) and URLs that are part of a command or config stay literal.
- **Voice pass on voice-led prose**: a draft meant to persuade or
  announce — release notes, announcements, summaries, docs intros —
  passes through `sks-humanize` before delivery: strip the AI tells,
  restore a human voice. Every skill's end-of-loop final message runs
  the same pass through `sks-tldr`. Technical instructions stay under
  `sks-edit`.
- **Terse, conclusion first**: lead with the conclusion, back it with cited
  evidence, stop. Never wrap an aside in parentheses — prose, bullets, or
  command comments alike; restate it as its own sentence or cut it. The
  operator strips parentheticals on sight. Asides that recur become sections;
  asides that don't, get cut.
- **Evidence over narration**: cite concrete proof — the exact `- old` →
  `+ new` diff lines, or command output through a fenced block — never a
  prose summary of what the output "shows".
- **Disclosure color follows journalism practice**: classify every fact
  before it enters a public surface — black, gray, or white. Black (off the
  record: credentials, tokens, keys, personal data, internal-only documents)
  never appears, not even redacted-by-name. Gray (background: true but not
  for attribution — internal hostnames, unreleased features, incidents,
  financial figures, partner names under NDA) is generalized or abstracted
  until the detail is no longer attributable, or moved to a private surface.
  White (on the record: already public — merged diffs, public docs, CI
  output) is cited as-is. Same rule for corporate information: internal
  business facts are gray by default until the org publishes them. When the
  color is unsure, it is gray — asking is cheap, republishing a retraction
  is not.
- **Mermaid**: encourage a diagram (`flowchart TD` and friends) when a
  visual aids the reader — GitHub renders Mermaid inline in issue and PR
  bodies. It reinforces the prose, never substitutes for it.
- **Tooling discipline**: NEVER pass a body inline via `--body "..."` /
  `-m "..."` with shell expansion — backticks and `$` get mangled and bodies
  silently truncate or empty. Write to a file, pass `--body-file`, then
  re-read the stored body to verify what landed.
- **Generated bodies inherit their generator's defects**: when deriving a
  body from a sibling script or template, grep the result for `Closes #`,
  `pulls/`, and `merge <n>` lines before posting and fix stale numbers —
  old issue/PR/repo references in a landed body misroute auto-close and
  cross-links.

## Per-surface structure (the shape, not the prose)

| Surface       | Owner            | Shape                                     |
| ------------- | ---------------- | ----------------------------------------- |
| Commit        | `sks-commit`     | Plain-English imperative title + trailers |
| Issue body    | `sks-issue`      | Repo/org template; fallback otherwise     |
| Issue comment | `sks-issue`      | One subject; findings, not status chatter |
| PR body       | `sks-pr`         | Repo/org template; fallback otherwise     |
| Discussion    | `sks-discussion` | Context + open questions; no criteria     |

Fallback shapes apply only when every probed location comes back empty; a
template — repo or org — replaces them and is filled with its own headings
verbatim.

Structure is owned by the surface skill. This skill never merges shapes —
an issue body never borrows the PR template and vice versa; that leak is
a defect. A discussion carries context and open questions, never
acceptance criteria.

## Templates: query, then conform

No body shape lives in the skills — each surface queries the repo first and
uses whatever template GitHub presents. GitHub looks in the repo `.github/`,
then the repo root, then `docs/`; a repo with no template of its own gets
the org `.github` repo's templates at the same locations. Probe before
writing:

```bash
# PR templates — repo level; repeat with repos/<org>/.github (404 = absent)
gh api repos/<org>/<repo>/contents/.github --jq '.[].name' \
  | grep -i pull_request_template
gh api repos/<org>/<repo>/contents/docs --jq '.[].name' \
  | grep -i pull_request_template
# Issue templates — repo level; repeat with repos/<org>/.github
gh api repos/<org>/<repo>/contents/.github --jq '.[].name' \
  | grep -i issue_template
```

Template found → fetch its content (`gh api ... --jq` + `base64 -d`), fill every
section it defines, keep its headings verbatim, and place the surface's content
(acceptance tasklist, `Related:` links) inside the sections it offers — never
add headings it lacks. Typed issue forms (`.yml` files under `ISSUE_TEMPLATE/`)
render each field's label as a heading — fill them; cross-check the form's
`labels:` against `gh label list` before passing a label; `blank_issues_enabled:
false` forbids bypassing the form. No template at any location →
`references/github-text.md` in this directory.

Machines-class repos ship no PR/issue template at repo, org, or docs level.
Probe once per repo to confirm, then build bodies from `references/github-
text/fallback-pr-body.md`: copy it, fill every field, and keep its baked rules —
real pasted gate output, one `Related:` line, one co-author trailer. Do not re-
derive an ad-hoc body shape each time; that template is the fleet's answer to
the empty probe.

## Comment etiquette (issues and PRs)

The mechanics of a comment — extraction, the directed-value bar,
look-back, update/rectification — are owned by `sks-comment`; the
writing rules below apply to every comment posted through it.

- Comments address the human reviewer/coder: findings, blockers, and
  decisions they must act on. No agent bookkeeping — status narration, CI
  play-by-play, notes-to-self; the durable record lives in the body and the
  commit message.
- One subject per comment; split unrelated findings into separate comments.
- The body stays stable: issue bodies hold the problem statement; findings,
  root-cause, and candidate solutions go in comments. Interim comments are
  deletable after convergence — the conversation ends clean.
- Review-thread replies follow the same rules: address pertinent points in
  the diff, discard non-pertinent ones with a one-line comment, never
  silently.

## Report blocks land in artifacts

When a loop lands something and `sks-tldr` fires, paste the report block
into the artifact the loop touched — PR body tail or closing-issue
comment — and keep the chat copy short. A report block posted only to
chat is status narration: the handoff must outlive the chat scroll. When
a tool warning or failed verification follows a "complete" verdict,
downgrade the report status to PARTIAL and name the unmet item — evidence
wins over the earlier claim.

## Org envelope

- Language per the org's convention; org-specific language rules live in
  `references/github-text.md`. - Agent-assisted commits and squash
  merges carry exactly ONE Automata co-author trailer,
  `Co-authored-by: Automata <automata@shikanime.studio>` — the agent's
  cross-org identity; never a self `Co-authored-by:`, never a duplicate
  `Signed-off-by:`. - `Signed-off-by: <user>`
  only where a hook/ruleset requires DCO — detect per repo; hooks always win. -
  Repo-enforced overrides (gitlint, commitlint, PR templates) beat every default
  above. Detect first:

```bash
ls .gitlint .commitlintrc* commitlint.config.* 2>/dev/null
grep -rl "Signed-off-by" .github/ 2>/dev/null
```

## Pitfalls

- A body pasted through a formatter arrives hard-wrapped — reflow before
  posting; GitHub renders the breaks literally.
- A fork or mirror ships its upstream's template tree as its own — the
  probe finds those forms and reports a template, but they encode the
  upstream org's language and conventions. The hosting org's convention
  decides: its language rule wins, and which form to fill when the
  inherited and org-level forms differ is the operator's call — draft
  one, state it as a choice in the approval, never conform silently to
  either.
- `gh pr merge` message flags are `-t <subject>` / `-b <body>`; `-m` is the
  `--merge` strategy boolean. Two `-m "text"` flags fail with "accepts at
  most 1 arg(s)". Pass the squash-merge message as ONE clean block (subject
  via `-t`, body + trailers via `-b`) or jj `*` bullets and `---------`
  separators leak into the landed commit; an empty `-b` body fails repo
  AGENTS enforcement post-landing.
- A CODEOWNERS-gated merge needs an approval pinned to the exact head SHA,
  and any force-push voids the old approval — say so and ask for a
  re-approval instead of retrying the merge. Resolve the SHA and merge per
  `sks-pr/references/landing-protections.md`.
- Mention pings fire on edit too — escaping `@` after posting is too late
  for the notification, only for the rendered text.
- Auto-generated blocks (CodeRabbit release notes) appended to a body are
  not yours to edit around — write above them, never restructure them.

## Verification

Re-read the stored body/message after every write:

```bash
gh issue view <N> --repo <org>/<repo> --json body -q .body
gh pr view <N> --repo <org>/<repo> --json body -q .body
jj log -r @ --no-graph -T description
```

Confirm: no hard wraps, standalone refs use `#N` (cross-repo full URL),
real URLs render as clickable Markdown links, no unescaped `@`, one
co-author trailer, template headings verbatim, and no fact past its
color — pasted command output is the usual leak vector.

## See also

`sks-commit`, `sks-issue`, `sks-pr`, `sks-discussion` — surface owners.
`sks-dev` — drafting invariants (lifecycle-level).
`sks-tldr` — emits the report block this skill routes into artifacts;
prose style inside the report sections lives here, not there.

## Shikanime Org Conventions

## Language

- English everywhere in the shikanime family, including commit titles.
- French artifacts belong to the cpn (cloud-pi-native) family only — the
  console repo is the French twin, out of family scope.

## Commit envelope

- Agent-assisted commits and squash merges carry exactly ONE co-author
  trailer: `Co-authored-by: Automata <automata@shikanime.studio>`.
- DCO: gitlint CC1 enforces `Signed-off-by` on the `manifests` and `skills`
  repos; hooks always win over the defaults.
- Working doctrine: long-term solutions over short-term fixes — fix the root
  cause, never land a tactical patch that accrues debt. No hard SLA
  constraints: correctness and durability outrank turnaround time; take the
  time to do it properly.

## Fallback Body Shapes (no Template Found)

Use ONLY when both template probes are empty — the repo `.github/` and the
org `.github` repo (see the SKILL.md section "Templates: query, then
conform"). A template found at either level always wins over these shapes;
never merge a
template with them.

## PR body

````markdown
# Why

<Why now: the drift/risk/pain this closes — one short paragraph.>

## What

<One-line summary, then bullet the delivered scope.>

## Verification

<The exact proving command or check and its outcome. `none` only when
nothing runs (docs, comments).>

## References

Related: <commits/specs/changelogs proving the solution>
````

The issue link is Development metadata (`addCloseIssueReferences`,
`sks-triage/references/pr-scope.md`), never a body line.

## Issue body

````markdown
# Problem

<Problem statement: what is wrong, reproduction steps, affected version,
impact.>

## Acceptance

- [ ] <each item phrased so a command can decide it>

## References

<Docs, linked issues/PRs, commits, changelogs, specs.>
````

Keep the body a stable problem statement; findings and candidate solutions
go in comments. The PR body never borrows the issue shape and vice versa,
and never retells the issue's problem statement in new words — a paraphrase
of the issue drifts the day the issue moves. The issue owns the problem; the
PR body states what the diff changes and why (shape: `sks-pr`).
Prose rules: this skill's SKILL.md.

## Fallback PR Body (Machines-Class Repos)

Use when the template probe finds no template at repo, org, and docs
level. Fill every field, keep the order, keep the prose under ~15 lines.

## Rules

Rules baked into the shape:

- One subject per PR; `Closes #N` resolves exactly one issue.
- Evidence fences paste REAL gate output captured from your own run,
  never a paraphrase or an elided-looking line — a fabricated gate line
  defeats the block.
- `Related:` carries all sibling refs comma-separated under one label;
  standalone `#N` refs render rich, do not substitute bare URLs.
- No parenthetical asides; exactly one Automata co-author trailer.

## Template

---

Closes #<issue>

<One paragraph, conclusion first: what changed, why it is the right
shape. Cite the upstream default or consumer fact that pins any value
the diff sets.>

<Optional one-sentence note when the commit folds in mechanical changes
(sorts, fmt passes): state what was folded and paste the value-identity
proof, e.g. a rendered-config deep-compare verdict.>

Evidence — gates on head `<head sha>`:

```text
$ nix eval --raw .#<first gate path>
<real pasted output>
$ nix eval --raw .#<second gate path>
<real pasted output>
```

Related: #<related issue>, #<related PR>

Co-authored-by: Automata <automata@shikanime.studio>
