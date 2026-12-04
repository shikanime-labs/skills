# Issue Fields

Org-level structured metadata on issues: **Priority**, **Effort**,
**Reproduce** (single-select) plus **Start date** and **Target date** (dates)
in every shikanime org. Blast radius is a `risk:*` label family, not a field.
Load when the target org defines issue fields and an
item has empty or incomplete values.

Treat any reference list of org fields as a floor, never a ceiling: the
discover step's `org issue fields` section is the only exhaustive source —
org field sets drift (a fifth field has appeared live), and a skip justified
as "not in the reference list" is invalid; the only honest skip is an
evidence-silent body, and the report must say so.

Every applicable field is filled when an issue is created or triaged. An empty
applicable field is drift, not a placeholder for later. Fields outside the
item's issue type stay unset by decision.

Scope: issues only. The write endpoint technically accepts a PR's issue
object, but org PRs stay empty — never set field values on a PR.

## Discover

```bash
gh api orgs/<org>/issue-fields --jq \
'.[] | "\(.id)\t\(.name)\t\(.data_type)\t\([.options[]?.name]|join(","))"'
```

Never hardcode field ids — they differ per org. Single-select values are set
by exact option name. **Fetch field ids live at runtime**: the write payload
keys are `field_id` + `value`, resolved from this listing — never from memory
or stale examples, ids are org-scoped numerals.

## Applicability

Field visibility is pinned per issue type in org Settings → Planning →
Issue fields → Field visibility: choose which issue types show the field
when viewing and creating issues. Current pins are `Reproduce` → `Bug`,
`Start date` and `Target date` → `Feature`, and `Priority` and `Effort` →
all three types. This layout is consistent across every shikanime org.
Read the live configuration with GraphQL `IssueType.pinnedFields`; GitHub
exposes no public REST or GraphQL mutation for changing it.

A field not pinned to the item's type stays unset — but resolve the pin
table LIVE (`IssueType.pinnedFields`, projection in
`graphql-mechanics.md`), never from memory: the pin set drifts, and fields
have been observed live on types the reference does not pin them to.
Corroborate the pin against the same-type sibling corpus (bulk `/issues`
read, count which types carry the field) before skipping; a non-pinned
field a few siblings carry anyway is still judged on the item's own
evidence. **Partial sibling usage does not block the fill**: when only
some same-kind open items carry a field, decide from the item's own
evidence, not the majority — when the item's evidence states the value,
fill it regardless of how few siblings carry it; when the item's evidence
is silent AND most siblings leave the field empty, report the skip.

## Derive

- **Reproduce** — `Bug` only: `Always`, `Often`, `Rare`, or `None` when
reproduction fails. Default for a bug with no evidence: `None`. Derive the
rate from the frequency the body measures (sustained/continuous churn →
`Always`; intermittent → `Often`/`Rare`; not reproducible → `None`). A
deterministic reproduction recipe that fails on every attempt — explicit
steps, or a stated "fails on every PR/build of this class" — also earns
`Always`. A live production signal measured in the body — an active alert
with a sustained drop/error rate over a stated window — is itself a
frequency signal (sustained → `Always`); it does not need a user-style
reproduction recipe to rate. A baseline or verification run recorded in
the COMMENTS is a frequency signal too — read comments before skipping the
field as evidence-silent. When the body states no frequency signal, leave
it empty and report the skip — never invent a rate.
- **Reproduce on a Feature proposal** — a feature-request issue that cites
a motivating defect incident does NOT inherit the incident's derivation:
the proposal stays `Feature` with `Reproduce=None` even when the cited
incident is `Bug`/`Reproduce=Always` — defect fields belong on the
incident, capability fields on the proposal. Read the cited incident's
values in the same pass anyway: they calibrate Priority/Effort for the
family while the type/Reproduce split stays per-item. A `Reproduce=None`
write survives the pin gate even when the live pin table excludes
`Reproduce` from `Feature`, as long as same-type siblings carry it — only
a field the corpus never uses for that type is a true pin-gate skip.
- **Priority** — blocking severity: blocks other work or red on trunk → `High`;
drop-everything → `Urgent`; routine queue → `Medium`; cosmetically deferred →
`Low`. Default when evidence is silent: `Medium`. "Red on trunk" earns
`High` only when something downstream consumes the failing signal — a
daily-red job whose output nothing depends on is noise, keep `Medium`.
- **Effort** — scope and risk: multi-file or risky → `High`; moderate →
`Medium`; bounded and cosmetic → `Low`. Default: `Medium`. When the
derivation needs scope (files touched, bytes to restructure), measure with
ONE tree call — `git/trees/<default-branch>?recursive=1` filtered on a
bare keyword for the named artifacts, carrying `.size` — instead of
per-file fetches or the body's own counts. A 0-hit anchored path-prefix
grep means the prefix guess was wrong, never that the files are absent —
re-grep by bare keyword before concluding the scope is empty.
- **Start date** — when work begins: today when picked up. Default for a new
issue with no schedule: today.
- **Target date** — stated deadline or commitment when one exists. Default when
none is stated: seven days after Start date, a planning horizon to revise when a
real commitment appears.

## Read, merge, write

The `PUT` write replaces **all** field values, so never send only the new
one — verified live: a PUT adding one field wiped the existing values and
the timeline recorded `issue_field_removed` events. Always PUT the
COMPLETE intended field set in one payload (merge the fresh pre-write
read into the payload yourself). The endpoint demands a literal field-id
numeral in `field_id` and the option
**name** as a string in `value` — an id in `value` or an option id in a
`single_select_option_id` key is a 422. A top-level `field_<id>` key map
(with or without `assignee_type`) is also a 422 whose error names those
keys "not permitted" and reports `"issue_field_values"` wasn't supplied:

```bash
# 0. resolve field ids by name (single source of truth)
FIELDS=$(gh api "orgs/$ORG/issue-fields" \
  --jq '[.[] | {id, name}] | from_entries? // {}')  # jq map name→id

# 1. read current values as {field_id, value} pairs
gh api "repos/$R/issues/$N" \
  --jq '.issue_field_values[] | {field_id: .issue_field_id,
    value: (.single_select_option.name // .value)}'

# 2. write the merged payload from a file (current values + new ones)
gh api -X PUT "repos/$R/issues/$N/issue-field-values" --input payload.json
# payload.json: {"issue_field_values": [
#   {"field_id": <id from step 0>, "value": "High"}]}

# adding without replacing: POST to the same path, with the new values only
# (same payload shape — a bare array or {"values": ...} is also a 422)
```

Dates take ISO `YYYY-MM-DD`; single-select takes the option name.

## Worked example

Issue shikanime-labs/skills#292 — a requested catalog addition typed `Feature`,
no blocker, work picked up the same day: Priority `Medium`, Effort `Medium`,
Reproduce unset because the type is not `Bug`, Start date `2026-09-29`, Target
date `2026-10-06`. The `PUT` echoed all four set values back with their
`single_select_option` names.

## Runtime id resolution

Org field ids and option ids are opaque org-scoped numerals — never paste one
read earlier into a payload or a doc. Resolve at runtime, by name:

```bash
# field id by name
gh api orgs/$ORG/issue-fields --jq '.[] | select(.name=="Priority") | .id'
# option validity check (names, not ids, go in the payload)
gh api orgs/$ORG/issue-fields \
  --jq '.[] | select(.name=="Priority") | [.options[].name]'
```

The read-back (`issue-field-values`) does NOT reliably name the field via
the nested path: the PUT echo and the `/issue-field-values` GET can both
render `.issue_field.name` as null (`null=High` after a successful write
is a rendering quirk, not a failed write). The reliable name key is the
FLAT `.issue_field_name`, present on the PUT echo and on the issue-envelope
GET (`repos/<R>/issues/<N>` → `.issue_field_values[].issue_field_name`),
so one jq
`[.[] | "\(.issue_field_name)=\(.single_select_option.name//.date//.value)"]`
on the PUT response doubles as the write confirmation — the `.date` branch
is required or date fields render null. Verify the option **values**
against the field ids resolved at discovery; a null name beside the correct
value is a success, not a failed write.

**Both the GET and the `PUT` on `repos/<R>/issues/<N>/issue-field-values`
return a bare array at the root** — `.issue_field_values[]` fails with
"expected an object but got: array" on either verb; jq `.[]` on that path.
The enveloped form exists only on the issue object itself
(`repos/<R>/issues/<N>` → `.issue_field_values`).

**Re-read the field values immediately before the `PUT` and merge from THAT
read, never from the discovery read** — a concurrent pass can fill fields
between discovery and write; values that appeared since the first read are
no longer empty. If the pre-write read shows every field filled, the item
is already triaged: report it as such and write nothing. The race after the
write and its timeline proof are in `references/evidence-grounding.md`.

## Calibrating levels against siblings

When the issue body references a family of already-triaged siblings (same
failure family, same subsystem — cited as References or tracked-as-related),
read their field values in the same pass —
`gh api repos/$R/issues/<sibling> --jq '[.issue_field_values[]? |
"\(.issue_field_name)=\(.single_select_option.name // .value)"]'`
— and calibrate the derivation against them: a new item in a family already
rated High/Medium gets the same levels unless its own evidence genuinely
differs (new outage severity, wider blast radius). A queue whose levels
drift per-item within one family is noise; the siblings are the repo's own
precedent for what that severity band means. The anchor set is not
open-only: a **closed-completed predecessor of a recurring tracker** (the
prior period's audit issue the body cites as superseded) is a valid anchor
— the successor inherits its type and levels, and its Start-date pattern
(the run/audit date the body cites, not the issue creation date) unless
its own evidence differs. Deviating upward or downward is allowed only with
a stated evidence reason, noted in the report.

**When the body cites no siblings, derive the family from the meaning-match
label in one bulk call** — enumerate the repo's open items carrying that
label with their field values in a single request
(`gh api "repos/$R/issues?state=open&labels=<label>&per_page=100" --jq
'[.[] | select(has("pull_request")|not) | {n: .number, f:
[.issue_field_values[]? | "\(.issue_field_name)=\(.single_select_option.name
// .value)"]}]'`) and calibrate against the same-subsystem cluster that
emerges. A bulk label query is cheaper than one call per sibling and reveals
the family the reporter never cited.

**When the family is a milestone, the issues-list `milestone` filter takes
the milestone NUMBER** — `?milestone=<title>` is a 422 "Validation Failed /
milestone invalid" even with the exact title; resolve `.number` from
`gh api repos/$R/milestones --jq '.[] | select(.title=="<title>") | .number'`
first, then filter on it.
