# Source-Code Security Audit

Full vulnerability hunt over a codebase — distinct from the sweep surfaces
above, which read live org/fleet state; this one reads source. Distilled
from Cloudflare's security-audit-skill (MIT). Guidance is the default:
candidate gate, verdict contracts, and the matching domain companion
answer focused security questions without run artifacts. A full audit
(six phases: recon, coverage plan, hunting waves, coverage critic,
independent validation, report) runs only on an explicit audit, pen-test,
or report request; it writes an output directory outside the target and
never modifies target source. Delegated hunters and verifiers run in
isolated scratch directories; the validating agent is never the hunting
agent; target code executes only inside an OS-enforced sandbox with no
network, allowlisted env, scratch-only writes, and resource limits — a
missing control is a `needs_validation` blocker, never a reason to run
unsandboxed. Verdicts are disjoint: `confirmed` requires a bounded local
observed result plus impact across a stated boundary and carries the only
severity; `needs_validation` carries an exact missing fact and a safe
check; `rejected` records a disproved claim. Severity anchors and the
high/medium discriminator live in this file — load it before any
audit-phase work.

The core attack classes below apply to every audit. Each hunting guide is its
own file: load one when reconnaissance finds its boundary, never because of a
language or dependency name.

| Boundary found | Hunting guide |
| --- | --- |
| memory-unsafe or privileged code | `references/code-security-memory-safety.md` |
| LLM, agent, RAG, or MCP trust decisions | `references/code-security-ai.md` |
| HTTP framing, cache, sessions, identity | `references/code-security-http.md` |
| browser, extension, service worker | `references/code-security-client-side.md` |
| dependencies, CI, release, plugins | `references/code-security-supply-chain.md` |
| IAM, IaC, containers, ingress | `references/code-security-cloud.md` |
| RPC, queues, webhooks, serialization | `references/code-security-protocols.md` |
| untrusted work on shared resources | `references/code-security-availability.md` |
| multi-tenant stores, export, deletion | `references/code-security-data-lifecycle.md` |
| desktop, mobile, webview, local IPC | `references/code-security-desktop.md` |

Completion check: coverage plan enumerated before hunting; every candidate
independently validated; report states confirmed, needs-validation, and
rejected counts plus the coverage statement. Pitfalls: severity on a
`needs_validation` record; guessing deployment facts source cannot
establish; reporting an effect stronger than observed; prose disagreeing
with the records.

## Validation and Reporting

Read this before the validation phase and again before writing reports.
It carries the verifier prompt contract, the findings shape, and the
report structure.

## Candidate Validation

Give each unique fingerprint to a fresh verifier that did not hunt it.
Its job is to refute the candidate:

1. Verify every trace location, line, scope, and description; the first
   entry must be a real lower-trust entrypoint and the last the claimed
   sink or boundary effect.
2. Reconstruct the strongest source-visible validation, identity,
   authorization, normalization, lifecycle, and containment controls on
   the path — not just the ones the hunter cited.
3. Independently reproduce the minimum observed result when possible:
   inputs, interface shape, conditions, affected dummy principal. Do not
   infer a stronger result or continue past it.
4. Check that likelihood, impact, confidence, and the proposed fix match
   only what the evidence establishes.
5. For a `needs_validation` proposal, decide whether the blocker is
   genuinely outside source and local observation. Source refuting the
   trace rejects it; a still-decisive missing fact keeps it, with exact
   local and owner-observed plans.
6. Preserve the fingerprint for the same source-derived root cause across
   every state.

A verifier promotes `needs_validation` to `confirmed` only after
independently establishing the complete path and bounded observed result;
demotes a proposed confirmation when a specific deployment or runtime
fact remains unknown; rejects when source, local behavior, a visible
control, missing meaningful impact, or an impossible prerequisite refutes
the claim. `needs_validation` is never a parking place for a speculative
idea.

A material replacement — a stronger verdict, a changed root cause, trace,
input, observed result, impact, or severity — is applied only after
another fresh verifier accepts it; if independence or budget is
unavailable, the disputed record leaves `findings.json` and its unit
stays an unresolved candidate with the run recorded incomplete. Wording
and line-number corrections apply directly.

## Findings Shape

`findings.json` is an array of records, one per fingerprint, sorted by
fingerprint. Each record carries `fingerprint`, `title`, `description`,
`verdict`, and repository-relative `trace` and `evidence` paths, plus the
fields its verdict contract in the skill body requires. Validation-plan
`deployment` steps are owner-observed checks, never requests to probe a
live target. Keep prose and JSON in agreement: the report is derived from
the records, never the reverse.

## Report Structure

`REPORT.md`, derived only from the final records and the coverage plan:

1. Scope header: run profile, source ref, execution statement, prior-run
   use, deferred and out-of-scope coverage. A scoped, quick, or
   incomplete run states plainly that it is a partial pass; an incomplete
   run lists every unvalidated fingerprint.
2. One short security posture summary.
3. A confirmed-findings table: severity, title, boundary, one-line
   observed result.
4. Each confirmed finding: source location, lower-trust principal,
   target-native reproduction, conditions, actual result, impact,
   priority rationale, smallest source fix.
5. A separate needs-validation table: title, trace, exact blocker,
   bounded local next step, safe owner-observed check — no severity, not
   called vulnerabilities.
6. Hardening notes and positive source patterns.
7. Coverage summary: unit counts by status, important exclusions, critic
   result.

Rejected records are never findings; mention a fingerprint only when it
explains a prior disagreement or coverage decision. HTTP is one possible
native interface, not the default — a library finding uses a function
call, a parser a fixture, a CLI a command, infrastructure a rendered
policy. Keep the report proportional to the evidence: a clean run has
zero confirmed records and says so without inventing low findings.

## Attack Classes

Core classes for every audit. Select from reconnaissance findings, not from
language or dependency names; add application-specific classes and split
large codebases per subsystem. Load the hunting guide named in the table
above once reconnaissance finds that boundary.

`confirmed` requires source evidence plus bounded validation establishing
the full boundary and a meaningful result. `needs_validation` when a
specific deployment, provider, platform, or runtime fact is unavailable:
state the missing fact and the safe check that resolves it.

## Injection

Trace untrusted input from entry point to dangerous sink; what counts as
dangerous depends on the application. Web: SQL, HTML output, shell
commands, template engines, file paths, redirects, deserialization.
Libraries: any function processing caller data without validation — buffer
operations, parsers, format strings. CLI: command construction, path
handling, environment interpolation. Services: query construction,
message serialization, log injection.

Look past direct paths: data stored safely then used dangerously by
different code; injection through field names, keys, headers, and
metadata, not just values; injection into secondary systems — logs,
caches, search indexes, analytics.

## Access Control

Verify a caller cannot act outside its authority — not whether checks
exist, but whether the right permission is checked for the right resource
through the right mechanism:

- A path to the same state change that checks a weaker permission.
- Request-body fields overriding what the permission system meant to
  restrict.
- Endpoints that gate on authentication but forget authorization.
- One resource with several access paths and inconsistent checks.
- Bulk, batch, export, and import operations skipping per-item
  permissions.

Split complex models into separate auth-bypass and authorization-logic
reviews.

## Resource and File Handling

Path traversal through symlinks, encoded sequences, and null bytes; SSRF
through redirects, DNS rebinding, and URL parser differentials; unsafe
deserialization and archive extraction (zip slip); temp-file handling;
TOCTOU races between check and use on file operations.

## Cryptography and Secrets

Weak randomness for tokens, keys, and nonces; hardcoded secrets and
secrets reaching logs, error messages, URLs, or client-visible responses;
broken key derivation and missing HMAC verification; nonce reuse; timing
side channels in secret comparison; misused primitives — ECB,
unauthenticated encryption, static IVs; error paths that fall back to
no-crypto.

## Business Logic

Logic errors scanners cannot find, hunted by hand per workflow:

- State machine violations: skipped or reversed steps, replayed completed
  flows, partial failure without rollback.
- Races with business impact: check-then-act on concurrent operations —
  double-approve, double-spend, lost updates.
- Numeric manipulation: negative and zero values, overflow, precision
  loss, string-to-number coercion.
- Boundary violations against the business rule, not merely a missing
  check: input to one operation bypassing a restriction another operation
  enforces for the same effect.
- Implicit trust: stored, configured, or plugin data assumed safe because
  it was validated on the way in — what if another code path wrote it?
- Time logic: expiry boundaries, replay windows, clock skew, timezone
  differences between components.
- Default and fallback posture: missing config, disabled feature flag,
  unavailable dependency, mid-migration state.

## Feature Abuse and Data Leakage

Legitimate features used for unintended purposes:

- Export and backup as exfiltration: a low-privilege user triggering an
  export that includes data above their access level, other users' data,
  deleted, draft, or supposedly pruned content.
- Import and restore as injection: overwriting existing records,
  bypassing validation, injecting into collections the user cannot write.
- Search, filter, and sort as oracle: existence probes for inaccessible
  content; hidden field values revealed through result ordering.
- Enumeration through side effects: differing errors for "missing" versus
  "denied", differing timing and response size, reset and invite flows.
- Preview and draft leakage: preview tokens scoped beyond one item;
  drafts discoverable through search, feeds, or listing endpoints; CDN
  caching private content.
- Notification and webhook URLs as SSRF: server-fetched callbacks without
  internal-network validation, including after redirects.

## Chained Vulnerabilities

Individually contained behavior becomes a vulnerability when a later step
relies on a stronger guarantee:

- Multi-step boundary failures: connect only concrete outputs of a
  low-privilege principal to later trust decisions; confirm each
  prerequisite, never assume the downstream effect.
- Cross-component trust gaps: the guarantee component A produces versus
  what component B assumes — truncation, type coercion, normalization,
  tenant scope, plugin access.
- Second-order use: a stored field name becomes a JSON path, a slug a
  file path, escaped text enters raw rendering, a stored string becomes a
  URL, regex, or template.
- Scope growth: token, API-key, plugin, OAuth, or agent capabilities
  widening after delegation, refresh, caching, role change, or
  composition.
- Timing and ordering: setup, migration, soft-delete, revoke and cache
  expiry, check-versus-use windows; confirm stale state is accepted
  before reporting.
- Rollback and recovery: undelete, restore, revision rollback, and
  cancellation re-applying current ownership, validation, and
  authorization.

## Wildcard

No assigned category: find vulnerabilities outside the standard classes.
Read the code that looks boring or disconnected from security; follow
incomplete, experimental, compatibility, and fallback features. Starting
points: the strangest code and why it exists; half-finished features that
got the least review; API calls possible but never made by the client;
undocumented endpoints, parameters, headers, and features in route
registrations and middleware; mixing features not designed together —
localization with preview and caching, import with plugins and webhooks;
git history — reverted security fixes, commented-out auth, removed
secrets; valid-account actions affecting other users, shared integrity,
or operator cost; irreversible operations and whether approval binds the
final principal, action, and resource; environment assumptions — local
database, accurate clock, trustworthy DNS, case-sensitive filesystem;
what the tests do not cover versus what they do.

Pursue anomalies until the invariant is settled: if a comment explains why
code is safe, verify the explanation; if a variable is named `temp`,
`hack`, or `legacy`, read it closely.

## Obvious Things

The basic exposures everyone assumes someone else checked. Be thorough and
literal; check every item:

- Hardcoded passwords, API keys, tokens, secrets — grep `password`,
  `secret`, `apikey`, `token`, `Bearer`, `-----BEGIN`, default
  passwords.
- TODO, FIXME, HACK, XXX comments referencing security — "add auth",
  "validate input", "skip permission check".
- Debug or dev mode reachable in production through an environment
  variable, query parameter, or header.
- Test, example, or seed credentials that work in production.
- Unprotected `/debug`, `/admin`, `/test`, `/status`, `/metrics`,
  `/env`, `/config` endpoints.
- `.env`, `.env.local`, `credentials.json`, `*.pem`, `*.key` committed;
  a `.gitignore` that actually covers secrets, uploads, local config.
- Unpinned dependencies; known CVEs in the lockfile.
- `eval()`, `exec()`, `child_process`, `Function()`, `vm` escapes,
  dynamic `import()` with untrusted input.
- CORS `*` or reflected origins with credentials; cookies missing
  `HttpOnly`, `Secure`, `SameSite`.
- Open redirects through `redirect`, `return`, `next`, `url`, `goto`,
  `continue` parameters; HTTP-only endpoints; stack traces, internal
  paths, or SQL errors in production responses.

A flag is not a finding — trace the impact. A cookie missing `HttpOnly`
matters only if it holds security-sensitive data no script reads by
design; an error field matters only if it is ever populated with
sensitive data.
