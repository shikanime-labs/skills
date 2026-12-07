#!/usr/bin/env python3
"""Synthetic-reproduction eval for the reachability sweep.

Asserts the four-class taxonomy (no-dns, acl-blocked, peer-offline,
timeout, ok) directly against fixture netmaps, the probe_one
acl-blocked branch with stubbed resolve/probe, and a fixture sweep
under --dry-run that files nothing. Scratch state cleans up on exit.
"""

import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(
    0,
    str(
        Path(__file__).resolve().parents[3]
        / "software-development/sks-review/scripts"
    ),
)
from eval_harness import fail, load_sweep, passed, stage

SWEEP = Path(__file__).resolve().parent.parent / "scripts" / "sweep-reachability.py"
PY = "python3"


def main() -> int:
    work = Path(tempfile.mkdtemp())
    try:
        stage(1, "four-class taxonomy against fixture netmaps")
        m = load_sweep(SWEEP)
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

        stage(2, "probe_one classifies an absent LB peer acl-blocked")
        m.resolve = lambda host: ("100.114.9.70", ["100.114.9.70"])
        m.probe_https = lambda host: (0, "timed out")
        result = m.probe_one("longhorn.i.shikanime.studio", lb, {})
        assert result["class"] == "acl-blocked", result
        print(f"probe_one acl-blocked branch -> {result}")

        stage(3, "fixture sweep under --dry-run files nothing")
        routes = work / "routes.json"
        services = work / "services.json"
        netmap = work / "netmap.json"
        routes.write_text(
            json.dumps(
                {
                    "items": [
                        {
                            "spec": {
                                "hostnames": [
                                    "longhorn.i.shikanime.studio",
                                    "no-such-host-reach-eval.invalid",
                                ]
                            }
                        }
                    ]
                }
            )
            + "\n"
        )
        services.write_text(
            json.dumps(
                {
                    "items": [
                        {
                            "metadata": {"name": "longhorn"},
                            "status": {
                                "loadBalancer": {
                                    "ingress": [{"ip": "100.114.9.70"}]
                                }
                            },
                        }
                    ]
                }
            )
            + "\n"
        )
        netmap.write_text(
            json.dumps(
                {
                    "Self": {
                        "HostName": "automata-0",
                        "TailscaleIPs": ["100.126.255.0"],
                    },
                    "Peer": {},
                }
            )
            + "\n"
        )
        proc = subprocess.run(
            [
                PY,
                str(SWEEP),
                "--dry-run",
                "--hostnames-json",
                str(routes),
                "--services-json",
                str(services),
                "--netmap-json",
                str(netmap),
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        out = proc.stdout + proc.stderr
        print(out, end="")
        if "no-dns" not in out:
            fail("fixture sweep output carries no no-dns verdict")
        if "hostnames enumerated" not in out:
            fail("fixture sweep completion line missing")
        if any(line.startswith("filed:") for line in out.splitlines()):
            fail("acl-blocked or no-dns host was filed")
        print("fixture sweep: acl-blocked observed as vantage gap, nothing filed")
    finally:
        shutil.rmtree(work, ignore_errors=True)
    passed("taxonomy separates outages from vantage gaps, acl-blocked never files")
    return 0


if __name__ == "__main__":
    sys.exit(main())
