# Authelia OIDC Gate for a Tailnet Service

Recipe for gating a `*.i.shikanime.studio` service behind the house authelia
SSO. Ship ALL FOUR pieces in one PR — every missing piece renders clean and
only fails at runtime.

## Pieces (one PR)

1. `securitypolicy.yaml` in the service's tailnet overlay.
2. The overlay `kustomization.yaml`: a `resources` entry for the new file AND
   a `secretGenerator` whose `name` equals the SecurityPolicy's
   `clientSecret.name` (house pattern: `<app>-oidc-client`, envs pointing at
   `<app>-oidc-client/.enc.env`).
3. `<app>-oidc-client/.enc.env` — key `client-secret`, encrypted with rule
   `^(client-secret)$` and the three fleet recipients (telsha / nixtar /
   nishir; nishir is the Flux key that decrypts at deploy).
4. The authelia `configuration.enc.yaml`: append the client to
   `identity_providers.oidc.clients` (reject a duplicate `client_id` first).

## SecurityPolicy shape

```yaml
apiVersion: gateway.envoyproxy.io/v1alpha1
kind: SecurityPolicy
metadata:
  name: <app>-oidc-client
  namespace: shikanime
spec:
  targetRefs:
    - name: <app>            # the app's HTTPRoute
      kind: HTTPRoute
      group: gateway.networking.k8s.io
  oidc:
    provider:
      issuer: https://accounts.i.shikanime.studio
    clientID: <app>
    clientSecret:
      name: <app>-oidc-client
    redirectURL: https://<app>.i.shikanime.studio/oauth2/callback
    logoutPath: /oauth2/logout
    scopes: [openid, profile]
    cookieDomain: i.shikanime.studio
    jwt:
      extractFrom:
        headers: [X-Id-Token]
      remoteJWKS:
        uri: https://accounts.i.shikanime.studio/jwks.json
      audiences: [<app>]
      claimToHeaders:
        - claim: preferred_username
          header: X-WEBAUTH-USER
```

In-repo references: the copyparty overlay's `securitypolicy.yaml` is the
full-featured template (cookie + jwt blocks); the qbittorrent one is the
minimal form. Copy the closest and edit.

Why the extra blocks are not optional decoration:

- `cookieDomain` scoped to the PARENT domain — host-scoped cookies do not
  survive the authelia redirect round-trip and the user lands in an
  `oauth.missing_credentials` loop.
- `jwt.extractFrom.headers [X-Id-Token]` — the default Bearer-in-Authorization
  extraction reads empty on browser requests and every call rejects with
  "Jwt is missing".

## Authelia client entry

```yaml
- authorization_policy: one_factor
  client_id: <app>
  client_name: <App>
  client_secret: $pbkdf2-sha512$310000$<salt>$<digest>
  consent_mode: implicit
  redirect_uris: [https://<app>.i.shikanime.studio/oauth2/callback]
  scopes: [openid, profile]
```

The hash format is exact: `$pbkdf2-sha512$310000$<UNPADDED b64 of a 16-byte
salt>$<UNPADDED b64 of the 64-byte digest>` — parts are 22 and 86 chars.
Every sibling client uses these parameters; match byte-for-byte instead of
trusting a lenient decoder:

```python
salt = secrets.token_bytes(16)
digest = hashlib.pbkdf2_hmac("sha512", pw.encode(), salt, 310000, dklen=64)
b64 = lambda b: base64.b64encode(b).decode().rstrip("=")
hashed = "$pbkdf2-sha512$310000$" + b64(salt) + "$" + b64(digest)
```

Register the client by decrypt-edit-reencrypt of the authelia envelope:
re-encrypt with the rule and recipients parsed from THAT file's own footer
(`encrypted_regex:` / `recipient:` under the YAML `sops:` block — env-style
footer keys match nothing there), JSON intermediate with
`--input-type json --output-type yaml`, roundtrip-compare against the
intended plaintext, purge plaintext temps in their own command. Recover the
client secret for hashing by decrypting your own `.enc.env` in memory.

## Render verification (decoded, not literal)

`kubectl kustomize <overlay>`, then assert — rc=0 alone proves nothing,
kustomize does not validate cross-object references:

- SecurityPolicy doc present and targeting the app's HTTPRoute.
- The `<app>-oidc-client` Secret doc PRESENT (a forgotten `secretGenerator`
  stanza still renders clean).
- Secret `data` values are base64-encoded at render, so `ENC[` never appears
  literally — decode the value and assert the `ENC[AES256_GCM` prefix (or
  audit the source `.enc.env` directly).
- Every pre-existing doc still renders (compare doc count/kinds before vs
  after).

## Notes

- If the generated Secret name collides with another resource in the overlay,
  the house pattern is a `namereference.yaml` kustomize configuration (see the
  qbittorrent overlay).
- An HTTPRoute-targeted SecurityPolicy gates the HTTPS GUI path only —
  TCPRoute/UDPRoute listeners stay outside the OIDC gate.
