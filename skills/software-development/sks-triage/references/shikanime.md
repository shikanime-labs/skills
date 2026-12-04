# Shikanime Org Conventions

Triage-family conventions: defaults and per-surface field rules live
in `references/triage-conventions.md` (this skill owns them); scope,
artifact language, and working doctrine live in `sks-context`
`references/org-scope.md`.

Default assignee on every new issue and PR: `yorha-operator`,
always — the assignee role is participation (discuss, co-work with
the author, never take over unless explicitly asked) — per
`references/triage-conventions.md`.

Issue sweeps (step 2b): summary issues land in the repo where the pattern
belongs, assignee `yorha-operator` where eligible. Where prior-run coverage
is needed, the cron run output dir holds previous sweep reports (the job
store has no continuity).

## Dependency Dashboard issues

The org convention is that a Renovate Dependency Dashboard issue carries
the `dependencies` label (verified on machines#1114, manifests#1733,
skills#210, wharf#63, actions#265). Repos lacking the label itself sit
their dashboards untriaged forever. Fix: `gh label create dependencies
--repo <R> --color cb910a --description "Related to dependency
management"` (label creation succeeds on triage role), then
`--add-label dependencies`. These dashboards usually already carry
type/assignee/fields — labels is the only gap. Do not re-add a label the
repo already has.

## SEP stage labels (shikanime-labs/enhancements)

The enhancements repo runs a SEP (proposal) workflow: its label set
carries `stage:provisional` / `stage:implementable` / `stage:implemented`
/ `stage:rejected` / `stage:withdrawn` plus a `project` label, all visible
from `discover-metadata.py`. An issue whose body cites a SEP path (e.g. a
`seps/<org>/<n>-...` draft line) is a proposal in flight — assign
`stage:provisional` alongside the meaning-match label, since a proposal
item left stage-less never enters the SEP lifecycle. Derive the stage only
from what the body states (draft cited → provisional); never promote a
stage without evidence, and stage changes on an already-staged item are
requalification (trail comment required), not fill.

## Per-repo calibration

`references/shikanime-labs-skills.md` — sibling calibration set for
skill-doc issues in shikanime-labs/skills.
