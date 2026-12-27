# Security Review Checklist (Semantic)

Load when the diff touches authentication, user input, file uploads,
secrets, payments, or adds an API endpoint. The added-lines scan
(`security-scan.md`) catches the known shapes; this checklist catches
the missing defenses. An item a diff should carry and does not is a
`blocking` finding — reported, never fixed by the reviewer.

## Secrets

- No hard-coded API keys, tokens, passwords, or connection strings;
  secrets come from the environment or the platform's secret store,
  and their absence fails fast at startup, not at first use.
- A committed-then-removed secret counts as exposed: rewriting history
  alone does not revoke it — rotation is the fix.
- No secrets in logs, error messages, or stack traces sent to users.

## Input validation

- All external input is validated against a schema at the boundary,
  whitelist rather than blacklist, before any processing.
- Queries are parameterized; user values never enter a query string.
- File uploads are validated server-side from the content: the size
  limit is enforced at the proxy/body limit too, the type is detected
  from magic bytes, images are decoded and re-encoded (drops trailing
  bytes and metadata, caps declared dimensions), stored under a
  server-generated name, and served with the detected `Content-Type`,
  `X-Content-Type-Options: nosniff`, outside the web root.
- Client-reported MIME types and file names are UX pre-checks only.

## Authentication and sessions

- Session tokens live in `HttpOnly` + `Secure` + `SameSite` cookies,
  never in client-side storage a script can read.
- Authorization is checked before every sensitive operation, on the
  resource's own ownership or role — never only at the route.
- Row-level security, where the data layer offers it, restricts columns
  and not just rows: role and permission columns are not user-writable.

## XSS and CSP

- User-provided HTML is sanitized with an allowlist of tags and
  attributes, or rendered as escaped text.
- The CSP starts strict (`default-src 'self'`, `object-src 'none'`,
  `frame-ancestors 'none'`); `unsafe-inline` and `unsafe-eval` are
  temporary compatibility debt, never the default.

## CSRF

- State-changing requests carry a CSRF defense: a synchronizer token,
  a session-bound double-submit cookie, or Fetch Metadata checks
  accepting `Sec-Fetch-Site: same-origin`/`none` (sibling subdomains
  arrive `same-site` and pass a cross-site-only check), with an
  `Origin`/`Referer` fallback.
- `SameSite=Lax` is the session-cookie default; `None` requires
  `Secure` plus a session-bound token for cross-site flows.
- No state changes on `GET`.

## Rate limiting and exposure

- Public endpoints are rate-limited, expensive operations more
  strictly, per IP and per authenticated user.
- Errors returned to users are generic; detail stays in server logs.
- Payments and sensitive transactions are verified against the
  server-side finalized record — recipient, amount, a single-use
  reference bound to the order — never against client-reported values;
  each reference pays for one order only.

## Dependencies

- Lockfiles are committed; CI installs from the lock, not the manifest.
- A vulnerability scanner runs over dependencies; a new high or critical
  alert on an added dependency is a finding.
