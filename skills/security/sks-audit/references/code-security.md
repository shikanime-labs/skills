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
high/medium discriminator are in the Severity Anchors section below —
read it before assigning any severity.

Companion routing: the domain companions are sections of this file.
Select by the boundary reconnaissance finds, never by language or
dependency name:

- `## Memory Safety and Binary Hunting` — memory-unsafe or privileged
  native code
- `## AI and LLM Hunting` — LLM, agent, RAG, or MCP trust decisions
- `## HTTP and Identity Hunting` — HTTP framing, cache, sessions,
  identity
- `## Client-Side and Browser Hunting` — browser, extension, service
  worker
- `## Supply Chain and Release Hunting` — dependencies, CI, release,
  plugins
- `## Cloud and Deployment Hunting` — IAM, IaC, containers, ingress
- `## Protocols and Messaging Hunting` — RPC, queues, webhooks,
  serialization
- `## Availability and Exhaustion Hunting` — untrusted work on shared
  resources
- `## Data Isolation and Lifecycle Hunting` — multi-tenant stores,
  export, deletion
- `## Desktop and Local IPC Hunting` — desktop, mobile, webview, local
  IPC

## Severity Anchors

Only `confirmed` records receive severity. Likelihood and impact reflect
the demonstrated conditions and result; overall severity cannot exceed
demonstrated impact. Calibrate overall severity with these anchors:

- **critical** — an unauthenticated actor gains code execution, full
  data-store access, or takeover of arbitrary accounts.
- **high** — an actor fully defeats an explicit security control with real
  consequences: authentication bypass, cross-tenant read or write, stored
  script execution affecting other users, authenticated code execution,
  or an unauthenticated remote stop of a shared service.
- **medium** — a real boundary violation with limited blast radius,
  uncommon preconditions, or consequences confined to a narrow resource
  set.
- **low** — disclosure of non-secret internals, or an effect requiring
  sustained effort for minimal gain.
- **informational** — a confirmed but minimal-impact observation, useful
  mainly as a prerequisite inside a larger finding.

The high/medium discriminator: does the demonstrated result fully defeat
an explicit control for an action with real consequences, or only weaken
it? If you cannot state the concrete damage, the severity is lower than it
feels. A `needs_validation` record has no severity: it is a blocked
boundary hypothesis, never a low-confidence confirmed vulnerability.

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
large codebases per subsystem. Load the companion section named in
the routing list above once reconnaissance finds that boundary.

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

## HTTP and Identity Hunting

Use when the target speaks HTTP at a parsing, caching, browser
authentication, or identity boundary: web apps, APIs, reverse proxies,
gateways, custom HTTP servers, and services implementing sessions, JWT,
OAuth/OIDC, SAML, MFA, passkeys, API keys, or mTLS. The core classes ask
whether a principal may perform an operation; this section asks whether the
HTTP or identity layer can confuse which principal, request, assurance
level, or token the operation belongs to.

## Core Discipline

- Framing and cache findings require two interpretations of the same
  request, response, or key. Name both components and the divergent
  normalized value on each side.
- For every credential, find the verification and every binding its role
  requires: issuer, audience, origin, relying party, client, session,
  principal, resource, assurance, expiry, one-time state.
- Host, Forwarded, X-Forwarded-*, Origin, Referer, redirect targets,
  callback state, and request-derived URLs are trust decisions; trace
  each to the affected identity or response.
- A missing header, cookie attribute, MFA prompt, or rate limit alone is
  not a finding. Require an accepted invalid request, cross-principal
  impact, assurance downgrade, or credential disclosure.
- `confirmed` only from complete source evidence plus bounded local
  request or token tests. Proxy, IdP, browser, certificate, or deployed
  configuration behavior that is not visible is `needs_validation`.

## Framing and Cache Classes

- **Request desynchronization**: front end and back end disagree on
  request length or header normalization — multiple Content-Length
  values, Transfer-Encoding, HTTP/2 or HTTP/3 downgrade, header-name
  normalization, forbidden connection headers, CR/LF conversion. Confirm
  which bytes each component assigns to the next request.
- **Cache poisoning through unkeyed input**: a request value changes
  cached content or security headers but is absent from the cache key.
  Compare key construction with every response variant — forwarded
  host and scheme, selected cookies, query normalization, language
  headers, authorization state.
- **Cache deception**: cache routing treating a private dynamic path as a
  public static asset. Compare edge cacheability with application route
  parsing and suffix or path-parameter normalization.
- **Host and forwarded-header trust**: untrusted host or proxy metadata
  selecting absolute URLs, tenant routing, callbacks, reset links, cache
  keys, or the client address authorization uses. Confirm who can supply
  the header and whether trusted ingress strips client copies.
- **Response-header injection**: untrusted data reaching Location,
  Set-Cookie, or CSP with unsafe control characters. Verify framework
  rejection and a security-relevant response change before reporting.

## Session Classes

- **CSRF**: a cookie-authenticated state-changing endpoint accepting a
  cross-site request without an effective anti-CSRF token, same-site
  binding, or strict Origin or Referer validation. Inventory every
  cookie-authenticated mutation — forms, JSON, multipart,
  method-override, legacy routes.
- **Fixation and invalidation**: session identifiers not rotated on
  login, account switch, MFA completion, or impersonation; sessions
  remaining valid after logout, password change, revocation, or account
  disable. Check server sessions, refresh tokens, signed cookies,
  websocket state, cache copies, fallback endpoints.
- **Cookie scope and transport**: over-broad Domain or Path, insecure
  transport crossing, sibling-cookie selection conflicts. Bare missing
  flags stay hardening unless a realistic less-trusted origin or network
  position gains the credential.

## Federated Identity Classes

Establish role first: authorization-server controls do not belong to a
relying-party client; verification and binding defects belong to the
component consuming the artifact.

- **JWT verification and claim binding**: signature verification,
  server-pinned algorithm and key source, exp, nbf, aud, iss; kid, jku,
  and x5u as untrusted key selectors; duplicate and header normalization;
  decode-without-verify paths. A valid token for another service is
  invalid here even when signed by a trusted issuer.
- **OAuth/OIDC request and callback binding**: exact redirect_uri
  ownership where the target is the authorization server;
  session-bound state; PKCE and code binding where applicable; ID-token
  issuer, audience, signature, nonce; selected-IdP binding in
  multi-provider flows. Compare initial callback, retry, deep-link, and
  account-link routes.
- **SAML signed-object binding**: the element whose signature is validated
  is the element used as identity. Review unsigned fallback paths, XML
  parser configuration, canonicalization differences, validity windows,
  audience, recipient, request correlation, replay state.

## Assurance and Recovery Classes

- **MFA enrollment and downgrade**: enrollment, replacement, disable,
  recovery-code generation, trusted-device creation, and fallback login
  requiring the intended prior assurance; stale or disabled factors still
  authorizing sessions.
- **Step-up binding and bypass**: a challenge upgrading the wrong session,
  account, tenant, or action; alternate routes omitting the assurance
  check. Bind challenge to principal, session, assurance target,
  operation, expiry, one-time completion.
- **WebAuthn and passkey verification**: registration binding challenge,
  RP ID, expected origin, credential, user, algorithm, and user-verification
  policy to the initiating session; authentication verifying each;
  account-discovery flows checking userHandle or credential-to-account
  confusion.
- **Account linking and identity collision**: adding an IdP, passkey,
  email, or device requiring a current authenticated session, verified
  ownership of the new identity, and callback state bound to the
  initiator; unlink and invite paths checked for verified-identifier
  collisions.
- **Password reset and recovery**: often the weakest path. Token
  randomness, user and action binding, expiry, one-time state, rate
  controls, delivery URL trust, invalidation of prior tokens and
  sessions.

## API Key and mTLS Classes

- **Key scope and resource binding**: a key acting on broader tenants,
  resources, actions, or environments than its server-side record grants;
  request parameters overriding bindings; publishable versus secret key
  confusion; rotation and revocation caches; bulk endpoints.
- **Key exposure**: keys in client bundles, URLs, redirects, logs, error
  paths, build artifacts. Confirm key type and the authority disclosure
  actually gains.
- **Peer and application-identity confusion**: trusting client-certificate
  identity headers from any network peer; mapping attacker-influenceable
  subject text to accounts; wrong trust domain, extended usage, or
  validity policy. Where a proxy terminates mTLS, only that proxy may
  connect, it must strip incoming identity headers, and the backend binds
  the sanitized identity.
- **Certificate lifecycle fallback**: expiry, revocation, or renewal
  failure silently degrading to bearer-only or anonymous operation;
  long-lived pooled connections retaining authorization after revocation.
  An in-repo fail-open branch is source-confirmable; deployed revocation
  data is `needs_validation`.

## Moves and Validation

Walk issue, store, transmit, consume, refresh, revoke for every credential
and challenge; compare normal, error, retry, migration, legacy, and
account-switch paths. Enumerate every route to the same identity and every
door to the same sensitive operation — the effective policy is the weakest
parallel path, not the polished UI. Diff parser, proxy, router, cache, and
application normalization side by side, feeding identical bounded fixtures
into each component rather than sending live traffic. For recovery and
linking, draw the account before-and-after graph; each edge names
principal, proof of the new identity, required assurance, callback
binding, and revocation effect.

Before reporting: name both components and the divergent parse or key for
framing and cache claims; cite the verification line and the missing
principal, session, resource, origin, audience, or assurance binding for
token, MFA, passkey, linking, recovery, key, and mTLS claims, proving the
server accepts the invalid transition. For CSRF, name the ambient
credential, the mutating route, the accepted cross-site request shape, and
the missing effective check — read-only actions and non-ambient bearer
routes do not qualify. Unknown framework or library defaults at unknown
versions are `needs_validation`; never convert an unverified critical
claim into a lower-severity confirmed one.

## AI and LLM Hunting

Use when a language model participates in a trust-sensitive decision:
chatbots, RAG pipelines, persistent agent memory, tool-calling loops, MCP
servers and clients, prompts assembled from untrusted input, or model
output that reaches a sink. The flow under review is untrusted content
into a model, memory, or tool layer, then into capability, authority, or
a sink. Transport, access control, and filesystem use stay with the core
classes; this section covers the delegation layer.

### Core Discipline

- Prompt injection alone is not a finding. Require a code-level boundary
  failure: content reaching another principal's context, invoking
  authority the requester lacks, disclosing data they cannot read, or
  driving a sink they cannot reach directly.
- Model output, memory, tool descriptions, and MCP responses are untrusted
  inputs. Point to the code that grants authority, trusts output, writes
  durable state, or feeds a sink.
- A guardrail prompt is not a security boundary. Count only deterministic
  checks, resource-scoped authorization, isolation, binding, and
  constrained credentials.
- State attacker, affected principal, effective execution identity,
  resource, exact action, authority used, and observable impact. A direct
  request exercising the requester's own authority is not a delegation
  defect merely because a model executes it.
- Authorization and action binding are separate controls. Attacker
  content causing an action under a principal's valid authority is an
  action-binding failure when that principal did not intentionally
  request or approve the exact action.

## Context and Memory Classes

- **Indirect injection through retrieved content**: attacker-written
  documents, indexed pages, files, issues, tool responses, or metadata
  entering another principal's model context. Trace who writes each
  source, how retrieval scopes it, whose session consumes it, and what
  capability is enabled there.
- **Cross-session or cross-tenant bleed**: conversation history,
  embeddings, retrieval results, or prompt caches keyed too broadly.
  Verify tenant and ACL filters in the query itself and every cache key;
  a tenant field on an object is not enforcement if an alternate path
  omits it.
- **Persistent memory poisoning**: attacker-controlled content or model
  summaries written into memory that later shapes another task, user, or
  privileged session. Review who may create, update, and delete memory,
  its provenance and tenant scope, and whether low-trust observations
  become durable instructions.
- **Role and provenance confusion**: prompt assembly letting untrusted
  text impersonate a system message, prior turn, tool result, policy, or
  memory record — string concatenation, untyped history, caller-controlled
  role fields. Confirm the forged provenance changes a deterministic trust
  decision.

## Tool and Action Classes

- **Tool-argument injection into sinks**: model-produced arguments
  reaching SQL, shell, file, URL-fetch, or privileged APIs without
  handler-side validation. Treat the tool schema as input parsing; a
  schema narrows shape, not authorization, safe paths, or query
  semantics.
- **Excessive agency and confused deputy**: the agent runs under a service
  identity while the handler skips the requesting principal's permission
  on the named resource. Prove the caller could not perform that exact
  operation through the normal product interface.
- **Action-confirmation binding**: approving one described action while
  execution uses changed arguments, a different resource or principal, or
  a later model turn. Bind approval to the normalized tool name, complete
  argument object, requester, target, expiry, and batch membership; an
  approval must not authorize a mutated or duplicate side effect on retry
  or resume.
- **Schema and dispatcher disagreement**: the schema accepting aliases,
  extra fields, duplicate keys, coercions, or out-of-range values the
  dispatcher interprets differently; compare the validated object with
  the handler's object where values become resource selectors.
- **Unbounded delegated loops**: a bounded request enqueuing repeated
  spend, send, or mutation without per-request budget, per-action
  authorization, cancellation, or idempotency.

## MCP and Sub-agent Classes

- **Trust inheritance**: a delegated task receiving the full session,
  credentials, memory, or capabilities instead of least authority. Check
  the principal and tenant carried into each call, credential audience,
  and whether delegated results are treated as untrusted on return.
- **Server and tool identity confusion**: routing by attacker-influenceable
  server names, tool names, request IDs, resource URIs, or model-selected
  aliases rather than the authenticated connection and outstanding
  request; whether two servers can claim one tool identity and a response
  from one can satisfy another's pending call.
- **Metadata as policy**: tool descriptions, resource metadata, prompts,
  or schemas from an MCP peer trusted as authorization. They can guide
  the model but never grant capability; find the deterministic allowlist
  and handler authorization that stay authoritative.

## Output Classes

- **Insecure output rendering**: model output reaching an executing HTML,
  Markdown, template, URL, or command sink without the sink's required
  encoding and policy. Renderer behavior outside the repository makes the
  candidate `needs_validation`.
- **Sensitive context extraction**: credentials, another user's data,
  private source, or access-granting policy values assembled into context
  and exposed through user-influenced output. Disclosure of generic
  instructions crosses no data boundary.

### Moves and Validation

Draw four maps first — execution identities, capabilities, writable
context and memory sources, output destinations — then connect the
principal at the start to the authority at the end. Start at
side-effecting tools and work backward through dispatcher, schema,
confirmation, model context, and retrieval; start at durable memory reads
and trace every writer. Compare direct, queued, retry, resume, batch, and
delegated paths for the same action: the strongest gate must apply after
arguments are final and before every side effect.

Before reporting: name the crossed boundary and observable result. For
confused-deputy claims, prove the tool lacks requester-and-resource
authorization and the attacker cannot act normally; for action-binding
claims, prove attacker content caused an action the principal did not
approve. For memory and retrieval claims, cite both the attacker-controlled
write and the later cross-principal read or privileged decision. For MCP
identity claims, verify the authenticated connection, request correlation,
tool namespace, and effective credential — external server identity or
deployment routing is `needs_validation`.

## Client-Side and Browser Hunting

Use when meaningful trust decisions or untrusted rendering happen in a
browser: single-page apps, extensions, embedded webviews, service
workers, offline applications, and code rendering attacker-influenceable
content into the DOM, receiving cross-window messages, or using browser
storage. These paths include sources the server never sees — URL
fragments, `window.name`, `postMessage`, previously cached content.

### Core Discipline

- A client-side candidate needs a controllable source and an executing or
  disclosing sink. Name both and show attacker-influenced data reaching
  the sink.
- Impact must reach a victim session, another origin, or shared
  persistence. Self-injection and disclosure of the attacker's own data
  are not findings.
- Framework escaping, same-origin policy, CSP, COOP and CORP,
  service-worker scope, and modern noopener defaults are real controls;
  verify them before assigning impact.
- Browser storage and caches are shared by origin and outlive login state.
  Identify who writes, who reads, and which account, tenant, or worker
  lifecycle clears each record.
- `confirmed` only for complete source evidence plus bounded local
  browser tests. Renderer behavior, extension permissions, deployed
  headers, and browser policy outside the repository are
  `needs_validation`.

## DOM and State Classes

- **DOM-based XSS**: `location` fields, `document.referrer`,
  `window.name`, message data, storage, and document state flowing into
  `innerHTML`, `document.write`, string-evaluating APIs, executable URLs,
  jQuery HTML APIs, or framework escape hatches. Framework-escaped
  interpolation is not a finding.
- **DOM clobbering**: attacker-injected `id` or `name` attributes
  shadowing a global, form property, configuration object, or
  initialization flag later trusted by code. Require both a markup path
  that preserves the attribute and a security-relevant use of the
  clobbered value.
- **Prototype pollution with gadget**: an attacker-controlled key
  reaching a recursive write — deep merge, path assignment — modifying
  prototype state, then a reachable gadget consuming the polluted
  property. `JSON.parse`, a shallow copy, or pollution without a gadget
  is not enough.

## Messaging and Network Classes

- **`postMessage` origin trust**: a handler acting on `event.data`
  without an exact origin allowlist and the expected `event.source`;
  sensitive data sent to `*` reaching an unintended embedder. Substring,
  prefix, or unanchored-regex matching is not an origin check.
- **Cross-site WebSocket hijacking**: an upgrade accepting ambient cookies
  from an untrusted origin without an Origin check or channel token,
  letting the victim session read or mutate data. Confirm both the
  upgrade behavior and a security-relevant message handler.
- **Credentialed CORS trust**: the server reflecting or weakly matching
  Origin while allowing credentials and returning sensitive responses.
  Report the actual reflected or allowed origin path and the cross-origin
  data or mutation, not a bare wildcard browsers already reject.

## Worker and Storage Classes

- **Service-worker scope takeover**: attacker-influenceable content
  becoming the registered worker script, controlling a path through an
  over-broad `Service-Worker-Allowed` scope, or altering update imports
  without integrity control. Verify the final script URL, MIME type,
  origin, scope, and who controls every imported script.
- **Worker cache identity confusion**: a worker caching personalized
  responses without account, tenant, authorization, or request mode in
  its policy, serving them after account switch or logout. Review
  fetch-event routing, cache names and keys, navigation fallbacks,
  cleanup, and error paths returning another user's response.
- **Storage disclosure and stale authorization**: tokens, private
  responses, draft data, or authorization decisions persisting in
  localStorage, sessionStorage, IndexedDB, Cache Storage, or extension
  storage and becoming readable by another account or a less-trusted
  same-origin component. Storage of a token alone is not a finding;
  require a realistic reader with less authority or continued use after
  revocation.
- **Cross-context confusion**: `storage` events, BroadcastChannel, shared
  workers, or origin-wide caches carrying identity or commands between
  tabs without binding to the current session — account switching,
  private windows, tenant changes, stale tabs overwriting newer auth
  state.

## Leak and Navigation Classes

- **XS-Leaks**: an attacker page distinguishing protected cross-origin
  state through load or error events, frame state, redirects, timing,
  cache state, or response size while the browser attaches victim
  credentials. Require a concrete secret-bearing predicate; generic
  timing variance is not a finding.
- **Window and opener disclosure**: permitted metadata or navigation
  results revealing protected state; a retained opener relationship
  letting an attacker page influence a privileged navigation. Check COOP,
  frame protections, `noopener`, exact origin.
- **Clickjacking**: a framed state-changing action lacking effective
  `frame-ancestors` or `X-Frame-Options`. Require the sensitive action to
  complete in the framed state; missing headers on read-only content stay
  hardening.
- **Navigation confusion**: a client source controlling redirect or
  navigation without scheme and destination policy, including
  `javascript:` and `data:` destinations. Reverse tabnabbing only where
  code keeps `window.opener` or supports a browser without implicit
  `noopener`.

### Moves and Validation

Start from DOM, navigation, worker, message, and storage sinks and trace
backward to browser-only and server-controlled sources, recording the
browser policy that should stop the path. Test account switch, logout,
worker update, offline fallback, and stale-tab state with a local test
origin and dummy accounts. For XS-Leaks, list only predicates proved by
source and local browser behavior, then identify the header or rendering
choice that removes the oracle.

Before reporting: cite source, sink, browser policy, affected origin or
session, and the observable mutation or disclosure. For prototype
pollution, prove the recursive write and the gadget; for clobbering, the
markup survival and the trusted use; for workers and storage, lifecycle
reachability — an attacker-controlled write must reach a different
account, tenant, or later authorization state; for messaging, CORS,
WebSocket, and XS-Leaks, show the exact origin or source validation and
confirm CSP, COOP, cookies, and SameSite do not already block the path.

## Cloud and Deployment Hunting

Use when the repository defines cloud identity, infrastructure,
containers, Kubernetes, service mesh, serverless functions, edge workers,
ingress, object storage, managed services, or environment-specific
configuration: whether deployed components receive the intended identity,
isolation, network reachability, secrets, and policy. Source often
expresses intent rather than live fact — separate source-confirmed
defects from deployment validation needs.

### Core Discipline

- Do not infer a live exposure from a manifest alone. Establish which
  environment consumes it, what defaults or overlays modify it, and
  whether the source path is active.
- Map each workload identity to specific operations and resources. Broad
  policy is a finding only when lower-trust input can reach an
  unauthorized action.
- Ingress, proxies, service mesh, metadata services, and admission policy
  are real boundaries, but count a control only when its configuration
  and attachment are visible.
- Secret references are not secret disclosure. Require a lower-trust
  reader, output, artifact, log path, or unsafe fallback.
- `confirmed` for active in-repo configurations plus local rendering or
  policy validation. Account policy, network attachment, runtime
  admission, hosted metadata, and drift needing owner observation are
  `needs_validation`.

## Identity and IAM Classes

- **Workload identity overreach**: a workload, pod, function, or node
  identity acting on tenants, accounts, resources, or APIs beyond its
  role, with untrusted request or job input selecting the target. Review
  policy conditions, resource patterns, service-account attachment,
  namespace mapping, fallback credentials.
- **Cross-account role confusion**: role assumption, external IDs, token
  exchange, workload federation, or resource policies accepting identity
  claims not bound to the intended source account, audience, repository,
  namespace, or workload. Establish both trust policy and the
  caller-controlled claim.
- **Authorization delegated to cloud metadata**: an application trusting
  caller-supplied identity headers, tags, labels, account IDs, or
  resource metadata without verifying origin from the control plane or a
  trusted proxy. Cloud IAM and application authorization are separate
  checks.

## Network and Control-Plane Classes

- **Unexpected reachability**: an ingress, service, listener, security
  group, load-balancer annotation, port mapping, or bind exposing an
  admin, debug, metrics, node, control-plane, or internal API to a
  lower-trust network. Missing network controls alone are
  `needs_validation`; a repository-controlled public route to a
  sensitive handler can be `confirmed`.
- **Trusted-proxy and mesh bypass**: a backend accepting forwarded
  identity, mTLS subject, or authorization metadata from peers outside
  the intended ingress or sidecar; alternate ports and health or legacy
  paths bypassing the mesh. Verify header stripping, peer reachability,
  and fail-open behavior when the proxy is absent.
- **Metadata and internal-service reachability**: an untrusted URL,
  destination, or protocol selection reaching instance or container
  metadata, control-plane sockets, or internal APIs with workload
  credentials.

## Container and Orchestration Classes

- **Host or control-plane exposure**: a lower-trust workload selecting
  privileged mode, capabilities, host namespaces, host paths, device
  mounts, runtime sockets, or service-account tokens crossing into node
  or control-plane authority. Absent seccomp or read-only filesystem
  alone is hardening unless a reachable operation crosses the boundary.
- **Admission and policy inconsistency**: one deployment route enforcing
  image identity, namespace, resource, secret, or privilege policy while
  another controller, job, upgrade, restore, or compatibility path does
  not. Confirm the alternate route and the resulting deployed object.
- **Namespace and label trust**: network, admission, secret, or identity
  policy relying on labels, annotations, names, or namespaces a
  less-trusted principal can set. Compare who controls selectors with
  what authority matching grants.

## Configuration and Secret Classes

- **Control precedence drift**: development values, chart defaults,
  environment variables, flags, feature gates, or per-region overlays
  disabling authentication, transport security, tenant scoping, or audit
  policy in a deployed environment. Render the final configuration per
  environment, not just the base file.
- **Secret exposure across boundaries**: secrets entering logs, crash
  reports, process arguments, shared environments, broad volumes, build
  outputs, service discovery, or read APIs accessible to another workload
  or tenant. Check secret type and authority; a public endpoint or key ID
  is not a credential.
- **Credential renewal and outage fallback**: failure to mount, refresh,
  rotate, or revoke a workload credential leaving stale credentials
  active, or an app accepting a less trusted identity mode. Review
  startup, readiness, reconnect, cached-client behavior.

## Managed Service and Edge Classes

- **Object and signed-URL policy confusion**: bucket policy, object keys,
  CDN origins, or signed URLs failing to bind principal, operation,
  object namespace, audience, or expiry. Review list, version, and write
  paths as well as reads.
- **Event-source identity confusion**: a function or worker trusting
  event body fields as source identity without validating the
  provider-signed envelope, subscription, topic, account, region, or
  replay state. Compare push, pull, retry, dead-letter paths.
- **Edge and runtime boundary mismatch**: an edge or serverless runtime
  assuming secrets, APIs, filesystem, isolation, or tenant policy that
  differs from the origin runtime, with origin fallback changing
  authority or cache behavior.

### Moves and Validation

Render every maintained environment and build a matrix of external port,
workload identity, network peers, mounted secrets, and cloud resources;
differences require an owner or policy explanation. Follow a lower-trust
request, object, label, or event into cloud policy, showing which
workload credential performs the final operation and what condition
should scope it. Diff normal deploy, migration, restore, node maintenance,
failover, and emulator paths; review behavior when mesh, admission,
identity, secret, or policy services are unavailable.

Before reporting: establish the active source path and the effective
deployment object, else `needs_validation` naming the missing rendered
manifest or owner-observed attachment; name the lower-trust caller or
workload, cloud or application identity, controllable selector, affected
resource, and the unauthorized operation or disclosure; verify provider
and orchestrator defaults at the pinned version — never assume a public
IP, reachable metadata service, permissive firewall, or absent admission
attachment. Local validation may render templates, evaluate policy,
inspect namespaces in an isolated fixture, or run an emulator with dummy
identities; never probe live endpoints or alter shared cloud resources.

## Data Isolation and Lifecycle Hunting

Use when the target stores multi-tenant or access-controlled data,
derives search, index, cache, or analytics copies, issues object links,
exports or restores records, migrates schemas, or promises deletion,
revocation, and retention behavior. Follow one data item through every
copy and state transition.

### Core Discipline

- A tenant or owner field on a record is not isolation. Find the query,
  key, path, policy, or row-level control enforcing it on each read and
  write path.
- Trace derived copies. Sanitized primary data becomes unsafe in search,
  cache, analytics, export, previews, logs, replicas, and backups with
  different ACL and retention rules.
- Deletion and revocation are lifecycle contracts. Check current,
  historical, cached, indexed, exported, restored, and queued copies
  within the product's stated boundary.
- Privacy or retention preference is not automatically a vulnerability.
  Require an explicit data-access boundary or deletion guarantee and an
  unauthorized reader or later operation.
- `confirmed` for complete source-visible lineage plus bounded
  dummy-tenant tests. External storage policy, retention, CDN behavior,
  replica lag, or backup access unavailable locally is
  `needs_validation`.

## Isolation Classes

- **Missing tenant or owner enforcement**: a read, update, delete, list,
  count, or bulk query identifying an object without binding it to the
  authenticated tenant or owner, or trusting body fields for that
  identity. Compare direct lookup, nested relationship, background,
  admin, import, and legacy paths.
- **Composite-key and namespace collision**: cache keys, object paths,
  database uniqueness, search document IDs, temporary files, or
  deduplication keys omitting tenant or environment — two principals
  overwriting or retrieving the same logical key despite separate record
  owners.
- **Policy and query disagreement**: row-level policy, ORM default
  scopes, authorization filters, and raw or bypass clients applying
  different predicates. Check joins, aggregates, aliases, views,
  transactions, unscoped service clients, and error paths where context
  is missing.
- **Blob and signed-reference overreach**: object keys, attachment IDs,
  version IDs, shared links, or signed URLs permitting operations beyond
  the issuing principal's access, or remaining valid after the
  underlying ACL changes. Bind operation, exact object and version,
  audience, expiry, tenant.

## Derived-Data Classes

- **Search, cache, and index ACL drift**: a record's ACL or lifecycle
  changing without invalidating a searchable, cached, thumbnail, RSS,
  preview, or index copy. Validate filtering at retrieval time, not only
  at ingestion and invalidation.
- **Analytics and logs as alternate readers**: private content or
  credentials emitted into systems with broader access, longer
  retention, or tenant mixing. Confirm the data class and a realistic
  reader; field names, public identifiers, and operator-only content
  under intended policy are not enough.
- **Enumeration and aggregate oracles**: counts, filters, ordering,
  errors, unique constraints, timings, notification behavior, or
  existence checks disclosing protected object or account state. Require
  a concrete confidential predicate and an observable distinction.

## Export and Migration Classes

- **Export and backup scope expansion**: an export, snapshot,
  portability package, or backup including other tenants, inaccessible
  fields, soft-deleted data, secret values, or history above the
  requester's access. Check per-item authorization after selection and
  authorization to download the final artifact.
- **Import and restore authority expansion**: restore or import
  bypassing owner, schema, ACL, uniqueness, or validation rules,
  overwriting existing resources, or recreating records in a tenant the
  requester cannot write. Validate archive contents as untrusted and
  authorize the resulting operation, never trusting prior provenance.
- **Migration ownership confusion**: old records lacking tenant, ACL, or
  lifecycle fields; incompatible ID collisions; partial rollout making
  new and old readers apply different defaults. Review backfill,
  dual-read and dual-write, compatibility, rollback, resumed-migration
  paths.
- **Backup and replication drift**: encryption keys, storage accounts,
  cross-region replicas, restoration environments, or support snapshots
  with broader identity or tenant scope than primary data. Source
  confirms only in-repo policy; hosted access and retention need
  `needs_validation`.

## Deletion and Revocation Classes

- **Soft-delete and tombstone bypass**: direct lookup, search, relation
  traversal, object link, background processor, or restore ignoring the
  lifecycle predicate and acting on a deleted or revoked record. Check
  whether soft-deleted identifiers can be re-registered before all
  references are gone.
- **Stale authorization and derived copies**: membership removal, ACL
  update, consent withdrawal, secret revocation, or role downgrade not
  invalidating sessions, caches, subscriptions, jobs, or materialized
  data that continue to authorize future operations.
- **Retention and queued-work overrun**: deletion completing in primary
  storage while queued processors, retries, exports, analytics, or
  generated artifacts recreate or retain the data beyond the promised
  boundary. Find idempotent deletion and tombstone propagation.
- **Restore reintroducing invalid state**: backup, undo, undelete, or
  replica recovery restoring data, credentials, memberships, or
  permissions current policy no longer allows. Re-authorize restored
  state and reapply lifecycle changes made after the snapshot.

### Moves and Validation

Pick one protected record and draw its primary write, query, cache,
index, event, export, backup, deletion, and restore paths, marking
principal and tenant at every edge. Compare two dummy tenants through the
same local service methods, then repeat after ACL change, deletion,
account switch, and restore. Start at bypass clients, background jobs,
migrations, global uniqueness, and cache keys — these paths commonly omit
the request-scoped identity interactive endpoints carry.

Before reporting: name the attacker or lower-trust principal, the
protected data or state, the affected owner or tenant, the alternate copy
or operation, and the unauthorized disclosure or mutation. Cite both the
intended source-of-truth policy and the path omitting or disagreeing with
it; confirm no other layer enforces the same tenant or lifecycle
condition. Use local dummy tenants and non-sensitive fixtures, stopping
at the minimum observable record or operation.

## Desktop and Local IPC Hunting

Use when the target is a desktop or mobile app, privileged helper,
updater, local daemon, webview host, deep-link handler, browser
native-messaging host, or local IPC client or server. The untrusted actor
may be a downloaded document, remote web content, another local app,
another OS user, a sandboxed process, or a lower-privilege account —
state that starting capability instead of treating all local users as
equivalent.

### Core Discipline

- Establish the realistic attacker — another app, another OS user, a
  sandboxed child, an untrusted document, a remote origin. Self-harm
  within the same account and authority is not a boundary violation.
- Paths, process names, bundle IDs, and claimed sender fields are not
  peer authentication. Use OS peer credentials, code identity,
  capability handles, or protected channel state.
- The native bridge or helper must authorize each operation and final
  resource after parsing. A trusted UI or broker does not make
  attacker-influenceable arguments trusted.
- OS sandbox, signing, entitlements, permissions, keychain ACLs,
  exported-component policy, and prompt behavior are real controls when
  pinned and visible.
- `confirmed` for source evidence plus bounded local or emulator tests.
  Signing, manifest merge, OS version, device policy, installer ACL, or
  packaging required but not observable is `needs_validation`.

## Deep Link and Handoff Classes

- **Custom-scheme and deep-link ambiguity**: another app or page invoking
  a route that mutates state, imports data, completes authentication, or
  selects an account without current-session and one-time callback
  binding. Review URI normalization, duplicate query fields, scheme,
  host, and path matching, exported handler policy, stale and replayed
  links.
- **App and account handoff confusion**: OAuth, SSO, magic-link,
  invite, device pairing, or payment callbacks returning to the wrong
  installed app, profile, tenant, or pending transaction. Bind state to
  the initiating app identity, current session, account, provider,
  operation, expiry.
- **File-open and intent confusion**: an associated file, share intent,
  drag-and-drop item, pasteboard record, notification action, or
  open-file event triggering a privileged operation without confirming
  content type, sender trust, current user intent, and final target.

## Webview and Bridge Classes

- **Navigation-origin to bridge confusion**: remote or
  attacker-controlled frames reaching a JavaScript or native bridge
  intended for packaged content. Validate origin at call time and after
  every navigation, redirect, subframe, popup, and error page — URL
  prefix checks and initial-load checks are insufficient.
- **Over-broad bridge capabilities**: web content selecting arbitrary
  files, commands, IPC methods, credentials, or system actions through a
  generic bridge. Check method allowlists, normalized arguments, user
  authority, confirmation requirements, return-value disclosure.
- **Webview file and universal access**: remote content reading
  app-local files, privileged custom schemes, or internal origins
  because file access, universal access, mixed content, debug
  interfaces, or custom protocol handlers join origins unexpectedly.

## IPC and Exported Component Classes

- **Peer-authentication gaps**: Unix sockets, named pipes, XPC, Binder,
  D-Bus, native messaging, shared memory, or loopback listeners
  accepting a lower-trust peer without checking OS credentials, code
  identity, sandbox token, or channel ownership. Require a meaningful
  method or disclosure behind the channel.
- **Claimed principal versus channel identity**: the authenticated
  process or channel belonging to one app or user while request fields
  select another user, tenant, profile, or capability. Bind each method
  and resource to the peer credential, not a caller-declared identifier.
- **Exported component overreach**: a mobile component or local
  automation endpoint externally invokable performing an operation
  intended for the app itself. Review final merged manifests, intent
  filters, permission and signature level, path grants, aliases.
- **Lifecycle and correlation confusion**: predictable request IDs,
  reused handles, stale channels, inherited descriptors, world-writable
  socket paths, or restart behavior letting one peer answer, cancel, or
  reuse another peer's operation. Review creation permissions and
  cleanup of socket files, locks, ports, shared mappings.

## Helper and Local File Classes

- **Privileged helper as confused deputy**: a low-privilege caller
  selecting a privileged command, file, service, user, or system setting
  without per-operation authorization. Review sudo, polkit, UAC, and XPC
  helper rules; the helper must independently validate normalized
  arguments.
- **Install and update path trust**: a privileged installer or helper
  reading manifests, scripts, packages, symlinks, working directories,
  or repair state writable by a lower-trust actor after authorization.
  Bind authorization to immutable content and safe destination paths.
- **Local file ownership and TOCTOU**: the app checking a path then
  following replacement, symlink, mount, or case-normalization changes
  during a privileged read or write. Use descriptor-relative operations
  and verify final ownership.
- **Credential-store boundary mismatch**: a keychain item, token file,
  backup, log, clipboard, notification preview, or local config
  readable by another app, profile, or user with less authority.
  Plaintext readable only by the same intended OS account is not
  automatically a vulnerability; state the lower-trust reader and the
  credential's power.

## State and Lifecycle Classes

- **Account switch and restore leakage**: cached data, background tasks,
  widgets, notifications, local databases, webview storage, or biometric
  approvals surviving logout or account change and appearing under a
  later account. Review backup, restore, and multi-profile behavior.
- **Pending-action and user-presence confusion**: a notification,
  widget, shortcut, share sheet, biometric prompt, or deferred operation
  authorizing a different action than displayed, executing after
  expiry, or using another profile's pending state. Bind confirmation
  to normalized action, resource, account, current foreground state.

### Moves and Validation

Enumerate every process, app component, local endpoint, URI scheme, file
association, webview origin, and helper; record OS identity, runtime
privilege, caller, callable operation. Read final packaging inputs —
merged manifest, entitlements, installer rules, native-messaging
registration, protocol handlers, ACL creation — source declarations are
overwritten downstream. Validate with dummy profiles and non-sensitive
local fixtures on an isolated machine or emulator; never interact with
other users' apps, credentials, or production services.

Before reporting: name the attacker starting capability, the OS or app
principal crossed, the entry channel, the accepted argument or state, and
the unauthorized operation or disclosure. Confirm which OS sandbox, peer
credential, signing, entitlement, permission, consent, and installer
controls apply; unknown packaging or runtime facts are `needs_validation`.
For webview bridges cite both the navigation control and the privileged
native sink; for IPC, peer authentication and per-resource authorization;
for helpers, the final normalized destination. Stop after proving the
boundary result.

## Memory Safety and Binary Hunting

Use when the target processes untrusted bytes in a memory-unsafe or
privileged context: C, C++, Objective-C, Rust `unsafe`, FFI, kernel
modules, parsers and decoders, network daemons, firmware, binary loaders,
runtimes, and JITs. Protocol authorization and state machines belong to
the Protocols and Messaging Hunting section; this section covers process
integrity, memory safety, ABI boundaries, and loader behavior.

### Core Discipline

- Re-derive every bound and lifetime from attacker-controlled inputs and
  all callers. Validate against the worst accepted case, not a typical
  test vector.
- A panic, sanitizer finding, or crash proves a defect only when
  realistic untrusted input reaches it. Do not infer memory corruption,
  code execution, or shared availability impact from a label alone.
- Validate locally with sanitizers, deterministic concurrency tests,
  existing fuzz targets, and debugger-assisted fault classification. Stop
  after proving the violated invariant and the observable effect; no
  post-corruption technique development.
- Assembly, JIT code, custom allocators, intra-object accesses, and
  foreign libraries can escape sanitizer coverage — identify which
  faulting instructions are instrumented.
- `confirmed` only after source evidence plus bounded local validation
  establishes the defect and its effect. Unknown ABI, allocator,
  architecture, or deployment facts are `needs_validation`.

## Bounds and Representation Classes

- **Out-of-bounds read or write**: a length, offset, index, or terminator
  reaching a buffer without a correct bound. Recalculate headroom after
  prefixes, alignment, padding, and terminators; check source and
  destination capacity; check whether a short input is read before its
  declared length is trusted.
- **Integer overflow, underflow, truncation, signedness**:
  attacker-controlled arithmetic before allocation, copy, loop, indexing,
  and pointer operations. High-hit patterns: `a - b` with `b > a`,
  `count * element_size`, additions near the type maximum, negatives
  converted to unsigned, 64-bit lengths narrowed to 32-bit fields, `-1`
  sentinels becoming large sizes.
- **Unit and pointer-depth confusion**: code mixing bytes, elements, code
  units, pages, words, or nested pointer element sizes. Compare the unit
  at parse, validation, allocation, API boundary, and copy — a bounds
  check using the same wrong unit as the allocation is still wrong.
- **Uninitialized data**: a buffer, padding, field, or capacity returned,
  compared, hashed, serialized, or passed across a trust boundary before
  initialization. Require an observable consumer and realistic output
  length.

## Lifetime and Concurrency Classes

- **Use-after-free, stale view, double free**: owners released while
  callbacks, wait queues, timers, iterators, borrowed slices, or cached
  raw pointers can still use them. Review every error, cancellation,
  close, and realloc path; embedded notification anchors must drain or
  detach observers on every free path.
- **Type confusion and invalid downcast**: a tag, vtable, union
  discriminator, or object kind checked differently from the
  representation later read — unchecked dynamic casts, stale tags after
  reuse, validated elements differing from consumed elements.
- **Reference-count and ownership races**: non-atomic retain or release,
  check-then-use across an unlocked window, inconsistent ownership rules
  across threads. Compare fast, error, shutdown, and compatibility paths
  for the same lock and ownership rules.
- **Shared-state races and TOCTOU**: concurrent parser streams, global
  caches, lazy initialization, signal handlers, and teardown invalidating
  bounds or pointers established earlier. Verify with a repeatable local
  schedule or thread sanitizer; a hypothetical interleaving stays
  `needs_validation`.
- **Lock-order, deadlock, starvation**: externally reachable operations
  acquiring locks inconsistently or holding them across callbacks and
  blocking I/O. Availability impact only when bounded input stops shared
  progress.

## FFI and ABI Classes

- **Pointer-length and ownership mismatch**: caller and callee
  disagreeing on who allocates, frees, pins, or mutates a buffer; pointer
  validity lifetime; bytes versus elements. Trace both sides of every
  `extern`, CGo, JNI, and native binding; check null, zero length,
  aliasing, callback retention.
- **Layout and enum disagreement**: foreign code receiving a struct,
  bitfield, packed record, callback signature, integer width, or calling
  convention that differs by architecture or build flag. Verify `repr`,
  packing, alignment, endianness. In-repo declaration mismatches confirm
  locally; opaque foreign implementations need `needs_validation`.
- **Unwind and thread-affinity violations**: exceptions or panics
  crossing an ABI that forbids unwinding; callbacks after teardown;
  single-thread-runtime APIs invoked elsewhere. Confirm abort versus
  corrupted state before assigning impact.

## Loader and Runtime Classes

- **Search-order trust**: a privileged process loading a library, plugin,
  runtime image, or helper from a path writable by a less-trusted
  principal, or resolving a bare name through an attacker-influenceable
  working directory or environment. A user loading their own plugin into
  their own process is not a boundary violation.
- **Identity or signature binding gaps**: a loader verifying one file or
  metadata record but mapping a different image because path resolution,
  file replacement, architecture slices, or embedded resources are not
  bound to the check.
- **Malformed binary metadata**: offsets, counts, sections, relocations,
  symbols, or debug metadata trusted before range, overlap, and
  representation checks. Test with bounded local fixtures and
  sanitizers; separate memory corruption from a safely rejected
  malformed file.
- **JIT and generated-code consistency**: validator, interpreter,
  optimizer, and generated code disagreeing about types, bounds, side
  effects, or lifetime. Diff optimized and unoptimized paths on the same
  local input; output variance within language semantics is not a
  finding.
- **Unload and teardown safety**: live function pointers, callbacks,
  worker threads, or data views surviving module unload or runtime reset.
  Review shutdown and failed-load cleanup as closely as startup.

## Kernel and Privileged Interfaces

- **User-copy bounds and repeated reads**: a syscall, ioctl, or driver
  deriving a trusted fact from user memory then reading the same mutable
  address again — copy the full request once or revalidate the later
  copy; audit size, direction, and access checks at each primitive.
- **Object lifecycle and dispatch consistency**: externally reachable
  objects with unbalanced retain and release, teardown without observer
  drain, unchecked selector or table indices, duplicated compatibility
  paths omitting a guard.
- **Under-authorized powerful interfaces**: a device node, admin socket,
  helper, or management API validating shape but not caller authority.
  Permissions or sandbox policy outside the repository make it
  `needs_validation`.

### Moves and Validation

Audit fixes and duplicated paths for the same source-to-sink shape: a
check in one caller, architecture, protocol role, feature flag, or
compatibility path does not protect its siblings. Build a table for every
parser or FFI boundary — accepted length and type, checked
representation, allocation owner, consumer, thread, teardown — most
native findings are one disagreement in that table. Use existing corpora
and small boundary fixtures; save exact sanitizer output and the input
property that triggers it.

Before reporting: establish a realistic untrusted entry and the exact
violated invariant; classify the observable effect — invalid read, write,
stale alias, wrong object, uninitialized output, unauthorized image load,
deadlock, safe termination — and never claim a stronger effect than
observed; run the narrowest local harness, test, sanitizer, or fuzzer,
verifying sanitizer coverage of the faulting operation and recording
architecture and build conditions.

## Protocols and Messaging Hunting

Use when the target uses gRPC, GraphQL transports, Protobuf, Cap'n Proto,
Thrift, custom binary protocols, streaming RPC, webhooks, brokers,
queues, pub/sub, or event buses — peer identity, message interpretation,
routing, replay, ordering, and delivery semantics. Parser memory safety
belongs to the Memory Safety and Binary Hunting section; HTTP framing
to the HTTP and Identity Hunting section.

### Core Discipline

- "Internal" is not authentication. Name the peer identity at every hop
  and show how it becomes the application principal used for
  authorization.
- Schema validation proves message shape, not provenance, resource
  authority, ordering, or safe values. Follow decoded fields to policy
  and side effects.
- Broker guarantees and application guarantees differ. Write down retry,
  ordering, acknowledgement, deduplication, and transaction behavior
  before evaluating state changes.
- Parser disagreement requires two concrete consumers, schema versions,
  or wire representations and one security-relevant divergent value.
- `confirmed` for source-complete paths plus bounded local
  producer-consumer tests. Broker ACL, service-mesh identity, topic
  attachment, or compatibility behavior outside the repository is
  `needs_validation`.

## Framing and Interpretation Classes

- **Boundary and canonicalization disagreement**: components disagreeing
  on length, compression, duplicate fields, unknown fields, encoding,
  numeric width, normalization, or envelope-versus-body precedence.
  Compare generated and custom parsers, gateways, language bindings,
  version converters; confirm which principal, resource, or operation
  differs after decoding.
- **Union, enum, and default confusion**: unknown variants, missing
  discriminators, zero values, default privileges, or compatibility
  mappings reaching code that assumes a validated case. Review exhaustive
  dispatch, default branches, and how old consumers interpret newly added
  fields.
- **Envelope and payload identity mismatch**: authorization trusting
  routing or envelope metadata while the handler acts on a conflicting
  tenant, account, subject, or sender in the body. Identify the
  authoritative source and ensure clients cannot override it.

## Identity and Authorization Classes

- **Interceptor and path inconsistency**: an auth interceptor applying to
  unary methods but not streams, reflection, health, gateway-transcoded,
  or compatibility services. Compare every registration and route to the
  same operation.
- **Peer identity to principal confusion**: mTLS, workload identity,
  bearer metadata, or broker credentials authenticating a channel while a
  caller-controlled field selects the user or tenant. Channel identity
  and claimed principal must be bound by deterministic policy.
- **Per-item and streaming gaps**: a stream, subscription, or batch
  authorized once, then later items naming different resources or
  continuing after role, membership, or token revocation. Re-check where
  scope can change; bind subscriptions to their original principal.
- **Callback and reply confusion**: predictable, reused, or cross-tenant
  correlation IDs letting a response, webhook, cancellation, or
  acknowledgment satisfy another caller's pending operation. Bind each
  outstanding request to authenticated peer, tenant, operation,
  lifecycle.

## Broker and Queue Classes

- **Topic and subscription scope gaps**: a publisher or subscriber
  selecting another tenant's topic, wildcard, consumer group, partition,
  reply queue, or dead-letter route. Check broker-enforced ACLs where
  visible and application-side namespace construction; tenant text
  inside a payload is not isolation.
- **Dead-letter and diagnostic disclosure**: messages routed to dead-letter
  queues, error topics, tracing, or operator views containing secrets or
  cross-tenant payloads accessible to a lower-trust consumer. Review
  redaction at the failure path, not just normal delivery.
- **Untrusted producer as control plane**: a message body declaring
  itself an admin event, provider callback, replication record, or
  migration instruction without an independently authenticated producer
  and event type. Verify signatures and source, account, and audience
  binding before privileged handling.

## Replay and Transaction Classes

- **Duplicate delivery and idempotency gaps**: retries or redelivery
  repeating a side effect because deduplication is absent, occurs after
  mutation, or uses a key that collides across tenants or operations.
- **Out-of-order and stale acceptance**: older state, revoked membership,
  canceled work, or pre-step-up authorization arriving after newer state
  and overwriting it. Review sequence and version checks, tombstones,
  partition changes, restore and replay workflows.
- **Acknowledgment ordering defects**: acknowledgment before durable
  commit losing security-relevant work; commit before an unreliable
  acknowledgment duplicating a mutation. Evaluate outbox and inbox
  behavior and failure recovery.
- **Partial multi-consumer transitions**: several consumers jointly
  implementing one authorization or business transition, with retries and
  partial failure leaving a subset committed. Identify invariants that
  must become durable atomically or compensate with current
  authorization.

### Moves and Validation

Draw producer, broker or transport, gateway, consumer, storage for each
message family; at each hop record the authenticated peer, authoritative
tenant and resource fields, validation, and side effect. Feed the same
small fixture to every in-repo schema version or language binding; test
duplicate, missing, unknown, boundary, replayed, and reordered messages
without producing load. Compare normal, retry, dead-letter, replay,
migration, reflection, stream, and transcoded routes — security policy
must survive transport changes.

Before reporting: name the realistic producer or peer, accepted message,
authenticated channel identity, affected principal or resource, and the
unauthorized mutation or disclosure. For disagreement claims, cite both
parsers or consumers and the divergent decoded value — safe rejection by
either side prevents confirmation. For replay and ordering claims,
establish actual delivery guarantees and reproduce the invariant failure
with a bounded in-memory transport. For authorization and isolation,
verify every interceptor, broker ACL, gateway, and consumer layer visible
in source; external attachments make the candidate `needs_validation`.

## Availability and Exhaustion Hunting

Use when untrusted requests, messages, files, tenant state, or agent work
can consume CPU, memory, disk, connections, worker slots, paid APIs, or
queue capacity, or can deadlock or crash a shared service. This section
separates a source-reviewable availability vulnerability from a general
performance issue. Never validate by stressing a shared or live service.

### Core Discipline

- Require an input-to-cost path, a missing effective bound, and impact on
  another user, shared service, safety function, or operator-owned spend.
  Self-limiting work in the requester's own process is not a service
  vulnerability.
- A missing rate limit is not enough. Check body, message, and file caps,
  concurrency, queues, deadlines, database constraints, upstream
  gateways, and per-tenant quotas before calling a path unbounded.
- Do not run stress, saturation, or production tests. Use asymptotic
  analysis, small boundary fixtures, mocked paid calls, strict local
  resource limits, deterministic cancellation tests.
- State attacker cost, service work, persistence, scope, and recovery.
  One bounded input with superlinear or persistent shared effect differs
  materially from sustained volume.
- `confirmed` for source-visible bounds failures demonstrated safely.
  Upstream caps, deployed topology, autoscaling, paid quota, or recovery
  behavior outside the repository is `needs_validation`.

## Amplification Classes

- **Superlinear parsing, matching, evaluation**: small accepted input
  driving catastrophic regex backtracking, nested parsing, recursive
  validation, symbolic evaluation, graph traversal, template expansion,
  adversarial sort or hash behavior. Derive accepted depth and
  cardinality, then demonstrate a bounded growth curve locally.
- **Decompression and representation amplification**: compressed, sparse,
  nested, aliased, or encoded input expanding far beyond the checked
  transfer or file size. Verify limits after every expansion stage —
  archives, images, fonts, structured documents, protocol compression
  tables.
- **Database and downstream query amplification**: a small request
  creating broad scans, pathological joins, fan-out, unbounded sort or
  aggregation, or many downstream calls because depth, filter
  cardinality, pagination, or expansion fields are unbounded. Confirm
  authorization does not intentionally permit the same resource scope.

## Accumulation Classes

- **Unbounded buffering and cardinality**: bodies, out-of-order streams,
  uploads, sessions, unique cache keys, metrics labels, subscriptions, or
  pending jobs accumulating without per-item and aggregate limits. Find
  cleanup and expiration on disconnect, timeout, cancellation, partial
  parse.
- **Descriptor and handle leaks**: malformed or canceled work missing
  cleanup and retaining sockets, files, cursors, timers, subprocesses,
  temporary files, object references. Confirm the leak repeats through
  bounded local iterations and affects a shared pool.
- **Detached work after cancellation**: client timeout, disconnect,
  canceled job, or failed authorization returning control while database,
  model, network, or worker work keeps running. Trace cancellation and
  deadline propagation through every layer.

## Quota and Scheduling Classes

- **Pre-authentication work imbalance**: expensive parsing, key lookup,
  cryptography, decompression, or external requests happening before
  authentication and the earliest size or rate gate. Compare minimal
  requester effort to shared service cost.
- **Quota accounting and reset gaps**: accounting keyed on
  attacker-influenceable IP, route, tenant, key prefix, or task ID,
  letting one principal escape its budget or consume another's
  allocation. Review integer overflow, distributed races, retries,
  reconnects, account switching.
- **Worker and priority starvation**: low-priority or attacker-controlled
  jobs holding shared locks, workers, database pools, event-loop turns,
  or scheduler priority needed by unrelated users. Require a path that
  bypasses queue or concurrency fairness or retains a slot past its
  deadline.

## Failure and Recovery Classes

- **Reachable fatal error or deadlock**: untrusted input reaching a
  panic, abort, fatal assertion, unhandled exception, process exit, lock
  cycle, or infinite loop in a shared process. Confirm supervisor scope —
  one worker or the whole service; a restarted isolated worker reduces
  impact but does not erase the defect.
- **Retry storm and fail-open amplification**: timeouts, dependency
  errors, partially processed messages, or health-check failures
  triggering synchronized or unbounded retries without jitter, ceilings,
  circuit breaking, deduplication. Verify one bounded failure source can
  create persistent aggregate work.
- **Poison record and head-of-line blocking**: one malformed record
  repeatedly failing at the front of a shared queue, partition, startup
  scan, migration, or recovery loop. Review skip and quarantine policy,
  offsets, and whether other tenants share the blocked unit.
- **Unsafe recovery and rollback**: restart, restore, fallback, or
  cleanup rebuilding unbounded state, ignoring current quotas, or
  restoring the input that immediately repeats the failure.

### Moves and Validation

Build an input-to-resource table: earliest accepted size and cardinality,
work before auth, downstream fan-out, persistence, shared pool, limit and
cleanup owner, recovery. Compare aggregate with per-object limits — ten
thousand valid one-byte items can evade a per-message cap while
exhausting process-wide state. Validate only in an isolated fixture with
strict CPU, memory, and time limits at small growth points; mock external
and paid calls; stop once the missing bound or cancellation is
observable.

Before reporting: name the untrusted input, requester work, service
amplification or retained resource, shared blast radius, and recovery —
missing limits without concrete shared impact are hardening. Confirm no
source-visible upstream, parser, queue, tenant, or framework bound
prevents the path; unknown deployed controls are `needs_validation`. For
superlinear behavior, establish the accepted complexity and bounded local
growth; for leaks, repeatable retention after cleanup should occur; for
fatal paths, identify process and supervisor isolation. Prioritize by low
requester cost, unauthenticated reachability, cross-tenant scope,
persistence, and poor recovery.

## Supply Chain and Release Hunting

Use when the target resolves dependencies, builds from untrusted
contributions, runs CI, creates release artifacts, signs or promotes
builds, loads plugins, or updates deployed software — every trust handoff
from source and dependency to the artifact a user runs.

### Core Discipline

- A mutable or known-vulnerable dependency is not a finding by itself.
  Show who can influence resolution, which build consumes it, and what
  execution or release boundary follows.
- Follow integrity across every handoff: source identity, resolved
  inputs, build worker, artifact identity, test result, signature and
  attestation, promotion, update consumer.
- CI configuration is authorization code. Establish which event triggered
  a workflow, whose code runs, which secrets and tokens exist, and what
  it may publish or mutate.
- A checksum fetched from the same untrusted location as the artifact
  establishes no independent integrity. Identify the trusted root and
  the failure behavior.
- `confirmed` for in-repo control-flow failures with bounded local
  validation. Branch protection, hosted-runner, registry, signing-service,
  or production promotion facts that are not observable are
  `needs_validation`.

## Dependency and Build-Input Classes

- **Namespace and source confusion**: resolver configuration selecting an
  unintended public or private namespace, fallback registry, mirror, or
  source URL. Review package names, source priority, lockfile and
  checksum use, alternate build files, platform-specific resolution,
  first-install versus update behavior.
- **Mutable and unbound inputs**: builds consuming branches, tags,
  unverified submodules, downloaded tools, generated assets, remote
  includes, floating CI actions, or container tags whose content changes
  without source review. Require a lower-trust writer and a path into
  trusted build output; reproducibility alone does not prove
  authenticity.
- **Generated-source provenance gaps**: schemas, vendored archives,
  generated clients, localization, or binary blobs producing executable
  content without the review and integrity gate source gets. Compare
  local regeneration with committed output; verify who controls input
  and generator.
- **Build-context inclusion**: secrets, local configuration, repository
  metadata, test fixtures, or developer artifacts entering a package or
  image because the build context exceeds intended release inputs.
  Confirm the artifact exposes a real credential, private data, or
  privileged configuration.

## CI and Automation Classes

- **Untrusted code in a privileged workflow**: a pull request, issue
  comment, fork, dependency update, or external event running
  contributor-controlled code with protected secrets, write tokens,
  deployment authority, or a trusted runner. Compare trigger type,
  checkout ref, approval gate, environment protection, permission
  narrowing. Do not assume repository-host defaults absent from source.
- **Workflow command and expression confusion**: attacker-controlled
  branch names, commit messages, issue fields, artifact names, or matrix
  values entering shell commands, template expressions, paths, or
  privileged workflow inputs without canonical validation.
- **Cache and artifact trust mixing**: a lower-trust job populating a
  cache, artifact, workspace, or output that a higher-trust job later
  restores and executes or releases. Review cache keys and namespaces,
  producer identity, digest binding, retention, and whether promotion
  re-resolves by mutable name.
- **Automation identity overreach**: CI jobs holding permissions beyond
  the operation, repository, environment, or duration needed, with
  untrusted inputs selecting the affected resource. Missing least
  privilege alone is hardening; require a reachable privileged action.

## Release and Update Classes

- **Build-to-promotion substitution**: tests, review, signature, and
  publication referring to mutable tags, filenames, channels, or IDs
  rather than the same immutable digest. Check every copy, repack,
  architecture merge, and provenance step between build and release.
- **Authorization and signing-policy gaps**: a release or signature
  accepted from the wrong workflow, repository, branch, environment, key
  role, or threshold; identity claims inside attestations the consumer
  never validates. Rotation, expiry, and revocation must fail closed
  where policy requires.
- **Update metadata and rollback confusion**: an updater authenticating
  payload bytes but not version, product, platform, channel, target path,
  expiry, or rollback state; metadata and payload from different
  transactions; non-atomic installation and recovery. A signature API
  call without policy binding is incomplete.
- **Plugin trust expansion**: an extension package gaining host authority
  beyond its declared scope; a lower-trust publisher replacing another
  publisher's identity; install and update hooks running before
  authenticity and capability checks. Intended installation of
  same-user plugins is not a privilege boundary.

### Moves and Validation

Walk backward from a released digest or installed update to every source,
generated input, credential, worker, cache, test result, and
authorization decision. Compare untrusted and protected workflow events
side by side, marking each persisted channel crossing and requiring
immutable identity plus producer trust. Review revoked key, failed
download, missing attestation, partial platform release, rollback, and
registry outage paths — the failure policy is part of release integrity.

Before reporting: name the lower-trust actor, the controllable source,
cache, artifact, or metadata, the consuming trusted job or updater, and
the resulting unauthorized publication, code inclusion, secret
disclosure, or privileged execution. Prove artifact identity across the
broken handoff — a different mutable name or unbound digest must reach a
real consumer. Verify package-manager, repository-host, registry, and
signing defaults for the pinned version; unknown hosted controls are
`needs_validation`. Keep local validation bounded: harmless fixture
repositories, dummy credential markers, local registries, non-production
namespaces; never publish or alter a real release.
