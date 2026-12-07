#!/usr/bin/env python3
"""Synthetic-reproduction eval: creates a failing and a suspended CronJob
in kube-system on the CP-admin vantage (ssh root@ashira), asserts the sweep
parser directly, then runs two sweep passes and asserts the findings.
Cleans the synthetic CronJobs and the state file up on exit."""

import datetime
import importlib.util
import itertools
import os
import re
import shlex
import subprocess
import sys
import tempfile
import time
from pathlib import Path

NAMESPACE = "kube-system"
SCRIPT_DIR = Path(__file__).resolve().parent.parent / "scripts"
SWEEP = SCRIPT_DIR / "sweep-cronjob-health.py"
PY = os.environ.get("PYTHON", "python3")
SSH = os.environ.get("EVAL_SSH_TARGET", "root@ashira")
KCTL = "/var/lib/rancher/rke2/bin/kubectl"


def remote_kubectl(*args, check=True):
    remote = f"KUBECONFIG=/etc/rancher/rke2/rke2.yaml {KCTL}"
    remote += "".join(f" {shlex.quote(arg)}" for arg in args)
    return subprocess.run(
        ["ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=10", SSH, remote],
        capture_output=True,
        text=True,
        check=check,
    )


def cleanup(fail_cron, susp_cron, state):
    for cronjob in (fail_cron, susp_cron):
        remote_kubectl(
            "delete", "cronjob", cronjob, "-n", NAMESPACE,
            "--ignore-not-found", check=False,
        )
    try:
        os.unlink(state)
    except FileNotFoundError:
        pass


def fail(message):
    print(f"FAIL: {message}")
    sys.exit(1)


def stage0_synthetic_cronjobs(fail_cron, susp_cron):
    print("== eval stage 0: synthetic CronJobs via CP-admin vantage ==")
    remote_kubectl(
        "create", "cronjob", fail_cron, "-n", NAMESPACE,
        "--schedule=* * * * *", "--image=busybox:latest",
        "--", "/bin/sh", "-c", "exit 1",
    )
    remote_kubectl(
        "patch", "cronjob", fail_cron, "-n", NAMESPACE, "--type=json",
        '-p=[{"op":"add","path":"/spec/jobTemplate/spec/backoffLimit",'
        '"value":0}]',
    )
    remote_kubectl(
        "create", "cronjob", susp_cron, "-n", NAMESPACE,
        "--schedule=* * * * *", "--image=busybox:latest",
        "--", "/bin/sh", "-c", "exit 1",
    )
    remote_kubectl(
        "patch", "cronjob", susp_cron, "-n", NAMESPACE,
        '-p={"spec":{"suspend":true}}',
    )
    remote_kubectl(
        "get", "cronjob", fail_cron, susp_cron, "-n", NAMESPACE,
        "-o",
        "custom-columns=NAME:.metadata.name,SCHED:.spec.schedule,"
        "SUSPEND:.spec.suspend,LIMIT:.spec.jobTemplate.spec.backoffLimit",
    )


def load_sweep_module():
    spec = importlib.util.spec_from_file_location("sweep", str(SWEEP))
    assert spec is not None and spec.loader is not None, SWEEP
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def stage1_parser_asserts():
    print("== eval stage 1: parser stages assert directly ==")
    m = load_sweep_module()
    now = datetime.datetime.now(datetime.UTC)
    cases = {
        "* * * * *": 60,
        "*/2 * * * *": 120,
        "0 */6 * * *": 21600,
        "0 3 * * 0": 604800,
    }
    for sched, seconds in cases.items():
        cron = m.parse_schedule(sched)
        assert cron, sched
        start = now - datetime.timedelta(days=m.SCAN_BACK_DAYS)
        matches = m.match_datetimes(cron, start, now + datetime.timedelta(days=2))
        period = min((b - a for a, b in itertools.pairwise(matches)), default=None)
        assert period == datetime.timedelta(seconds=seconds), (sched, period)
        print(f"parser: {sched} -> period {period}")
    step = m.parse_schedule("0 4 */7 * *")
    matches = m.match_datetimes(
        step,
        datetime.datetime(2026, 11, 1, tzinfo=datetime.UTC),
        datetime.datetime(2026, 11, 20, tzinfo=datetime.UTC),
    )
    days = sorted({t.day for t in matches})
    assert days == [1, 8, 15], days
    print(f"parser: 0 4 */7 * * -> dom step {days} (not daily)")
    feb = m.parse_schedule("30 4 31 2 *")
    assert feb is not None
    feb_matches = m.match_datetimes(
        feb,
        datetime.datetime(2026, 1, 1, tzinfo=datetime.UTC),
        datetime.datetime(2026, 3, 1, tzinfo=datetime.UTC),
    )
    assert feb_matches == [], feb_matches
    print("parser: 30 4 31 2 * parses per-field, fires never (no flags)")
    stale_probe = {
        "metadata": {
            "namespace": "eval",
            "name": "stale-probe",
            "creationTimestamp": "2026-01-01T00:00:00Z",
        },
        "spec": {
            "schedule": "* * * * *",
            "suspend": False,
            "jobTemplate": {
                "spec": {
                    "template": {
                        "spec": {"containers": [], "restartPolicy": "Never"}
                    }
                }
            },
        },
        "status": {
            "lastScheduleTime": (now - datetime.timedelta(minutes=10))
            .isoformat()
            .replace("+00:00", "Z")
        },
    }
    finding = m.evaluate_cronjob(stale_probe, {}, {}, {"items": []}, now)
    assert "stale-schedule" in finding["reasons"], finding["reasons"]
    print(f"stale branch: 10-min-old lastScheduleTime -> {finding['reasons']}")
    fresh_probe = dict(stale_probe)
    fresh_probe["status"] = {
        "lastScheduleTime": (now - datetime.timedelta(seconds=30))
        .isoformat()
        .replace("+00:00", "Z")
    }
    finding = m.evaluate_cronjob(fresh_probe, {}, {}, {"items": []}, now)
    assert finding["reasons"] == [], finding["reasons"]
    print("fresh cronjob: no flags")


def run_sweep(state, out_path):
    with open(out_path, "w") as handle:
        subprocess.run(
            [PY, str(SWEEP), "--state", state, "--dry-run"],
            stdout=handle,
            stderr=subprocess.STDOUT,
            check=True,
        )
    with open(out_path) as handle:
        return handle.read()


def stage2_first_sweep(state, fail_cron):
    print("== eval stage 2: first sweep — nothing flagged yet, suspended "
          "observed ==")
    text = run_sweep(state, f"{state}.first")
    print(text)
    susp_lines = [
        line for line in text.splitlines() if "cronjob-eval-susp" in line
    ]
    if not any("parked suspension" in line for line in susp_lines):
        fail("suspended cron not observed as parked suspension in sweep 1")
    if f"finding: cronjob health kube-system/{fail_cron}" in text:
        fail("failing cron flagged in sweep 1 (expected not yet)")
    print("sweep 1: suspended cron observed, failing cron not yet flagged")


def stage3_wait_for_failure(fail_cron):
    print("== eval stage 3: wait for a real missed slot + backoff exhaustion ==")
    print("waiting up to ~3 min for job creation and failure...")
    failed_job = ""
    for _ in range(90):
        result = remote_kubectl(
            "get", "jobs", "-n", NAMESPACE, "--no-headers", check=False
        )
        for line in result.stdout.splitlines():
            if fail_cron in line:
                failed_job = line.split()[0]
                break
        if failed_job:
            break
        time.sleep(2)
    if not failed_job:
        fail(f"no job ever created for {fail_cron}")
    print(f"job created: {failed_job}")
    cond = ""
    for _ in range(60):
        result = remote_kubectl(
            "get", "job", failed_job, "-n", NAMESPACE,
            "-o", "jsonpath={.status.conditions[*].type}", check=False,
        )
        cond = result.stdout if result.returncode == 0 else ""
        if "Failed" in cond:
            break
        time.sleep(3)
    print(f"job conditions: {cond or 'none'}")
    if "Failed" not in cond:
        fail(f"job {failed_job} never reached a Failed condition")
    time.sleep(60)


def stage4_second_sweep(state, fail_cron, susp_cron):
    print("== eval stage 4: second sweep flags failing, only observes "
          "suspended ==")
    text = run_sweep(state, f"{state}.second")
    print(text)
    finding_line = f"finding: cronjob health kube-system/{fail_cron}"
    lines = text.splitlines()
    if finding_line not in lines:
        fail("failing cron not flagged in sweep 2")
    idx = lines.index(finding_line)
    window = "\n".join(lines[idx:idx + 3])
    if not re.search(r"stale-schedule|backoff-limit-exhausted", window):
        fail("sweep 2 finding carries neither stale-schedule nor "
             "backoff-limit-exhausted")
    susp_lines = [
        line for line in lines if "cronjob-eval-susp" in line
    ]
    if not any("observation:" in line for line in susp_lines):
        fail("suspended cron carries no observation line in sweep 2")
    if f"finding: cronjob health kube-system/{susp_cron}" in text:
        fail("suspended cron flagged as a finding")
    if "cronjobs enumerated" not in text:
        fail("completion line missing from sweep 2")


def stage5_dedup_identity(state, fail_cron):
    print("== eval stage 5: dedup identity ==")
    with open(f"{state}.second") as handle:
        text = handle.read()
    if not re.search(
        re.escape(f"kube-system/{fail_cron}") + r" reasons:", text
    ):
        fail("dedup identity line missing from sweep 2")


def stage6_snapshot_state(state, fail_cron):
    print("== eval stage 6: snapshot state exists and carries "
          "lastScheduleTime map ==")
    with open(state) as handle:
        text = handle.read()
    if '"last_schedule"' not in text:
        fail("state file carries no last_schedule map")
    if fail_cron not in text:
        fail("state file does not mention the failing cronjob")


def main() -> int:
    ts = int(time.time())
    fail_cron = f"cronjob-eval-fail-{ts}"
    susp_cron = f"cronjob-eval-susp-{ts}"
    fd, state = tempfile.mkstemp(prefix="cronjob-eval-state.", suffix=".json")
    os.close(fd)
    try:
        stage0_synthetic_cronjobs(fail_cron, susp_cron)
        stage1_parser_asserts()
        stage2_first_sweep(state, fail_cron)
        stage3_wait_for_failure(fail_cron)
        stage4_second_sweep(state, fail_cron, susp_cron)
        stage5_dedup_identity(state, fail_cron)
        stage6_snapshot_state(state, fail_cron)
    finally:
        cleanup(fail_cron, susp_cron, state)
    print(f"EVAL PASS: {fail_cron} flagged, {susp_cron} observed-only "
          "(both deleted)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
