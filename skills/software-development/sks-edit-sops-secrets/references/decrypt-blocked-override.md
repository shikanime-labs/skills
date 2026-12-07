# Decrypt-Blocked Override

Consumer override for when no local key decrypts a render-repo
secret. Load when the BLOCKED-on-decrypt stop fires and the goal
is a non-secret value change.

When the BLOCKED-on-decrypt stop fires (no local key is a recipient of a
render-repo secret) and the goal is a NON-secret value change, there is a
validated alternative to requesting recipient access:

1. Read the secret's KEYS and its plumbing from plaintext sources only —
   the kustomization `secretGenerator`/`envFrom` wiring and the live pod
   spec. Never read secret values you cannot decrypt.
2. If a container consumes the secret via `envFrom`, add the corrected
   value as an `env[]` entry on THAT container in the overlay: k8s resolves
   `env[]` before `envFrom`, so the override wins without touching the
   ciphertext, the recipient set, or Flux decryption.
3. Guard duplicate names first: if the base declares the same `env` name,
   use an openapi-style patch targeting the variable name; a plain JSON6902
   `add` on `/env/-` is safe only against a base whose `env` list lacks the
   name (check the live object).
4. Render-verify with `kustomize build <overlay>` — new variable present,
   every pre-existing variable still intact — then land through the normal
   PR gates.

Constraints: the new value must genuinely be non-secret config, and the
consumer must be a k8s container (`envFrom`/`env` shape). Key rotation,
re-encryption, and recipient changes are NOT covered — those still require
a recipient key.
