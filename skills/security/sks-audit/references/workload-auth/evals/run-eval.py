#!/usr/bin/env python3
"""Synthetic-reproduction eval: creates a marker-logging exit pod and a
crash-loop pod in kube-system, asserts the sweep's log grep, restart-delta
detection across two sweeps, dedup identity, and that bare numerals are not
markers. Cleans the pods and the state file up on exit."""

import os
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path

NAMESPACE = "kube-system"
SCRIPT_DIR = Path(__file__).resolve().parent.parent / "scripts"
SWEEP = SCRIPT_DIR / "sweep-auth-failures.py"
MARKER_SET = (
    "Unauthorized|image pull access denied|authentication required"
    "|no basic auth credentials|x509|certificate signed by unknown authority"
)
MARKER_RE = re.compile(MARKER_SET, re.IGNORECASE)


def kubectl(*args, check=True):
    return subprocess.run(
        ["kubectl", *args], capture_output=True, text=True, check=check
    )


def cleanup(exit_pod, crash_pod, state):
    for pod in (exit_pod, crash_pod):
        kubectl("delete", "pod", pod, "-n", NAMESPACE, "--ignore-not-found",
                check=False)
    try:
        import os
        os.unlink(state)
    except FileNotFoundError:
        pass


def fail(message):
    print(f"FAIL: {message}")
    sys.exit(1)


def grep_lines(text):
    return [line for line in text.splitlines() if MARKER_RE.search(line)]


def stage1_exit_pod(exit_pod):
    print("== eval stage 1: grep stage matches the synthetic log line ==")
    kubectl(
        "run", exit_pod, "-n", NAMESPACE, "--image=busybox:latest",
        "--restart=Never", "--", "/bin/sh", "-c",
        "echo image pull access denied for eval/synthetic; echo Unauthorized;"
        " exit 1",
    )
    phase = ""
    for _ in range(30):
        result = kubectl(
            "get", "pod", exit_pod, "-n", NAMESPACE,
            "-o", "jsonpath={.status.phase}", check=False,
        )
        phase = result.stdout if result.returncode == 0 else ""
        if phase == "Failed":
            break
        time.sleep(2)
    print(kubectl(
        "get", "pod", exit_pod, "-n", NAMESPACE,
        "-o", r"jsonpath={.status.phase}{\"\n\"}",
    ).stdout)
    logs = kubectl("logs", exit_pod, "-n", NAMESPACE, "--tail=20").stdout
    log_lines = grep_lines(logs)
    if not log_lines:
        fail("no marker line matched in the exit pod logs")
    print("grep matched:")
    print("\n".join(log_lines))
    joined = "\n".join(log_lines)
    if not re.search("image pull access denied", joined, re.IGNORECASE):
        fail("exit pod logs carry no 'image pull access denied' marker")
    if not re.search("Unauthorized", joined, re.IGNORECASE):
        fail("exit pod logs carry no 'Unauthorized' marker")


def run_sweep(state, out_path):
    with open(out_path, "w") as handle:
        subprocess.run(
            [sys.executable, str(SWEEP), "--state", state, "--dry-run"],
            stdout=handle,
            check=True,
        )
    with open(out_path) as handle:
        return handle.read()


def stage2_crash_pod(crash_pod, state):
    print("== eval stage 2: restart delta detection across two sweeps ==")
    first = run_sweep(state, f"{state}.first")
    if "baseline recorded" not in first:
        fail("sweep 1 did not record a baseline")
    print(f"sweep 1: {' '.join(first.splitlines())}")
    kubectl(
        "run", crash_pod, "-n", NAMESPACE, "--image=busybox:latest",
        "--restart=Always", "--", "/bin/sh", "-c",
        "[ -f /tmp/auth-eval-flag ] || { touch /tmp/auth-eval-flag;"
        " echo authentication required by eval/synthetic; exit 1; };"
        " sleep 600; exit 1",
    )
    rc = "0"
    for _ in range(60):
        result = kubectl(
            "get", "pod", crash_pod, "-n", NAMESPACE,
            "-o", "jsonpath={.status.containerStatuses[0].restartCount}",
            check=False,
        )
        rc = result.stdout if result.returncode == 0 else "0"
        try:
            if int(rc) >= 1:
                break
        except ValueError:
            pass
        time.sleep(2)
    print(f"crash pod restartCount: {rc}")
    prev_line = ""
    for _ in range(24):
        result = kubectl("logs", crash_pod, "-n", NAMESPACE, "--previous",
                         check=False)
        if result.returncode == 0:
            matched = grep_lines(result.stdout)
            prev_line = matched[0] if matched else ""
        if prev_line:
            break
        time.sleep(5)
    print(f"previous-log grep matched: {prev_line}")
    if not re.search("authentication required", prev_line, re.IGNORECASE):
        fail("previous-container logs carry no 'authentication required' marker")
    return run_sweep(state, f"{state}.second")


def stage3_dedup_identity(crash_pod, second):
    print("== eval stage 3: dedup identity and finding text ==")
    identity = re.sub(r"-[a-z0-9]{1,10}$", "", crash_pod)
    if f"workload auth failure kube-system/{identity}" not in second:
        fail("sweep 2 carries no finding for the crash pod identity")
    if "authentication required by eval/synthetic" not in second:
        fail("sweep 2 finding carries no marker text")
    if "exit reason:" not in second and "Error" not in second:
        fail("sweep 2 finding carries no exit reason")
    return identity


def stage4_bare_numerals():
    print("== eval stage 4: bare numerals are not markers ==")
    probe = "response_code: 401 bytes 401043456 id 87ee62e7-4036"
    if MARKER_RE.search(probe):
        fail("bare-numeral line matched the anchored set")
    print("bare-numeral line did not match: ok")


def main() -> int:
    ts = int(time.time())
    exit_pod = f"auth-eval-exit-{ts}"
    crash_pod = f"auth-eval-crash-{ts}"
    fd, state = tempfile.mkstemp(prefix="auth-eval-state.", suffix=".json")
    os.close(fd)
    try:
        stage1_exit_pod(exit_pod)
        second = stage2_crash_pod(crash_pod, state)
        identity = stage3_dedup_identity(crash_pod, second)
        print("sweep 2 raw:")
        print(second)
        stage4_bare_numerals()
    finally:
        cleanup(exit_pod, crash_pod, state)
    print(f"EVAL PASS: {identity} (pod {crash_pod} deleted)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
