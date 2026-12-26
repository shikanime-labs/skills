#!/usr/bin/env python3

import argparse
import datetime
import itertools
import json
import os
import subprocess
import tempfile

DEFAULT_STATE_PATH = os.path.join(
    os.environ.get("HERMES_TRIAGE_STATE_DIR")
    or os.path.join(
        os.environ.get("HERMES_HOME") or os.path.expanduser("~/.hermes"),
        "triage-state",
    ),
    "cronjob-sweep-state.json",
)
FILING_REPO = "shikanime-labs/manifests"
FILING_ISSUE = 3410
SCAN_BACK_DAYS = 62
SCAN_FORWARD_DAYS = 31
RECENT_WINDOW = datetime.timedelta(hours=24)


class Cron:
    def __init__(self, minute, hour, dom, month, dow):
        self.minute = minute
        self.hour = hour
        self.dom = dom
        self.month = month
        self.dow = dow
        self.dom_wild = dom == list(range(1, 32))
        self.dow_wild = dow == list(range(7))


def parse_field(field, lo, hi):
    values = set()
    for part in field.split(","):
        step = 1
        base = part
        if "/" in part:
            base, _, step_text = part.partition("/")
            if not step_text.isdigit() or int(step_text) == 0:
                return None
            step = int(step_text)
        if base == "*":
            start, end = lo, hi
        elif "-" in base:
            left, _, right = base.partition("-")
            if not (left.isdigit() and right.isdigit()):
                return None
            start, end = int(left), int(right)
        else:
            if not base.isdigit():
                return None
            start = int(base)
            end = hi if step != 1 else start
        if start < lo or end > hi or start > end:
            return None
        values.update(range(start, end + 1, step))
    return sorted(values)


def parse_schedule(schedule):
    fields = schedule.split()
    if len(fields) != 5:
        return None
    minute = parse_field(fields[0], 0, 59)
    hour = parse_field(fields[1], 0, 23)
    dom = parse_field(fields[2], 1, 31)
    month = parse_field(fields[3], 1, 12)
    dow = parse_field(fields[4], 0, 7)
    if None in (minute, hour, dom, month, dow):
        return None
    normalized = {0 if d == 7 else d for d in dow}
    dow = sorted(normalized)
    return Cron(minute, hour, dom, month, dow)


def day_matches(cron, day):
    if day.month not in cron.month:
        return False
    dom_ok = day.day in cron.dom
    dow_ok = (day.weekday() + 1) % 7 in cron.dow
    if not cron.dom_wild and not cron.dow_wild:
        return dom_ok or dow_ok
    return dom_ok and dow_ok


def match_datetimes(cron, start, end):
    out = []
    day = (start - datetime.timedelta(days=1)).date()
    last_day = (end + datetime.timedelta(days=1)).date()
    while day <= last_day:
        if day_matches(cron, day):
            for hour in cron.hour:
                for minute in cron.minute:
                    stamp = datetime.datetime.combine(
                        day,
                        datetime.time(hour, minute),
                        tzinfo=datetime.UTC,
                    )
                    if start <= stamp <= end:
                        out.append(stamp)
        day += datetime.timedelta(days=1)
    return sorted(out)


def parse_ts(text):
    if not text:
        return None
    try:
        return datetime.datetime.fromisoformat(text)
    except ValueError:
        return None


def fmt_delta(delta):
    total = int(delta.total_seconds())
    if total % 60 == 0 and total < 3600:
        return f"{total // 60}m"
    if total % 3600 == 0 and total < 86400:
        return f"{total // 3600}h"
    if total % 86400 == 0:
        return f"{total // 86400}d"
    return f"{total // 60}m"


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


def load_json(path):
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)


def collect_live():
    cronjobs = json.loads(kubectl("get", "cronjobs", "-A", "-o", "json").stdout)
    jobs = json.loads(kubectl("get", "jobs", "-A", "-o", "json").stdout)
    missed = run(
        [
            "kubectl",
            "get",
            "events",
            "-A",
            "--field-selector",
            "reason=TooManyMissedTimes",
            "-o",
            "json",
        ],
        check=False,
    )
    events = json.loads(missed.stdout) if missed.returncode == 0 else {"items": []}
    return cronjobs, jobs, events


def dedup_jobs(jobs_payload):
    deduped = []
    seen = set()
    for job in jobs_payload.get("items", []):
        meta = job.get("metadata", {})
        key = (meta.get("namespace", ""), meta.get("name", ""))
        if key in seen:
            continue
        seen.add(key)
        deduped.append(job)
    return {"items": deduped}


def owner_names(meta, kind):
    names = []
    for ref in meta.get("ownerReferences", []) or []:
        if ref.get("kind") == kind:
            names.append(ref.get("name", ""))
    return names


def group_jobs(jobs_payload):
    grouped = {}
    for job in jobs_payload.get("items", []):
        meta = job.get("metadata", {})
        key = (meta.get("namespace", ""), meta.get("name", ""))
        grouped[key] = job
    return grouped


def cronjob_owner_map(jobs_payload):
    owned = {}
    for job in jobs_payload.get("items", []):
        meta = job.get("metadata", {})
        namespace = meta.get("namespace", "")
        for owner in owner_names(meta, "CronJob"):
            owned.setdefault((namespace, owner), []).append(job)
    return owned


def job_conditions(job):
    conditions = {}
    for condition in job.get("status", {}).get("conditions", []) or []:
        if condition.get("status") == "True":
            conditions[condition.get("type", "")] = condition.get("reason", "")
    return conditions


def missed_event_line(events_payload, namespace, name, now):
    for event in events_payload.get("items", []):
        target = event.get("involvedObject", {}) or {}
        if (
            target.get("kind") == "CronJob"
            and target.get("namespace") == namespace
            and target.get("name") == name
        ):
            stamp = parse_ts(event.get("lastTimestamp") or event.get("eventTime"))
            if stamp and now - stamp <= RECENT_WINDOW:
                count = event.get("count", "?")
                return f"TooManyMissedTimes warning event (count {count})"
    return None


def schedule_report(cronjob, now, window_start):
    spec = cronjob.get("spec", {})
    status = cronjob.get("status", {})
    schedule = spec.get("schedule", "")
    report = {
        "schedule": schedule,
        "suspend": bool(spec.get("suspend", False)),
        "parseable": False,
    }
    cron = parse_schedule(schedule)
    if cron is None:
        report["note"] = "schedule unparseable by the conservative parser"
        return report
    report["parseable"] = True
    last = parse_ts(status.get("lastScheduleTime"))
    matches = match_datetimes(cron, window_start, now + datetime.timedelta(days=2))
    if len(matches) >= 2:
        report["period"] = min(
            (b - a for a, b in itertools.pairwise(matches)), default=None
        )
    due = None
    if last is not None:
        for stamp in matches:
            if stamp > last:
                due = stamp
                break
    report["last"] = last
    report["due"] = due
    return report


def evaluate_cronjob(cronjob, jobs_by_owner, jobs_by_name, events_payload, now):
    meta = cronjob.get("metadata", {})
    namespace = meta.get("namespace", "")
    name = meta.get("name", "")
    identity = f"{namespace}/{name}"
    status = cronjob.get("status", {})
    window_start = now - datetime.timedelta(days=SCAN_BACK_DAYS)
    report = schedule_report(cronjob, now, window_start)
    reasons = []
    details = []
    observations = []
    created = parse_ts(meta.get("creationTimestamp")) or now
    period = report.get("period")

    if report["suspend"]:
        if report["schedule"]:
            observations.append(
                f"parked suspension (schedule {report['schedule']} preserved)"
            )
        else:
            observations.append("parked suspension (no schedule)")
    elif not report["parseable"]:
        observations.append(
            f"unparseable schedule '{report['schedule']}' skipped for time checks"
        )
    else:
        last = report.get("last")
        due = report.get("due")
        if last is None:
            if now - created > (period or datetime.timedelta(days=1)):
                observations.append(
                    "never scheduled since creation despite active schedule"
                )
        elif due is None:
            observations.append("next due slot outside the scan window")
        elif due < now and now - due > (period or datetime.timedelta(0)):
            reasons.append("stale-schedule")
            details.append(
                f"lastScheduleTime {last.isoformat()} due {due.isoformat()}"
                f" ({fmt_delta(now - due)} overdue, period"
                f" {fmt_delta(period) if period else '?'})"
            )

    for ref in status.get("active", []) or []:
        active_name = ref.get("name", "")
        job = jobs_by_name.get((namespace, active_name))
        if job is None:
            reasons.append("wedged-active-job")
            details.append(f"active ref {active_name} matches no Job")
            continue
        conditions = job_conditions(job)
        wedged = "SuccessCriteriaMet" in conditions or "Complete" in conditions
        job_created = parse_ts(job.get("metadata", {}).get("creationTimestamp"))
        age = now - job_created if job_created else None
        limit_ok = period is not None and age is not None and age > 2 * period
        if wedged or limit_ok:
            reasons.append("wedged-active-job")
            label = "complete while still listed active" if wedged else "over age limit"
            details.append(
                f"active job {active_name} {label}: age"
                f" {fmt_delta(age) if age else '?'} conditions"
                f" {sorted(conditions) or 'none'}"
            )

    exhausted = []
    for job in jobs_by_owner.get((namespace, name), []):
        meta_job = job.get("metadata", {})
        created_job = parse_ts(meta_job.get("creationTimestamp"))
        if not created_job or now - created_job > RECENT_WINDOW:
            continue
        conditions = job_conditions(job)
        if conditions.get("Failed") == "BackoffLimitExceeded":
            exhausted.append(meta_job.get("name", ""))
    if exhausted:
        reasons.append("backoff-limit-exhausted")
        details.append(f"recent jobs exhausted backoffLimit: {sorted(exhausted)}")

    event_line = missed_event_line(events_payload, namespace, name, now)
    if event_line:
        reasons.append("too-many-missed-times")
        details.append(event_line)

    owners = owner_names(meta, "RecurringJob") or owner_names(meta, "CronJob")
    finding = {
        "identity": identity,
        "reasons": sorted(set(reasons)),
        "details": details,
        "observations": observations,
        "schedule": report["schedule"],
        "suspend": report["suspend"],
        "last_schedule_time": status.get("lastScheduleTime"),
        "owner": "/".join(owners),
        "created": meta.get("creationTimestamp"),
    }
    if not reasons:
        finding.pop("details")
    return finding


def finding_body(finding, include_issue_reference):
    lines = [f"CronJob health finding: {finding['identity']}.", ""]
    lines.append(f"- Reasons: {', '.join(finding['reasons'])}")
    lines.append(f"- Schedule: {finding['schedule']}")
    lines.append(f"- Last schedule time: {finding['last_schedule_time'] or 'never'}")
    if finding["owner"]:
        lines.append(f"- Owner: {finding['owner']}")
    for detail in finding.get("details", []):
        lines.append(f"- {detail}")
    lines.append(f"- Detected: {finding['detected']}")
    lines.append("")
    lines.append("Tracked on the CronJob health surface for shikanime-labs.")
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
                    f"CronJob health finding: {finding['identity']}",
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
    state.setdefault("last_schedule", {})
    state.setdefault("filed_identities", [])
    return state


def save_state(path, state):
    parent = os.path.dirname(path)
    if parent:
        os.makedirs(parent, exist_ok=True)
    with open(path, "w", encoding="utf-8") as handle:
        json.dump(state, handle, indent=2, sort_keys=True)
        handle.write("\n")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--state", default=DEFAULT_STATE_PATH)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--cronjobs-json")
    parser.add_argument("--jobs-json")
    args = parser.parse_args()
    now = datetime.datetime.now(datetime.UTC)
    if args.cronjobs_json:
        cronjobs = load_json(args.cronjobs_json)
        jobs_payload = load_json(args.jobs_json) if args.jobs_json else {"items": []}
        jobs = dedup_jobs(jobs_payload)
        events = {"items": []}
    else:
        cronjobs, jobs, events = collect_live()
    items = cronjobs.get("items", [])
    jobs_by_name = group_jobs(jobs)
    jobs_by_owner = cronjob_owner_map(jobs)
    state = load_state(args.state)
    filed = set(state["filed_identities"])
    findings = []
    observations = 0
    for cronjob in items:
        finding = evaluate_cronjob(cronjob, jobs_by_owner, jobs_by_name, events, now)
        if finding["observations"]:
            observations += 1
            for line in finding["observations"]:
                print(f"observation: {line} — {finding['identity']}")
        if finding["reasons"]:
            findings.append(finding)

    findings.sort(key=lambda finding: finding["identity"])
    print(f"sweep: {len(items)} cronjobs enumerated, {len(findings)} flagged")
    for finding in findings:
        print(
            f"finding: cronjob health {finding['identity']}"
            f" reasons: {', '.join(finding['reasons'])}"
        )
        print(f"  schedule: {finding['schedule']} owner: {finding['owner'] or 'none'}")
        for detail in finding.get("details", []):
            print(f"  {detail}")
        if finding["identity"] in filed:
            print(f"  known: already filed for {finding['identity']}")
        elif args.dry_run:
            print("  dry-run: not filed")
        else:
            finding["detected"] = now.isoformat(timespec="seconds")
            file_finding(finding)
            filed.add(finding["identity"])
            print(f"  filed: comment on {FILING_REPO}#{FILING_ISSUE}")
    state["filed_identities"] = sorted(filed)
    state["last_schedule"] = {
        f"{item.get('metadata', {}).get('namespace', '')}"
        f"/{item.get('metadata', {}).get('name', '')}": item.get("status", {}).get(
            "lastScheduleTime"
        )
        for item in items
    }
    state["last_run"] = now.isoformat(timespec="seconds")
    save_state(args.state, state)
    print(
        f"completion check: enumerated {len(items)} of {len(items)} cronjobs,"
        f" findings {len(findings)}, observations {observations}"
    )


if __name__ == "__main__":
    main()
