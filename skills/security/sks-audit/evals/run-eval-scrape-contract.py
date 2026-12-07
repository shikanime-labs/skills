#!/usr/bin/env python3
"""Offline fixture eval: builds synthetic CR dumps (clean / mismatch /
unrouted) and asserts the sweep's exit codes and reason lines. No
cluster mutation."""

import json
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
from eval_harness import fail, passed, stage

SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / \
    "sweep-scrape-contract.py"


def scrape(name, model):
    return {
        "metadata": {"namespace": "shikanime", "name": name},
        "spec": {
            "selector": {"matchLabels": {"app.kubernetes.io/instance": name}},
            "endpoints": [{"port": "http", "params": {"model": [model]}}],
        },
    }


def build_fixtures(out: Path):
    dumps = {
        "scrapes.json": {"items": [
            scrape("clean", "served-model"),
            scrape("drifted", "old-model"),
            scrape("unrouted", "ghost-model"),
            {"metadata": {"namespace": "shikanime", "name": "no-model"},
             "spec": {"selector": {"matchLabels": {"app": "plain"}},
                      "endpoints": [{"port": "http"}]}},
        ]},
        "routes.json": {"items": [{
            "metadata": {"namespace": "shikanime", "name": "served"},
            "spec": {"rules": [{"backendRefs": [
                {"name": "clean", "modelNameOverride": "served-model"},
                {"name": "drifted", "modelNameOverride": "~new-model"},
            ]}]},
        }]},
        "aiservices.json": {"items": [
            {"metadata": {"namespace": "shikanime", "name": "clean"},
             "spec": {"backendRef": {"kind": "Backend", "name": "clean"}}},
            {"metadata": {"namespace": "shikanime", "name": "drifted"},
             "spec": {"backendRef": {"kind": "Backend", "name": "drifted"}}},
        ]},
        "backends.json": {"items": [
            {"metadata": {"namespace": "shikanime", "name": "clean"},
             "spec": {"endpoints": [{"fqdn": {
                 "hostname": "clean-headless.shikanime.svc.cluster.local",
                 "port": 8080}}]}},
            {"metadata": {"namespace": "shikanime", "name": "drifted"},
             "spec": {"endpoints": [{"fqdn": {
                 "hostname": "drifted.shikanime.svc.cluster.local",
                 "port": 8080}}]}},
        ]},
        "services.json": {"items": [
            {"metadata": {"namespace": "shikanime", "name": "clean"},
             "spec": {"selector": {"app.kubernetes.io/instance": "clean"}}},
            {"metadata": {"namespace": "shikanime", "name": "clean-headless"},
             "spec": {"selector": {"app.kubernetes.io/instance": "clean"}}},
            {"metadata": {"namespace": "shikanime", "name": "drifted"},
             "spec": {"selector": {"app.kubernetes.io/instance": "drifted"}}},
            {"metadata": {"namespace": "shikanime", "name": "unrouted"},
             "spec": {"selector": {"app.kubernetes.io/instance": "unrouted"}}},
        ]},
    }
    for name, payload in dumps.items():
        (out / name).write_text(json.dumps(payload))


def run_sweep(d: Path, only: str | None = None) -> subprocess.CompletedProcess:
    scrapes = d / "scrapes.json"
    if only:
        data = json.loads(scrapes.read_text())
        data["items"] = [i for i in data["items"]
                         if i["metadata"]["name"] == only]
        scrapes = d / f"scrapes-{only}.json"
        scrapes.write_text(json.dumps(data))
    return subprocess.run(
        [sys.executable, str(SCRIPT),
         "--scrapes-json", str(scrapes),
         "--routes-json", str(d / "routes.json"),
         "--aiservices-json", str(d / "aiservices.json"),
         "--backends-json", str(d / "backends.json"),
         "--services-json", str(d / "services.json")],
        capture_output=True, text=True, check=False)


def expect(cond: bool, msg: str):
    if not cond:
        fail(msg)


def main() -> int:
    with tempfile.TemporaryDirectory(prefix="scrape-drift-eval.") as tmp:
        d = Path(tmp)
        stage(0, "build fixtures")
        build_fixtures(d)

        stage(1, "clean fixture exits 0")
        r = run_sweep(d, "clean")
        expect(r.returncode == 0, f"clean fixture exited nonzero\n{r.stdout}")
        expect("ok: scrape shikanime/clean" in r.stdout, "clean ok line")
        expect("completion check: enumerated 1 of 1 vmservicescrapes"
               in r.stdout, "clean completion check")

        stage(2, "drifted fixture flags contract-mismatch, exit 1")
        r = run_sweep(d, "drifted")
        expect(r.returncode != 0, "drifted fixture exited 0")
        expect("finding: scrape model drift shikanime/drifted" in r.stdout,
               "drifted finding line")
        expect("contract-mismatch" in r.stdout, "drifted reason")

        stage(3, "unrouted fixture flags contract-param-no-route")
        r = run_sweep(d, "unrouted")
        expect(r.returncode != 0, "unrouted fixture exited 0")
        expect("contract-param-no-route" in r.stdout, "unrouted reason")

        stage(4, "full fixture set enumerates all four")
        r = run_sweep(d)
        print(r.stdout)
        expect("sweep: 4 vmservicescrapes enumerated" in r.stdout,
               "full sweep count")
        expect("completion check: enumerated 4 of 4 vmservicescrapes"
               in r.stdout, "full completion check")

    passed("clean passed, drifted flagged contract-mismatch, "
           "unrouted flagged contract-param-no-route, completion check covers "
           "all fixtures")
    return 0


if __name__ == "__main__":
    sys.exit(main())
