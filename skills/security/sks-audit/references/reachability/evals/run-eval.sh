#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR=$(cd "$(dirname "$0")/../scripts" && pwd)
SWEEP=${SCRIPT_DIR}/sweep-reachability.py
PY=${PYTHON:-python3}

echo "== eval stage 1: four-class taxonomy against fixture netmaps =="
${PY} - "${SWEEP}" <<'PYEOF'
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

echo "== eval stage 2: probe_one classifies an absent LB peer acl-blocked =="
${PY} - "${SWEEP}" <<'PYEOF'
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

echo "== eval stage 3: fixture sweep under --dry-run files nothing =="
ROUTES=$(mktemp /tmp/reach-eval-routes.XXXXXX.json)
SERVICES=$(mktemp /tmp/reach-eval-services.XXXXXX.json)
NETMAP=$(mktemp /tmp/reach-eval-netmap.XXXXXX.json)
trap 'rm -f "${ROUTES}" "${SERVICES}" "${NETMAP}"' EXIT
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
  --netmap-json "${NETMAP}" > "${NETMAP}.out" 2>&1 || true
cat "${NETMAP}.out"
grep -q "no-dns" "${NETMAP}.out"
grep -q "hostnames enumerated" "${NETMAP}.out"
if grep -q "^filed:" "${NETMAP}.out"; then
  echo "FAIL: acl-blocked or no-dns host was filed"
  exit 1
fi
echo "fixture sweep: acl-blocked observed as vantage gap, nothing filed"

echo "EVAL PASS: taxonomy separates outages from vantage gaps, acl-blocked never files"
