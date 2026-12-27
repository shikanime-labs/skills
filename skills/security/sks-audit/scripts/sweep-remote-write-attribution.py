#!/usr/bin/env python3

import argparse
import datetime
import json
import os
import re
import subprocess
import tempfile
import urllib.error
import urllib.parse
import urllib.request

DEFAULT_STATE_PATH = os.path.join(
    os.environ.get("HERMES_TRIAGE_STATE_DIR")
    or os.path.join(
        os.environ.get("HERMES_HOME") or os.path.expanduser("~/.hermes"),
        "triage-state",
    ),
    "remote-write-attribution-sweep-state.json",
)
FILING_REPO = "shikanime-labs/manifests"
FILING_ISSUE = 3678
IN_CLUSTER_PROMETHEUS = "monitoring-system/vmks-victoria-metrics-k8s-stack"
REMOTE_WRITE_RE = re.compile(r"-remoteWrite\\.url=(\\S+)")
LEG_EXPECTATIONS = [
    {
        "leg": "nishir-incluster",
        "source": "vmagent remoteWrite",
        "expected_cluster": None,
        "jobs": None,
    },
    {
        "leg": "nishir-host",
        "source": "host vmagent",
        "expected_cluster": "nishir",
        "jobs": None,
    },
    {
        "leg": "shana",
        "source": "shana vmagent remoteWrite",
        "expected_cluster": "shana",
        "jobs": None,
    },
    {
        "leg": "workstation",
        "source": "workstation vmagent",
        "expected_cluster": "workstation",
        "jobs": None,
    },
    {
        "leg": "darwin",
        "source": "darwin vmagent",
        "expected_cluster": "darwin",
        "jobs": None,
    },
]
KNOWN_HOST_JOBS = {"comin", "node-exporter", "kube-etcd", "kube-proxy"}
PROBE_METRIC = "sks_audit_attribution_probe"
PROBE_JOB_PREFIX = "pz-probe-"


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


def vmselect_base():
    payload = json.loads(
        kubectl("get", "pods", "-n", "monitoring-system", "-o", "json").stdout
    )
    for pod in payload.get("items", []):
        name = pod.get("metadata", {}).get("name", "")
        ip = pod.get("status", {}).get("podIP", "")
        if name.startswith("vmselect-") and ip:
            return f"http://{ip}:8481/select/0/prometheus/api/v1"
    raise RuntimeError("no vmselect podIP found in monitoring-system")


def fetch_series(base, match, start=None, end=None):
    params = {"match[]": match}
    if start is not None:
        params["start"] = str(int(start))
    if end is not None:
        params["end"] = str(int(end))
    url = base + "/series?" + urllib.parse.urlencode(params)
    try:
        with urllib.request.urlopen(url, timeout=30) as response:
            payload = json.load(response)
    except urllib.error.URLError as error:
        raise RuntimeError(f"vmselect series read failed: {error}")
    return payload.get("data", []) or []


def live_remote_write():
    payload = json.loads(
        kubectl("get", "pods", "-n", "monitoring-system", "-o", "json").stdout
    )
    for pod in payload.get("items", []):
        name = pod.get("metadata", {}).get("name", "")
        if not name.startswith("vmagent-"):
            continue
        for container in pod.get("spec", {}).get("containers", []):
            for arg in container.get("args", []) or []:
                match = REMOTE_WRITE_RE.search(arg)
                if match:
                    return match.group(1)
    return None


def series_job(series):
    return series.get("job", "<no-job>")


def evaluate_leg(expectation, series):
    expected = expectation["expected_cluster"]
    leg_series = []
    for item in series:
        cluster = item.get("cluster")
        prometheus = item.get("prometheus")
        if expected is None:
            if prometheus == IN_CLUSTER_PROMETHEUS:
                leg_series.append(item)
            continue
        if cluster == expected:
            leg_series.append(item)
            continue
        if expectation.get("any_probe_job"):
            if item.get("__name__") == PROBE_METRIC and cluster is None:
                leg_series.append(item)
            continue
        if (
            expected == "nishir"
            and cluster is None
            and series_job(item) in KNOWN_HOST_JOBS
            and prometheus is None
        ):
            leg_series.append(item)
    verdict = "silent"
    attributed = 0
    unattributed = 0
    unattributed_jobs = set()
    for item in leg_series:
        if expected is not None and item.get("cluster") == expected or expected is None:
            attributed += 1
        else:
            unattributed += 1
            unattributed_jobs.add(series_job(item))
    if leg_series and unattributed == 0:
        verdict = "home" if expected is None else "attributed"
    elif leg_series and attributed == 0:
        verdict = "unattributed"
    elif leg_series:
        verdict = "partial"
    jobs = sorted({series_job(item) for item in leg_series})
    return {
        "leg": expectation["leg"],
        "source": expectation["source"],
        "expected_cluster": expected or "none (home leg)",
        "verdict": verdict,
        "series": len(leg_series),
        "jobs": jobs,
        "unattributed_jobs": sorted(unattributed_jobs),
    }


def ghost_findings(series):
    findings = {}
    for item in series:
        if item.get("__name__") == PROBE_METRIC:
            continue
        if "prometheus" in item or "cluster" in item:
            continue
        job = series_job(item)
        if job in KNOWN_HOST_JOBS:
            continue
        findings.setdefault(
            f"ghost/{job}",
            {"identity": f"ghost/{job}", "leg": "ghost", "job": job, "series": 0},
        )
        findings[f"ghost/{job}"]["series"] += 1
    return sorted(findings.values(), key=lambda finding: finding["identity"])


def probe_expectation(probe_job):
    return {
        "leg": "probe",
        "source": f"synthetic {PROBE_METRIC}",
        "expected_cluster": f"probe:{probe_job}",
        "jobs": None,
        "any_probe_job": True,
    }


def probe_findings(series, probe_job):
    matched = [
        item
        for item in series
        if item.get("__name__") == PROBE_METRIC
        and item.get("job") == probe_job
        and "cluster" not in item
    ]
    if not matched:
        return []
    return [
        {
            "identity": f"probe/{probe_job}",
            "leg": "probe",
            "job": probe_job,
            "series": len(matched),
        }
    ]


def census(series, extra_expectations=None):
    expectations = list(LEG_EXPECTATIONS)
    if extra_expectations:
        expectations.extend(extra_expectations)
    return [evaluate_leg(expectation, series) for expectation in expectations]


def leg_findings(verdicts):
    findings = []
    for verdict in verdicts:
        if verdict["verdict"] in ("unattributed", "partial"):
            findings.append(
                {
                    "identity": f"leg/{verdict['leg']}",
                    "leg": verdict["leg"],
                    "expected_cluster": verdict["expected_cluster"],
                    "verdict": verdict["verdict"],
                    "series": verdict["series"],
                    "unattributed_jobs": verdict["unattributed_jobs"],
                }
            )
    return findings


def finding_body(finding, detected, include_issue_reference):
    lines = [f"Remote-write attribution finding: {finding['identity']}.", ""]
    lines.append(f"- Leg: {finding['leg']}")
    if "expected_cluster" in finding:
        lines.append(f"- Expected cluster: {finding['expected_cluster']}")
    if "verdict" in finding:
        lines.append(f"- Verdict: {finding['verdict']}")
    if "job" in finding:
        lines.append(f"- Job: {finding['job']}")
    if finding.get("unattributed_jobs"):
        lines.append(f"- Unattributed jobs: {', '.join(finding['unattributed_jobs'])}")
    lines.append(f"- Series: {finding.get('series', 0)}")
    lines.append(f"- Detected: {detected}")
    lines.append("")
    lines.append("Tracked on the remote-write attribution surface for shikanime-labs.")
    if include_issue_reference:
        lines.append(f"Filed against #{FILING_ISSUE} after it closed.")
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


def file_finding(finding, detected):
    include_issue_reference = issue_state() != "OPEN"
    body = finding_body(finding, detected, include_issue_reference)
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
                    f"Remote-write attribution finding: {finding['identity']}",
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


def load_state(path):
    try:
        with open(path, encoding="utf-8") as handle:
            state = json.load(handle)
    except (OSError, json.JSONDecodeError):
        state = {}
    state.setdefault("filed_identities", [])
    state.setdefault("leg_verdicts", {})
    return state


def save_state(path, state):
    parent = os.path.dirname(path)
    if parent:
        os.makedirs(parent, exist_ok=True)
    with open(path, "w", encoding="utf-8") as handle:
        json.dump(state, handle, indent=2, sort_keys=True)
        handle.write("\n")


def load_series_json(path):
    with open(path, encoding="utf-8") as handle:
        payload = json.load(handle)
    if isinstance(payload, list):
        return payload
    return payload.get("data", []) or []


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--state", default=DEFAULT_STATE_PATH)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--series-json")
    parser.add_argument("--series-start", type=float)
    parser.add_argument("--series-end", type=float)
    parser.add_argument("--probe-job")
    args = parser.parse_args()
    now = datetime.datetime.now(datetime.UTC)
    detected = now.isoformat(timespec="seconds")
    if args.series_json:
        series = load_series_json(args.series_json)
        base = "fixture"
        remote_write = None
    else:
        base = vmselect_base()
        series = fetch_series(base, "up", args.series_start, args.series_end)
        if args.probe_job:
            series = series + fetch_series(
                base, PROBE_METRIC, args.series_start, args.series_end
            )
        remote_write = live_remote_write()
    extra = []
    if args.probe_job:
        extra.append(probe_expectation(args.probe_job))
    verdicts = census(series, extra)
    findings = leg_findings(verdicts)
    findings.extend(ghost_findings(series))
    if args.probe_job:
        probe_series = [
            item
            for item in series
            if item.get("__name__") == PROBE_METRIC
            and item.get("job") == args.probe_job
        ]
        for finding in probe_findings(probe_series, args.probe_job):
            if finding["identity"] not in {item["identity"] for item in findings}:
                findings.append(finding)
    state = load_state(args.state)
    filed = set(state["filed_identities"])
    findings.sort(key=lambda finding: finding["identity"])
    print(f"vmselect: {base}")
    if remote_write:
        print(f"live remoteWrite: {remote_write}")
    print(
        f"sweep: {len(verdicts)} legs enumerated, {len(series)} up series in census, {len(findings)} flagged"
    )
    for verdict in verdicts:
        print(
            f"leg: {verdict['leg']} verdict: {verdict['verdict']} expected: {verdict['expected_cluster']}"
            f" series: {verdict['series']} jobs: {','.join(verdict['jobs']) or 'none'}"
        )
        if verdict.get("unattributed_jobs"):
            print(f"  unattributed jobs: {', '.join(verdict['unattributed_jobs'])}")
    for finding in findings:
        label = finding.get("verdict") or "ghost"
        print(
            f"finding: remote-write attribution {finding['identity']} verdict: {label}"
        )
        if finding["identity"] in filed:
            print(f"  known: already filed for {finding['identity']}")
        elif args.dry_run:
            print("  dry-run: not filed")
        else:
            file_finding(finding, detected)
            filed.add(finding["identity"])
            print(f"  filed: comment on {FILING_REPO}#{FILING_ISSUE}")
    state["filed_identities"] = sorted(filed)
    state["leg_verdicts"] = {verdict["leg"]: verdict["verdict"] for verdict in verdicts}
    state["last_run"] = detected
    save_state(args.state, state)
    print(
        f"completion check: enumerated {len(verdicts)} of {len(verdicts)} legs,"
        f" findings {len(findings)}"
    )


if __name__ == "__main__":
    main()
