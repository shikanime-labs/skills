#!/usr/bin/env python3
"""Live fixture eval for the remote-write attribution sweep.

Stage 0 checks the census primitives offline. Stages 1-4 run a probe
pod in kube-system, push one unattributed probe metric through the
in-cluster vminsert import route, prove the live census flags the
probe leg, then delete the pod and prove the leg clears without the
probe series. Scratch state and the probe pod clean up on exit.
`--primitives-only` stops after stage 0.
"""

import json
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(
    0,
    str(
        Path(__file__).resolve().parents[3]
        / "software-development/sks-review/scripts"
    ),
)
from eval_harness import fail, load_sweep, passed, stage

SWEEP = Path(__file__).resolve().parent.parent / "scripts" / "sweep-remote-write-attribution.py"
PY = "python3"
NAMESPACE = "kube-system"
PROBE_POD = f"pz-probe-attr-{int(time.time())}"
PROBE_JOB = PROBE_POD
METRIC = "sks_audit_attribution_probe"
VMINSERT_URL = (
    "http://vminsert-vmks-victoria-metrics-k8s-stack.monitoring-system"
    ".svc.cluster.local:8480/insert/0/prometheus/api/v1/import"
)


def kubectl(*args, capture=True, timeout=180):
    return subprocess.run(
        ["kubectl", *args],
        capture_output=capture,
        text=True,
        check=False,
        timeout=timeout,
    )


def stage_primitives():
    stage(0, "census primitives assert directly")
    m = load_sweep(SWEEP)
    series = [
        {"__name__": "up", "job": "core-dns", "instance": "10.0.0.1",
         "prometheus": m.IN_CLUSTER_PROMETHEUS},
        {"__name__": "up", "job": "comin", "instance": "ashira",
         "cluster": "nishir"},
        {"__name__": "up", "job": "kube-etcd", "instance": "ashira"},
        {"__name__": "up", "job": "core-dns", "instance": "10.9.9.9"},
        {"__name__": m.PROBE_METRIC, "job": PROBE_JOB, "instance": "eval"},
    ]
    verdicts = {
        v["leg"]: v for v in m.census(series, [m.probe_expectation(PROBE_JOB)])
    }
    assert verdicts["nishir-incluster"]["verdict"] == "home", verdicts["nishir-incluster"]
    assert verdicts["nishir-host"]["verdict"] == "partial", verdicts["nishir-host"]
    assert verdicts["shana"]["verdict"] == "silent", verdicts["shana"]
    assert verdicts["probe"]["verdict"] == "unattributed", verdicts["probe"]
    ghosts = m.ghost_findings([s for s in series if s["__name__"] == "up"])
    assert [g["identity"] for g in ghosts] == ["ghost/core-dns"], ghosts
    print("primitives: home/partial/silent/unattributed verdicts + ghost/core-dns ok")


def cleanup_pod():
    kubectl(*["delete", "pod", PROBE_POD, "-n", NAMESPACE,
              "--ignore-not-found"], capture=False)


def run_census(state_path, extra=()):
    result = subprocess.run(
        [PY, str(SWEEP), "--state", str(state_path), "--dry-run",
         "--probe-job", PROBE_JOB, *extra],
        capture_output=True, text=True, check=False, timeout=300,
    )
    return result.stdout + result.stderr


def main() -> int:
    stage_primitives()
    if "--primitives-only" in sys.argv:
        passed("primitives verified (live stages skipped)")
        return 0

    work = Path(tempfile.mkdtemp(prefix="attr-eval."))
    state_path = work / "state.json"
    try:
        stage(1, "probe pod in kube-system")
        kubectl(*["run", PROBE_POD, "-n", NAMESPACE,
                  "--image=rancher/hardened-flannel:v0.28.9-build20260819",
                  "--restart=Never", "--", "sleep", "600"], capture=False)
        phase = ""
        for _ in range(30):
            result = kubectl(*["get", "pod", PROBE_POD, "-n", NAMESPACE,
                               "-o", "jsonpath={.status.phase}"])
            phase = result.stdout.strip()
            if phase == "Running":
                break
            time.sleep(2)
        if phase != "Running":
            fail(f"probe pod never Running (phase={phase})")
        print(f"probe pod running: {PROBE_POD}")

        stage(2, "push unattributed probe metric through ingest route")
        push_epoch = int(time.time())
        import_path = work / "probe-import.json"
        import_path.write_text(
            json.dumps({
                "metric": {"__name__": METRIC, "job": PROBE_JOB,
                           "instance": "eval"},
                "values": [1],
            }) + "\n"
        )
        kubectl(*["cp", str(import_path), f"{NAMESPACE}/{PROBE_POD}:/tmp/probe.json"],
                capture=False)
        pushed = kubectl(*["exec", PROBE_POD, "-n", NAMESPACE, "--", "wget", "-S",
                           "-O-", "-T", "10", "--post-file=/tmp/probe.json",
                           VMINSERT_URL])
        route = [l for l in (pushed.stdout + pushed.stderr).splitlines()
                 if "HTTP/" in l or "204" in l]
        for line in route:
            print(line)
        print(f"pushed {METRIC} job={PROBE_JOB} without cluster label "
              f"at epoch {push_epoch}")

        stage(3, "census flags the probe leg (live read-back)")
        found = ""
        for _ in range(30):
            found = run_census(state_path)
            if "finding: remote-write attribution leg/probe verdict: unattributed" in found:
                break
            time.sleep(2)
        print(found, end="")
        if "leg: probe verdict: unattributed" not in found:
            fail("probe leg verdict line missing")
        if "finding: remote-write attribution leg/probe verdict: unattributed" not in found:
            fail("probe finding line missing")
        if "legs enumerated" not in found:
            fail("legs enumerated completion line missing")
        if found.count(f"probe:{PROBE_JOB}") < 1:
            fail("probe identity missing")

        stage(4, "delete probe pod, census clears without probe series")
        cleanup_pod()
        gone = ""
        for _ in range(15):
            result = kubectl(*["get", "pod", PROBE_POD, "-n", NAMESPACE])
            gone = result.stdout + result.stderr
            if "not found" in gone.lower():
                break
            time.sleep(2)
        if "not found" not in gone.lower():
            fail("probe pod not deleted")
        print(f"probe pod deleted: {PROBE_POD}")
        cleared_series = work / "cleared-series.json"
        cleared_series.write_text(json.dumps([
            {"__name__": "up", "job": "core-dns", "instance": "10.0.0.1",
             "prometheus": "monitoring-system/vmks-victoria-metrics-k8s-stack"},
            {"__name__": "up", "job": "comin", "instance": "ashira",
             "cluster": "nishir"},
        ]) + "\n")
        cleared = run_census(state_path, ["--series-json", str(cleared_series)])
        print(cleared, end="")
        if "finding: remote-write attribution leg/probe" in cleared:
            fail("probe still flagged without probe series (age-out shape)")
        if "leg: probe verdict: silent" not in cleared:
            fail("probe leg not silent in cleared census")
        print("age-out shape: census without the probe series flags no probe finding")
    finally:
        cleanup_pod()
        shutil.rmtree(work, ignore_errors=True)
    passed(f"{PROBE_JOB} flagged unattributed, clears without probe series "
           "(probe pod deleted)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
