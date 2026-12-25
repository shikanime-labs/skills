# Web Perimeter Edge Audit

Passive, non-destructive audit of the publicly observable edge: response
headers, CDN cache behavior, exposed build artifacts, crawler policy, and
disclosure files, mapped to OWASP Top 10:2025 surface leads. A clean edge
pass proves only that edge — authorization and object-level access
control, session lifecycle, injection and business logic, and internal
logging are not verifiable from edge probes; report them unverified and
never let a passing header or cache check imply application security. The
source-level classes are `references/code-security.md`; the fleet's
specific redteam probes, vantages, and filing are `references/redteam.md`.

Probe safety: bounded requests with connect and max timeouts; never send
destructive payloads, brute-force traffic, or an unisolated
cache-poisoning probe at a shared production cache key. Before an
injected-header probe against a live target, prove query-key isolation
with fresh random cache-busters — a clean request that caches and a
different key that misses — and abort to isolated staging when isolation
is unconfirmed. Capture into a private temp dir with trap cleanup, never
a predictable shared path. Report a boolean detection signal only; never
echo a secret, token, or config value. Verify real HTTP responses, not
framework defaults — a proxy or CDN strips or overrides upstream headers.
Keep checks local by default; invoke an external scanning service only on
explicit opt-in that discloses the target hostname.

Completion check: every in-scope hostname and edge surface carries a probe
result. Pitfalls: a `403` on a directory root read as protection; a
reflected probe value read as confirmed poisoning; a `User-Agent` read as
crawler identity.

## Exposed Artifacts

A `403` on a directory root is not protection; probe the direct object
paths. Lockfiles and registry configs served in production hand out the
exact dependency tree and can carry a registry auth token; production
source maps ship the original source; readable git object paths permit
repository reconstruction. Confirm exposure by status and a bounded
content signature, never by printing the value.

## Cache and Header Leads

Unkeyed-header cache poisoning (`X-Forwarded-Host`,
`X-Forwarded-Scheme`): a probe value reflected in one response is an
unkeyed-input reflection, not a confirmed poisoning — escalate only when
a clean follow-up to the same key is served from cache and replays the
injected value or a poisoned status.

Plain HTTP must redirect to HTTPS and serve `Strict-Transport-Security`;
treat `includeSubDomains` as a decision requiring every subdomain to
support HTTPS, and `preload` as a separate, slow-to-reverse one. A
`Content-Security-Policy` needs `default-src`, `script-src`,
`object-src 'none'`, `base-uri`, and `frame-ancestors`; flag
`script-src 'unsafe-eval'` independently — nonces and hashes neutralize
`'unsafe-inline'`, not `eval()`.

## Crawler and Disclosure Leads

`robots.txt` should state rules for AI crawlers; `llms.txt` and an agent
manifest are informational, never enforced. Never trust a `User-Agent`
string — it is spoofable; verify a crawler by forward-confirmed reverse
DNS, a published IP range, or a request signature. A probe of a
nonexistent route must return a clean minimal error with no stack trace
or internal path, and `/.well-known/security.txt` should carry a contact
and a non-expired expiry.
