#!/usr/bin/env python3

import argparse
import datetime
import json
import os
import re
import subprocess
import tempfile

DEFAULT_STATE_PATH = os.path.join(
    os.environ.get("HERMES_TRIAGE_STATE_DIR")
    or os.path.join(
        os.environ.get("HERMES_HOME") or os.path.expanduser("~/.hermes"),
        "triage-state",
    ),
    "auth-sweep-state.json",
)
FILING_REPO = "shikanime-labs/manifests"
FILING_ISSUE = 3628
MARKER_PATTERN = re.compile(
    r"(?-i:Unauthorized|UNAUTHORIZED)|image pull access denied"
    r"|authentication required|no basic auth credentials|x509:\s"
    r"|certificate signed by unknown authority",
    re.IGNORECASE,
)
HASH_SUFFIX = re.compile(r"^[a-z0-9]{1,10}$")


def run(command, check=True):
    result = subprocess.run(command, capture_output=True, check=check)
    stdout = result.stdout.decode("utf-8", errors="replace")
    stderr = result.stderr.decode("utf-8", errors="replace")
    if check and result.returncode != 0:
        raise RuntimeError(f"{command[0]} failed: {stderr.strip()}")
    return RunResult(result.returncode, stdout, stderr)


class RunResult:
    def __init__(self, returncode, stdout, stderr):
        self.returncode = returncode
        self.stdout = stdout
        self.stderr = stderr


def kubectl(*args, check=True):
    return run(["kubectl", *args], check=check)


def collect_restart_counts():
    payload = json.loads(kubectl("get", "pods", "-A", "-o", "json").stdout)
    counts = {}
    reasons = {}
    for pod in payload.get("items", []):
        metadata = pod.get("metadata", {})
        namespace = metadata.get("namespace", "")
        name = metadata.get("name", "")
        statuses = pod.get("status", {}).get("containerStatuses") or []
        for status in statuses:
            container = status.get("name", "")
            key = f"{namespace}/{name}/{container}"
            counts[key] = status.get("restartCount", 0)
            terminated = status.get("lastState", {}).get("terminated") or {}
            if not terminated:
                terminated = status.get("state", {}).get("terminated") or {}
            reasons[key] = terminated.get("reason", "")
    return counts, reasons


def workload_identity(container_key):
    namespace, pod, _ = container_key.split("/", 2)
    tokens = pod.split("-")
    while (
        len(tokens) > 1
        and HASH_SUFFIX.match(tokens[-1])
        and any(c.isdigit() for c in tokens[-1])
    ):
        tokens.pop()
    return f"{namespace}/{'-'.join(tokens)}"


def previous_log_marker(namespace, pod, container):
    result = kubectl(
        "logs", pod, "-n", namespace, "-c", container, "--previous", check=False
    )
    for line in result.stdout.splitlines():
        if MARKER_PATTERN.search(line):
            return line.strip()
    return None


def load_state(path):
    try:
        with open(path, encoding="utf-8") as handle:
            state = json.load(handle)
    except (OSError, json.JSONDecodeError):
        state = {}
    state.setdefault("baseline_recorded", False)
    state.setdefault("restart_counts", {})
    state.setdefault("filed_identities", [])
    return state


def save_state(path, state):
    parent = os.path.dirname(path)
    if parent:
        os.makedirs(parent, exist_ok=True)
    with open(path, "w", encoding="utf-8") as handle:
        json.dump(state, handle, indent=2, sort_keys=True)
        handle.write("\n")


def finding_body(finding, include_issue_reference):
    lines = [
        f"Workload auth failure: {finding['identity']}.",
        "",
        f"- Exit reason: {finding['exit_reason']}",
        f"- Marker: {finding['marker']}",
        f"- Detected: {finding['detected']}",
    ]
    if include_issue_reference:
        lines.append("")
        lines.append(f"Tracked for {FILING_REPO}#{FILING_ISSUE}.")
    return "\n".join(lines) + "\n"


def issue_state():
    result = run(
        [
            "gh",
            "issue",
            "view",
            str(FILING_ISSUE),
            "-R",
            FILING_REPO,
            "--json",
            "state",
            "--jq",
            ".state",
        ],
        check=False,
    )
    return result.stdout.strip() or "UNKNOWN"


def file_finding(finding):
    state = issue_state()
    include_issue_reference = state != "OPEN"
    body = finding_body(finding, include_issue_reference)
    with tempfile.NamedTemporaryFile("w", suffix=".md", delete=False) as handle:
        handle.write(body)
        body_path = handle.name
    try:
        if include_issue_reference:
            run(
                [
                    "gh",
                    "issue",
                    "create",
                    "-R",
                    FILING_REPO,
                    "-t",
                    f"Workload auth failure: {finding['identity']}",
                    "--body-file",
                    body_path,
                ]
            )
        else:
            run(
                [
                    "gh",
                    "issue",
                    "comment",
                    str(FILING_ISSUE),
                    "-R",
                    FILING_REPO,
                    "--body-file",
                    body_path,
                ]
            )
    finally:
        os.unlink(body_path)


def print_finding(finding):
    print(f"finding: workload auth failure {finding['identity']}")
    print(f"  pod: {finding['pod']} container: {finding['container']}")
    print(
        f"  exit reason: {finding['exit_reason']} restart delta: {finding['restart_delta']}"
    )
    print(f"  marker: {finding['marker']}")
    print(f"  detected: {finding['detected']}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--state", default=DEFAULT_STATE_PATH)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    now = datetime.datetime.now(datetime.UTC).isoformat(timespec="seconds")
    counts, reasons = collect_restart_counts()
    state = load_state(args.path if hasattr(args, "path") else args.state)
    previous = state["restart_counts"]
    filed = set(state["filed_identities"])
    findings = {}
    if state["baseline_recorded"]:
        for key, count in counts.items():
            delta = count - previous.get(key, 0)
            if delta <= 0:
                continue
            namespace, pod, container = key.split("/", 2)
            marker = previous_log_marker(namespace, pod, container)
            if marker is None:
                continue
            identity = workload_identity(key)
            if identity in filed or identity in findings:
                continue
            findings[identity] = {
                "identity": identity,
                "pod": pod,
                "container": container,
                "exit_reason": reasons.get(key, ""),
                "marker": marker,
                "restart_delta": delta,
                "detected": now,
            }
    if not state["baseline_recorded"]:
        print(f"baseline recorded: {len(counts)} containers, no findings")
    else:
        for finding in findings.values():
            if args.dry_run:
                print_finding(finding)
            else:
                file_finding(finding)
                print(f"filed: workload auth failure {finding['identity']}")
            filed.add(finding["identity"])
    state["baseline_recorded"] = True
    state["restart_counts"] = counts
    state["filed_identities"] = sorted(filed)
    state["last_run"] = now
    save_state(args.state, state)
    print(f"findings: {len(findings)}")


if __name__ == "__main__":
    main()
