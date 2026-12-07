#!/usr/bin/env bash
set -euo pipefail

HARNESS_DIR=$(cd "$(dirname "$0")/../../../software-development/sks-edit/scripts" && pwd)
# shellcheck source=/dev/null
source "${HARNESS_DIR}/eval-harness.sh"
eval_init sweep-reachability.py

eval_stage "four-class taxonomy against fixture netmaps"
eval_py <<'PYEOF'
import importlib.util
import sys

spec = importlib.util.spec_from_file_location("sweep", sys.argv[1])
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
lb = {"100.114.9.70": "longhorn"}
peers = {
    "100.116.133.120": {"host": "bazarr-gateway", "online": True},
    "100.101.99.114": {
        "host": "copyparty",
        "online": False,
        "last_seen": "2026-01-01T00:00:00Z",
    },
}
cases = [
    ("gone.example", 0, "", None, [], "no-dns"),
    (
        "longhorn.i.example",
        0,
        "timed out",
        "100.114.9.70",
        ["100.114.9.70"],
        "acl-blocked",
    ),
    (
        "copyparty.i.example",
        0,
        "timed out",
        "100.101.99.114",
        ["100.101.99.114"],
        "peer-offline",
    ),
    (
        "bazarr.i.example",
        0,
        "timed out",
        "100.116.133.120",
        ["100.116.133.120"],
        "timeout",
    ),
    (
        "bazarr.i.example",
        401,
        "",
        "100.116.133.120",
        ["100.116.133.120"],
        "ok",
    ),
]
for host, code, detail, ip, ips, want in cases:
    got = m.classify(host, code, detail, ip, ips, lb, peers)
    assert got == want, (host, got, want)
    print(f"classify {host} -> {got}")
print("taxonomy: no-dns, acl-blocked, peer-offline, timeout, ok all pass")
PYEOF

eval_stage "probe_one classifies an absent LB peer acl-blocked"
eval_py <<'PYEOF'
import importlib.util
import sys

spec = importlib.util.spec_from_file_location("sweep", sys.argv[1])
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
m.resolve = lambda host: ("100.114.9.70", ["100.114.9.70"])
m.probe_https = lambda host: (0, "timed out")
result = m.probe_one("longhorn.i.shikanime.studio", {"100.114.9.70": "longhorn"}, {})
assert result["class"] == "acl-blocked", result
print(f"probe_one acl-blocked branch -> {result}")
PYEOF

eval_stage "fixture sweep under --dry-run files nothing"
ROUTES=${WORK}/routes.json
SERVICES=${WORK}/services.json
NETMAP=${WORK}/netmap.json
cat > "${ROUTES}" <<'JSON'
{"items": [{"spec": {"hostnames": ["longhorn.i.shikanime.studio", "no-such-host-reach-eval.invalid"]}}]}
JSON
cat > "${SERVICES}" <<'JSON'
{"items": [{"metadata": {"name": "longhorn"}, "status": {"loadBalancer": {"ingress": [{"ip": "100.114.9.70"}]}}}]}
JSON
cat > "${NETMAP}" <<'JSON'
{"Self": {"HostName": "automata-0", "TailscaleIPs": ["100.126.255.0"]}, "Peer": {}}
JSON
${PY} "${SWEEP}" --dry-run --hostnames-json "${ROUTES}" --services-json "${SERVICES}" \
  --netmap-json "${NETMAP}" > "${WORK}/netmap.out" 2>&1 || true
cat "${WORK}/netmap.out"
grep -q "no-dns" "${WORK}/netmap.out"
grep -q "hostnames enumerated" "${WORK}/netmap.out"
if grep -q "^filed:" "${WORK}/netmap.out"; then
  echo "FAIL: acl-blocked or no-dns host was filed"
  exit 1
fi
echo "fixture sweep: acl-blocked observed as vantage gap, nothing filed"

eval_pass "taxonomy separates outages from vantage gaps, acl-blocked never files"
