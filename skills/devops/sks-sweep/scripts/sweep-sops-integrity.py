#!/usr/bin/env python3

import argparse
import datetime
import json
import os
import re
import subprocess
import sys
import tempfile

DEFAULT_STATE_PATH = os.path.join(
    os.environ.get("HERMES_TRIAGE_STATE_DIR")
    or os.path.expanduser("~/.hermes/triage-state"),
    "sops-integrity-sweep-state.json",
)
DEFAULT_REPOS = [
    "shikanime-labs/manifests",
    "shikanime-labs/machines",
    "shikanime-labs/skills",
]
FILING_ISSUE_REPO = "shikanime-labs/manifests"
FILING_ISSUE = 3450

KEY_RE = re.compile(
    r"^[ \t]*[A-Za-z_]*([Ss]ecret|[Pp]assword|[Tt]oken|[Aa]pi_?[Kk]ey"
    r"|[Kk]ey|[Pp]assphrase)[A-Za-z_]*:[ \t]+([^\s#]+)"
)
NON_SECRET_KEY_RE = re.compile(
    r"(_path|_file|_id|_dir|_url|_name|_rotation):[ \t]", re.IGNORECASE
)
PLAINTEXT_VALUE_RE = re.compile(r"^[A-Za-z0-9+/=_@.-]{8,}$")
ALLOWED_VALUE_RE = re.compile(r"^(ENC\[|\$\{|\$pbkdf2|\$argon2|\$2[aby])")
PEM_BEGIN_RE = re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")
ENCRYPTED_REGEX_RE = re.compile(r"encrypted_regex:[ \t]*['\"]?([^'\"\n]+)")


class SweepError(Exception):
    pass


def clean_env():
    env = dict(os.environ)
    for key in list(env):
        if key.lower() in ("http_proxy", "https_proxy"):
            del env[key]
    env["GIT_TERMINAL_PROMPT"] = "0"
    return env


def run(command, cwd=None):
    return subprocess.run(
        command,
        check=False,
        cwd=cwd,
        env=clean_env(),
        capture_output=True,
        text=True,
    )


def run_checked(command, cwd=None):
    result = run(command, cwd=cwd)
    if result.returncode != 0:
        detail = (result.stderr or result.stdout or "").strip().splitlines()
        tail = detail[-1] if detail else f"exit {result.returncode}"
        raise SweepError(
            f"command failed ({result.returncode}): {' '.join(command[:4])}… {tail}"
        )
    return result


def load_state(path) -> dict:
    if os.path.exists(path):
        with open(path, encoding="utf-8") as handle:
            return json.load(handle)
    return {"filed_identities": {}}


def save_state(path, state):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as handle:
        json.dump(state, handle, indent=2, sort_keys=True)
        handle.write("\n")


def clone_repo(repo, workdir):
    label = repo.split("/")[-1]
    target = os.path.join(workdir, label)
    run_checked(
        [
            "git",
            "-c",
            "credential.helper=!gh auth git-credential",
            "clone",
            "--depth",
            "1",
            f"https://github.com/{repo}.git",
            target,
        ]
    )
    return target


def enc_files(root):
    found = []
    for base, dirs, names in os.walk(root):
        dirs[:] = [d for d in dirs if d != ".git"]
        for name in names:
            if ".enc." in name:
                found.append(os.path.join(base, name))
    return sorted(found)


def field_matches_regex(field, pattern):
    try:
        return re.fullmatch(pattern, field) is not None
    except re.error:
        return None


def scan_file(path, repo, root):
    hits = []
    regex_pattern = None
    with open(path, encoding="utf-8", errors="replace") as handle:
        for line_no, line in enumerate(handle, 1):
            line = line.rstrip("\n")
            declared = ENCRYPTED_REGEX_RE.search(line)
            if declared:
                regex_pattern = declared.group(1).strip()
                continue
            match = KEY_RE.match(line)
            if match:
                field = line.strip().split(":", 1)[0].strip()
                value = match.group(2)
                if NON_SECRET_KEY_RE.search(line):
                    continue
                if ALLOWED_VALUE_RE.match(value):
                    continue
                if not PLAINTEXT_VALUE_RE.match(value):
                    continue
                if regex_pattern is None:
                    regex_state = "absent"
                else:
                    matched = field_matches_regex(field, regex_pattern)
                    regex_state = (
                        "regex-error"
                        if matched is None
                        else f"match={str(matched).lower()}"
                    )
                hits.append(
                    {
                        "repo": repo,
                        "file": os.path.relpath(path, root),
                        "line": line_no,
                        "field": field,
                        "encrypted_regex": regex_state,
                    }
                )
                continue
            if PEM_BEGIN_RE.search(line):
                hits.append(
                    {
                        "repo": repo,
                        "file": os.path.relpath(path, root),
                        "line": line_no,
                        "field": "private-key-block",
                        "encrypted_regex": "n/a",
                    }
                )
    return hits


def finding_identity(finding):
    return f"{finding['repo']}+{finding['file']}+{finding['field']}"


def finding_line(finding):
    return (
        f"finding: {finding['repo']} {finding['file']}:{finding['line']} "
        f"field={finding['field']} encrypted_regex={finding['encrypted_regex']}"
    )


def file_finding(finding, state, dry_run):
    identity = finding_identity(finding)
    if identity in state["filed_identities"]:
        return "already-filed", state["filed_identities"][identity]
    if dry_run:
        return "dry-run", None
    body = (
        f"Plaintext secret-shaped value in a Sops-managed file.\n\n"
        f"- repo: `{finding['repo']}`\n"
        f"- file: `{finding['file']}` line {finding['line']}\n"
        f"- field: `{finding['field']}` (value never recorded)\n"
        f"- encrypted_regex: {finding['encrypted_regex']}\n\n"
        f"Surface: sks-sweep sops-integrity sweep. Re-encrypt the field "
        f"(`ENC[...]`) or widen the `encrypted_regex` so it is matched, "
        f"then re-run the sweep to clear."
    )
    result = run(
        [
            "gh",
            "api",
            f"repos/{FILING_ISSUE_REPO}/issues/{FILING_ISSUE}/comments",
            "-f",
            f"body={body}",
            "--jq",
            ".html_url",
        ]
    )
    if result.returncode != 0:
        detail = (result.stderr or result.stdout or "").strip().splitlines()
        return "unfiled", detail[-1] if detail else f"exit {result.returncode}"
    return "filed", result.stdout.strip()


def self_test(workdir):
    fixture = os.path.join(workdir, "fixture")
    os.makedirs(fixture, exist_ok=True)
    files = {
        "bad.enc.yaml": "hmac_secret: q0Z8v2xLm4pQ7wTn\n",
        "good.enc.yaml": (
            "client_secret: ENC[AES256_GCM,data:x,iv:y,tag:z,type:str]\n"
        ),
        "path.enc.yaml": "signing_key_path: /data/matrix.signing.key\n",
        "pem.enc.yaml": "        -----BEGIN PRIVATE KEY-----\n",
        "regex-gap.enc.yaml": (
            "encrypted_regex: ^(macaroon_secret_key)$\nclient_secret: r4T9zWq2bN6k\n"
        ),
    }
    for name, body in files.items():
        with open(os.path.join(fixture, name), "w", encoding="utf-8") as handle:
            handle.write(body)
    findings = []
    for name in files:
        findings.extend(scan_file(os.path.join(fixture, name), "fixture", fixture))
    fields = {f["field"] for f in findings}
    expect = {"hmac_secret", "private-key-block", "client_secret"}
    leaked = any("q0Z8v2xLm4pQ7wTn" in json.dumps(f) for f in findings)
    gap = next((f for f in findings if f["file"] == "regex-gap.enc.yaml"), None)
    ok = (
        fields == expect
        and not leaked
        and gap is not None
        and "match=false" in gap["encrypted_regex"]
    )
    print(f"self-test: {'pass' if ok else 'FAIL'} fields={sorted(fields)}")
    return 0 if ok else 1


def main():
    parser = argparse.ArgumentParser(
        description="Sops integrity sweep: plaintext secret-shaped values "
        "in *.enc.* files across the fleet manifest repos."
    )
    parser.add_argument(
        "--repo",
        action="append",
        dest="repos",
        metavar="ORG/REPO",
        help="repo to sweep (repeatable; default: the three sops-managed repos)",
    )
    parser.add_argument("--state", default=DEFAULT_STATE_PATH)
    parser.add_argument(
        "--workdir",
        default=None,
        help="clone dir (default: fresh temp dir, deleted after the run)",
    )
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()

    if args.self_test:
        with tempfile.TemporaryDirectory() as workdir:
            return self_test(workdir)

    repos = args.repos or DEFAULT_REPOS
    state = load_state(args.state)
    owned_workdir = args.workdir is None
    workdir = args.workdir or tempfile.mkdtemp(prefix="sops-sweep-")
    total_files = 0
    all_findings = []
    report_repos = []
    errors = 0
    try:
        for repo in repos:
            try:
                root = clone_repo(repo, workdir)
            except SweepError as error:
                errors += 1
                print(f"verdict: {repo} status=error ({error})")
                report_repos.append({"repo": repo, "status": "error"})
                continue
            files = enc_files(root)
            total_files += len(files)
            findings = []
            for path in files:
                findings.extend(scan_file(path, repo, root))
            status = "finding" if findings else "clean"
            print(
                f"verdict: {repo} status={status} enc-files={len(files)} "
                f"findings={len(findings)}"
            )
            for finding in findings:
                print(finding_line(finding))
                outcome, detail = file_finding(finding, state, args.dry_run)
                if outcome == "filed":
                    state["filed_identities"][finding_identity(finding)] = detail
                    print(f"filed: {finding['repo']} {finding['field']} -> {detail}")
                elif outcome == "already-filed":
                    print(
                        f"already-filed: {finding['repo']} {finding['field']} "
                        f"-> {detail}"
                    )
                elif outcome == "dry-run":
                    print(f"dry-run: not filed ({finding['repo']} {finding['field']})")
                else:
                    print(f"unfiled: {finding_line(finding)} reason={detail}")
                finding["filing"] = outcome
            all_findings.extend(findings)
            report_repos.append(
                {
                    "repo": repo,
                    "status": status,
                    "enc_files": len(files),
                    "findings": len(findings),
                }
            )
    finally:
        if owned_workdir:
            subprocess.run(
                ["chmod", "-R", "u+w", workdir], check=False, env=clean_env()
            )
            subprocess.run(["rm", "-rf", workdir], check=False, env=clean_env())

    print(
        f"sweep: {total_files} sops-managed files enumerated across "
        f"{len(repos)} repos ({errors} errors); "
        f"{len(all_findings)} plaintext findings"
    )
    state["last_run"] = datetime.datetime.now(datetime.UTC).isoformat()
    state["last_repos"] = repos
    state["last_files"] = total_files
    state["last_findings"] = len(all_findings)
    save_state(args.state, state)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except SweepError as error:
        print(f"error: {error}", file=sys.stderr)
        sys.exit(2)
