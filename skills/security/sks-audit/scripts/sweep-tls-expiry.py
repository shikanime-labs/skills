#!/usr/bin/env python3

import argparse
import datetime
import json
import os
import re
import socket
import ssl
import subprocess
import tempfile

DEFAULT_STATE_PATH = os.path.join(
    os.environ.get("HERMES_TRIAGE_STATE_DIR")
    or os.path.join(
        os.environ.get("HERMES_HOME") or os.path.expanduser("~/.hermes"),
        "triage-state",
    ),
    "tls-expiry-sweep-state.json",
)
FILING_REPO = "shikanime-labs/manifests"
FILING_ISSUE = 3329
MIN_WINDOW = datetime.timedelta(days=30)
RENEW_BEFORE_FACTOR = 3
OUT_OF_SCOPE_SUFFIXES = (".taila659a.ts.net",)
DURATION_RE = re.compile(r"([\d.]+)(ns|us|µs|ms|s|m|h)")
MULTIPLIERS = {
    "s": 1,
    "m": 60,
    "h": 3600,
    "ms": 1e-3,
    "us": 1e-6,
    "µs": 1e-6,
    "ns": 1e-9,
}


def parse_duration(text):
    if not text:
        return None
    total = 0.0
    matched = False
    for number, unit in DURATION_RE.findall(text):
        matched = True
        total += float(number) * MULTIPLIERS[unit]
    if not matched:
        return None
    return datetime.timedelta(seconds=total)


def parse_ts(text):
    if not text:
        return None
    try:
        return datetime.datetime.fromisoformat(text)
    except ValueError:
        return None


def fmt_delta(delta):
    total = int(delta.total_seconds())
    if total < 0:
        return f"{total // 60}m"
    if total < 3600:
        return f"{total // 60}m"
    if total < 86400:
        return f"{total // 3600}h"
    return f"{total // 86400}d"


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
    certificates = json.loads(
        kubectl("get", "certificates.cert-manager.io", "-A", "-o", "json").stdout
    )
    httproutes = json.loads(
        kubectl(
            "get", "httproutes.gateway.networking.k8s.io", "-A", "-o", "json"
        ).stdout
    )
    return certificates, httproutes


def ready_condition(certificate):
    for condition in certificate.get("status", {}).get("conditions", []) or []:
        if condition.get("type") == "Ready":
            return condition
    return {}


def expiry_window(certificate):
    renew_before = parse_duration(certificate.get("spec", {}).get("renewBefore"))
    if renew_before is None:
        return MIN_WINDOW
    return max(MIN_WINDOW, RENEW_BEFORE_FACTOR * renew_before)


def evaluate_certificate(certificate, now):
    meta = certificate.get("metadata", {})
    spec = certificate.get("spec", {})
    status = certificate.get("status", {})
    namespace = meta.get("namespace", "")
    name = meta.get("name", "")
    not_after = parse_ts(status.get("notAfter"))
    ready = ready_condition(certificate)
    reasons = []
    details = []
    if ready.get("status") != "True":
        reasons.append("not-ready")
        details.append(
            f"Ready={ready.get('status', 'missing')} reason={ready.get('reason', '?')}"
        )
    window = expiry_window(certificate)
    if not_after is not None and not_after - now < window:
        reasons.append("expiry-window")
        details.append(
            f"notAfter {status.get('notAfter')} ({fmt_delta(not_after - now)} out, window {fmt_delta(window)})"
        )
    return {
        "identity": f"{namespace}/{name}",
        "namespace": namespace,
        "name": name,
        "not_after": status.get("notAfter"),
        "ready": ready.get("status"),
        "secret_name": spec.get("secretName", ""),
        "dns_names": spec.get("dnsNames", []) or [],
        "reasons": sorted(set(reasons)),
        "details": details,
    }


def declared_hostnames(httproutes):
    hostnames = set()
    for route in httproutes.get("items", []) or []:
        for host in route.get("spec", {}).get("hostnames", []) or []:
            if host:
                hostnames.add(host)
    return sorted(hostnames)


def in_scope(hostname):
    return not hostname.endswith(OUT_OF_SCOPE_SUFFIXES)


def probe_leaf(hostname, timeout=8):
    context = ssl._create_unverified_context()
    with (
        socket.create_connection((hostname, 443), timeout=timeout) as sock,
        context.wrap_socket(sock, server_hostname=hostname) as tls_sock,
    ):
        der = tls_sock.getpeercert(binary_form=True)
    if not der:
        raise RuntimeError("no peer certificate")
    fd, path = tempfile.mkstemp(suffix=".pem")
    try:
        os.write(fd, ssl.DER_cert_to_PEM_cert(der).encode())
        os.close(fd)
        decoded = ssl._ssl._test_decode_cert(path)
    finally:
        os.unlink(path)
    ends = datetime.datetime.strptime(decoded["notAfter"], "%b %d %H:%M:%S %Y %Z")
    ends = ends.replace(tzinfo=datetime.UTC)
    san = [value for kind, value in decoded.get("subjectAltName", ()) if kind == "DNS"]
    return {
        "hostname": hostname,
        "not_after": ends.isoformat(timespec="seconds"),
        "sans": san,
    }


def certs_by_dns(certificates):
    mapped = {}
    for certificate in certificates.get("items", []) or []:
        dns_names = certificate.get("spec", {}).get("dnsNames", []) or []
        for dns_name in dns_names:
            mapped.setdefault(dns_name, []).append(certificate)
    return mapped


def served_findings(hostname, leaf, owned_certificates):
    findings = []
    for certificate in owned_certificates:
        identity = f"{certificate.get('metadata', {}).get('namespace', '')}/{certificate.get('metadata', {}).get('name', '')}"
        cr_not_after = certificate.get("status", {}).get("notAfter", "")
        if str(leaf["not_after"]).replace("+00:00", "Z") != cr_not_after:
            findings.append(
                {
                    "identity": f"{hostname}:{identity}",
                    "hostname": hostname,
                    "certificate_identity": identity,
                    "served_not_after": leaf["not_after"],
                    "cr_not_after": cr_not_after,
                    "reasons": ["served-mismatch"],
                    "details": [
                        f"served notAfter {leaf['not_after']} != Certificate notAfter {cr_not_after}"
                    ],
                }
            )
    return findings


def finding_body(finding, detected, include_issue_reference):
    lines = [f"TLS cert expiry finding: {finding['identity']}.", ""]
    lines.append(f"- Reasons: {', '.join(finding['reasons'])}")
    if finding.get("not_after"):
        lines.append(f"- notAfter: {finding['not_after']}")
    if finding.get("ready"):
        lines.append(f"- Ready: {finding['ready']}")
    if finding.get("secret_name"):
        lines.append(f"- Secret: {finding['secret_name']}")
    if finding.get("hostname"):
        lines.append(f"- Hostname: {finding['hostname']}")
    if finding.get("certificate_identity"):
        lines.append(f"- Certificate: {finding['certificate_identity']}")
    for detail in finding.get("details", []):
        lines.append(f"- {detail}")
    lines.append(f"- Detected: {detected}")
    lines.append("")
    lines.append("Tracked on the TLS cert expiry surface for shikanime-labs.")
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
                    f"TLS cert expiry finding: {finding['identity']}",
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
    state.setdefault("not_after", {})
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
    parser.add_argument("--certificates-json")
    parser.add_argument("--httproutes-json")
    parser.add_argument("--skip-probes", action="store_true")
    args = parser.parse_args()
    now = datetime.datetime.now(datetime.UTC)
    detected = now.isoformat(timespec="seconds")
    if args.certificates_json:
        certificates = load_json(args.certificates_json)
        httproutes = (
            load_json(args.httproutes_json) if args.httproutes_json else {"items": []}
        )
    else:
        certificates, httproutes = collect_live()
    items = certificates.get("items", []) or []
    evaluations = [evaluate_certificate(item, now) for item in items]
    findings = [item for item in evaluations if item["reasons"]]
    for evaluation in evaluations:
        print(
            f"certificate: {evaluation['identity']} notAfter: {evaluation['not_after'] or 'none'} ready: {evaluation['ready'] or '?'}"
        )
    hostnames = declared_hostnames(httproutes)
    probed = 0
    unavailable = 0
    out_of_scope_count = 0
    if not args.skip_probes:
        owned = certs_by_dns(certificates)
        for hostname in hostnames:
            if not in_scope(hostname):
                out_of_scope_count += 1
                print(f"hostname: {hostname} out-of-scope (ts.net)")
                continue
            try:
                leaf = probe_leaf(hostname)
            except (OSError, ssl.SSLError, RuntimeError, ValueError) as error:
                unavailable += 1
                print(
                    f"hostname: {hostname} served: unavailable ({type(error).__name__})"
                )
                continue
            probed += 1
            print(f"hostname: {hostname} served notAfter: {leaf['not_after']}")
            findings.extend(served_findings(hostname, leaf, owned.get(hostname, [])))
    state = load_state(args.state)
    filed = set(state["filed_identities"])
    findings.sort(key=lambda finding: finding["identity"])
    print(
        f"sweep: {len(items)} certificates enumerated, {len(hostnames)} hostnames declared, {probed} probed, {unavailable} unavailable, {out_of_scope_count} out of scope, {len(findings)} flagged"
    )
    for finding in findings:
        print(
            f"finding: tls expiry {finding['identity']} reasons: {', '.join(finding['reasons'])}"
        )
        for detail in finding.get("details", []):
            print(f"  {detail}")
        if finding["identity"] in filed:
            print(f"  known: already filed for {finding['identity']}")
        elif args.dry_run:
            print("  dry-run: not filed")
        else:
            file_finding(finding, detected)
            filed.add(finding["identity"])
            print(f"  filed: comment on {FILING_REPO}#{FILING_ISSUE}")
    state["filed_identities"] = sorted(filed)
    state["not_after"] = {item["identity"]: item["not_after"] for item in evaluations}
    state["last_run"] = detected
    save_state(args.state, state)
    print(
        f"completion check: enumerated {len(items)} of {len(items)} certificates, {probed} of {len(hostnames)} hostnames probed, findings {len(findings)}"
    )


if __name__ == "__main__":
    main()
