# Route Audit: Hostname Dupes, Hostname Split, Forbidden Annotations

Run from the manifests repo root (adjust REPO below). Python 3, stdlib only.
Detects, across all gateway route/annotation YAML:

1. Duplicate hostname entries inside a single hostnames list (survives
   `kustomize build` — real defect).
2. Hostname split violations: `overlays/nishir/` patches must carry only
   `i.shikanime.studio`; `overlays/nishir-tailnet/` only `taila659a.ts.net`.
3. Forbidden annotations (e.g. `tailscale.com/auth` added without intent).

## Audit script

```python
import re, subprocess, collections

REPO = "."  # manifests repo root
out = subprocess.run(
    ["git", "ls-files"], capture_output=True, text=True, cwd=REPO
).stdout.splitlines()
problems = []
for f in out:
    if not f.endswith(".yaml"):
        continue
    try:
        text = open(f"{REPO}/{f}").read()
    except Exception as e:
        problems.append(f"{f}: unreadable ({e})")
        continue
    if "tailscale.com/auth" in text:
        problems.append(f"{f}: tailscale.com/auth present")
    if "taila659a" not in text and "i.shikanime.studio" not in text:
        continue
    for i, doc in enumerate(text.split("\n---")):
        hosts = re.findall(
            r"^\s+- ([\w.-]+\.(?:taila659a\.ts\.net|i\.shikanime\.studio))\s*$",
            doc,
            re.M,
        )
        dupes = [h for h, c in collections.Counter(hosts).items() if c > 1]
        if dupes:
            problems.append(f"{f} doc{i}: duplicate hostnames {dupes}")

for f in out:
    if not f.endswith("patch-httproute.yaml"):
        continue
    text = open(f"{REPO}/{f}").read()
    nf = "/" + f  # git ls-files paths carry no leading slash
    if "/overlays/nishir/" in nf and "taila659a.ts.net" in text:
        problems.append(f"{f}: tailnet hostname in nishir overlay")
    if "/overlays/nishir-tailnet/" in nf and "i.shikanime.studio" in text:
        problems.append(f"{f}: public hostname in nishir-tailnet overlay")

print("AUDIT CLEAN" if not problems else "\n".join(problems))
```

## Batch dedupe of repeated hostname lines

Same-file fix for the dupes above — collapse two consecutive identical
hostname lines into one:

```python
import re, subprocess

out = subprocess.run(
    ["git", "ls-files"], capture_output=True, text=True
).stdout.splitlines()
pat = re.compile(r"^(    - [\w.-]+\.taila659a\.ts\.net)\n\1\n", re.M)
for f in out:
    if f.endswith("patch-httproute.yaml") and "nishir-tailnet" in f:
        text = open(f).read()
        new, n = pat.subn(r"\1\n", text)
        if n:
            open(f, "w").write(new)
            print(f, "deduped", n)
```

Always follow with `kustomize build` on every touched overlay and a fresh
audit run before pushing.

## Reading the live Envoy route table (what actually attached to what)

Use when a manifest says a policy targets a route and you need to know
what the running Envoy carries: a policy can target a HTTPRoute that no
longer lists the backend it was written for. Read-only.

1. Port-forward the gateway proxy's admin port (`19000`, ns
   `envoy-gateway-system`) and GET
   `/config_dump?resource=dynamic_route_configs`; `include_eds` returns no
   route tables.
2. Each dump entry is wrapped: `entry["route_config"]["virtual_hosts"]`.
   Virtual host names are `<ns>/<gateway>/https/<hostname, dots as _ >`,
   e.g. `shikanime/inference/https/inference_i_shikanime_studio`, not the
   gateway name.
3. Per route entry the fields sit one level down, under `route`:
   `route.retry_policy.retry_on`, `route.retry_policy.num_retries`,
   `route.retry_policy.per_try_idle_timeout`, `route.hash_policy`. Reading
   `entry["retry_policy"]` prints "no retry policy anywhere" for a table
   that carries one.
4. Attached policies and backend order:
   `metadata.filter_metadata["envoy-gateway"]["policies"]` and
   `["resources"][0]["annotations"]["backend-ref-priority"]`
   (`<rule>:<backend>:<priority>,...`), the annotation to filter for
   "rules that reach backend X".
5. Not every entry is a proxy route: header-less matches and
   `direct_response` entries exist, so `.get()` the `match.headers` and
   `route` keys instead of indexing.

A targeting defect is confirmed when the routes carrying the policy and
the rules listing the backend are different, non-empty sets, both counted
from the same virtual host.
