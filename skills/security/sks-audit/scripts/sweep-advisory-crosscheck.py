#!/usr/bin/env python3

import argparse
import datetime
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

DEFAULT_STATE_PATH = os.path.join(
    os.environ.get("HERMES_TRIAGE_STATE_DIR")
    or os.path.join(
        os.environ.get("HERMES_HOME") or os.path.expanduser("~/.hermes"),
        "triage-state",
    ),
    "advisory-crosscheck-state.json",
)
MANIFEST_ECOSYSTEMS = {
    "package-lock.json": "npm",
    "pnpm-lock.yaml": "npm",
    "bun.lock": "npm",
    "go.mod": "go",
    "Cargo.lock": "rust",
    "flake.lock": None,
}
DEFAULT_ECOSYSTEMS = [
    "npm",
    "pip",
    "go",
    "rust",
    "rubygems",
    "composer",
    "maven",
    "nuget",
]
SEVERITY_RANK = {"critical": 0, "high": 1, "medium": 2, "low": 3}
SKIP_DIRS = {".git", "node_modules"}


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


def decode_stream(text):
    decoder = json.JSONDecoder()
    out = []
    idx = 0
    text = text.strip()
    while idx < len(text):
        while idx < len(text) and text[idx] in " \t\r\n":
            idx += 1
        if idx >= len(text):
            break
        value, idx = decoder.raw_decode(text, idx)
        if isinstance(value, list):
            out.extend(value)
        else:
            out.append(value)
    return out


def version_key(version):
    text = str(version).strip().lstrip("v")
    text = text.split("+", 1)[0]
    main, dash, pre = text.partition("-")
    nums = []
    for part in main.split("."):
        digits = ""
        for ch in part:
            if ch.isdigit():
                digits += ch
            else:
                break
        nums.append(int(digits) if digits else 0)
    while len(nums) < 4:
        nums.append(0)
    if not dash or not pre:
        return (tuple(nums), 1, ())
    pre_key = tuple(
        (0, int(tok)) if tok.isdigit() else (1, tok) for tok in pre.split(".")
    )
    return (tuple(nums), 0, pre_key)


def compare_versions(left, right):
    a = version_key(left)
    b = version_key(right)
    return (a > b) - (a < b)


def version_in_range(version, range_text):
    if not range_text:
        return None
    clauses_ok = False
    saw_clause = False
    for group in str(range_text).split("||"):
        group = group.strip()
        if not group:
            continue
        group_ok = True
        for clause in group.split(","):
            clause = clause.strip()
            if not clause:
                continue
            saw_clause = True
            match = re.match(r"^(>=|<=|>|<|==|=)?\s*(\S+)$", clause)
            if not match:
                return None
            op = match.group(1) or "="
            cmp_result = compare_versions(version, match.group(2))
            if (
                op == ">="
                and cmp_result < 0
                or op == "<="
                and cmp_result > 0
                or op == ">"
                and cmp_result <= 0
                or op == "<"
                and cmp_result >= 0
                or op in ("=", "==")
                and cmp_result != 0
            ):
                group_ok = False
        if group_ok:
            clauses_ok = True
    return clauses_ok if saw_clause else None


def package_key(ecosystem, name):
    name = str(name).strip()
    if ecosystem == "pip":
        return re.sub(r"[-_.]+", "-", name).lower()
    return name.lower()


def parse_package_lock(path):
    pins = {}
    with open(path, encoding="utf-8", errors="replace") as handle:
        data = json.load(handle)
    packages = data.get("packages")
    if isinstance(packages, dict):
        for key, value in packages.items():
            if "node_modules/" not in key or not isinstance(value, dict):
                continue
            version = value.get("version")
            if not version:
                continue
            name = key.rsplit("node_modules/", 1)[1].strip("/")
            pins.setdefault(name, set()).add(str(version))
        if pins:
            return pins
    dependencies = data.get("dependencies")
    if isinstance(dependencies, dict):
        stack = list(dependencies.items())
        while stack:
            name, value = stack.pop()
            if isinstance(value, dict):
                if value.get("version"):
                    pins.setdefault(name, set()).add(str(value["version"]))
                nested = value.get("dependencies")
                if isinstance(nested, dict):
                    stack.extend(nested.items())
    return pins


def parse_pnpm_lock(path):
    pins = {}
    pattern = re.compile(
        r"^  '?/?((?:@[^/'@\s]+/)?[^/@'(:\s]+)@"
        r"([0-9][^\s':(]*|v[0-9][^\s':(]*)'?\s*:?\s*$"
    )
    with open(path, encoding="utf-8", errors="replace") as handle:
        for line in handle:
            match = pattern.match(line.rstrip("\n"))
            if match:
                pins.setdefault(match.group(1), set()).add(match.group(2))
    return pins


def parse_bun_lock(path):
    pins = {}
    pattern = re.compile(r'"((?:@[^"/]+/)?[^"/@]+)@([^"\s]+)"')
    with open(path, encoding="utf-8", errors="replace") as handle:
        text = handle.read()
    for match in pattern.finditer(text):
        pins.setdefault(match.group(1), set()).add(match.group(2))
    return pins


def parse_go_mod(path):
    pins = {}
    skip = {"module", "go", "toolchain", "require", "replace", "exclude", "retract"}
    with open(path, encoding="utf-8", errors="replace") as handle:
        for raw in handle:
            line = raw.strip()
            if not line or line.startswith("//") or "=>" in line:
                continue
            fields = line.split()
            if len(fields) < 2 or fields[0] in skip or fields[0].startswith("("):
                continue
            name, version = fields[0], fields[1]
            if re.match(r"^v[0-9]", version):
                pins.setdefault(name, set()).add(version)
    return pins


def parse_cargo_lock(path):
    pins = {}
    with open(path, encoding="utf-8", errors="replace") as handle:
        text = handle.read()
    for block in text.split("[[package]]")[1:]:
        name_match = re.search(r'^name\s*=\s*"([^"]+)"', block, re.MULTILINE)
        version_match = re.search(r'^version\s*=\s*"([^"]+)"', block, re.MULTILINE)
        if name_match and version_match:
            pins.setdefault(name_match.group(1), set()).add(version_match.group(1))
    return pins


PARSERS = {
    "package-lock.json": parse_package_lock,
    "pnpm-lock.yaml": parse_pnpm_lock,
    "bun.lock": parse_bun_lock,
    "go.mod": parse_go_mod,
    "Cargo.lock": parse_cargo_lock,
}


def find_manifests(root):
    found = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        for filename in filenames:
            if filename in MANIFEST_ECOSYSTEMS:
                found.append(os.path.join(dirpath, filename))
    return sorted(found)


def parse_manifest(path):
    parser = PARSERS.get(os.path.basename(path))
    if parser is None:
        return {}
    try:
        return parser(path)
    except Exception:  # noqa: BLE001
        return {}


def collect_pins(repo_root):
    manifests = []
    pins = {}
    for path in find_manifests(repo_root):
        rel = os.path.relpath(path, repo_root)
        ecosystem = MANIFEST_ECOSYSTEMS[os.path.basename(path)]
        manifests.append(rel)
        if ecosystem is None:
            continue
        for name, versions in parse_manifest(path).items():
            slot = pins.setdefault(
                (ecosystem, package_key(ecosystem, name)),
                {"name": name, "versions": set(), "manifests": set()},
            )
            slot["versions"].update(versions)
            slot["manifests"].add(rel)
    return manifests, pins


def index_advisories(advisories, fallback_ecosystem=None):
    index = {}
    for advisory in advisories:
        for vuln in advisory.get("vulnerabilities") or []:
            package = vuln.get("package") or {}
            name = package.get("name")
            if not name:
                continue
            ecosystem = (package.get("ecosystem") or fallback_ecosystem or "").lower()
            key = (ecosystem, package_key(ecosystem, name))
            index.setdefault(key, []).append(
                {
                    "ghsa": advisory.get("ghsa_id") or "-",
                    "cve": advisory.get("cve_id") or "-",
                    "severity": (advisory.get("severity") or "unknown").lower(),
                    "range": vuln.get("vulnerable_version_range") or "",
                    "first_patched": vuln.get("first_patched_version") or "-",
                    "published": (advisory.get("published_at") or "")[:10],
                }
            )
    return index


def pull_advisories(ecosystems, start, end, cache_dir=None):
    index = {}
    counts = {}
    for ecosystem in ecosystems:
        advisories = None
        cache_path = (
            os.path.join(cache_dir, f"advisories-{ecosystem}.json")
            if cache_dir
            else None
        )
        if cache_path and os.path.exists(cache_path):
            with open(cache_path, encoding="utf-8") as handle:
                advisories = json.load(handle)
        else:
            result = run(
                [
                    "gh",
                    "api",
                    "--paginate",
                    "-X",
                    "GET",
                    "advisories",
                    "-f",
                    f"ecosystem={ecosystem}",
                    "-f",
                    f"published={start}..{end}",
                ]
            )
            if result.returncode != 0:
                detail = (result.stderr or result.stdout or "").strip()
                raise SweepError(
                    f"advisory pull failed for ecosystem={ecosystem} "
                    f"published={start}..{end}: {detail}"
                )
            advisories = decode_stream(result.stdout)
            if cache_path:
                os.makedirs(cache_dir, exist_ok=True)
                with open(cache_path, "w", encoding="utf-8") as handle:
                    json.dump(advisories, handle)
        counts[ecosystem] = len(advisories)
        for key, entries in index_advisories(advisories, ecosystem).items():
            index.setdefault(key, []).extend(entries)
    return index, counts


def intersect_pins(repo_label, pins, advisory_index):
    findings = {}
    unknown_ranges = 0
    for (ecosystem, key), slot in pins.items():
        entries = advisory_index.get((ecosystem, key))
        if not entries:
            continue
        for advisory in entries:
            matched = []
            for version in slot["versions"]:
                verdict = version_in_range(version, advisory["range"])
                if verdict is None:
                    unknown_ranges += 1
                elif verdict:
                    matched.append(version)
            if not matched:
                continue
            identity = (repo_label, slot["name"], advisory["ghsa"])
            finding = findings.setdefault(
                identity,
                {
                    "repo": repo_label,
                    "package": slot["name"],
                    "versions": set(),
                    "manifest": min(slot["manifests"]),
                    "ecosystem": ecosystem,
                    **advisory,
                },
            )
            finding["versions"].update(matched)
    return list(findings.values()), unknown_ranges


def sort_findings(findings):
    def key(item):
        return (
            SEVERITY_RANK.get(item["severity"], 9),
            item["repo"],
            item["package"].lower(),
            item["ghsa"],
        )

    return sorted(findings, key=key)


def finding_identity(finding):
    return f"{finding['repo']}+{finding['package'].lower()}+{finding['ghsa']}"


def finding_line(finding):
    versions = ",".join(sorted(finding["versions"], key=version_key))
    return (
        f"finding: advisory {finding['repo']} {finding['package']}@{versions} "
        f"{finding['ghsa']} ({finding['cve']}) severity={finding['severity']} "
        f'range="{finding["range"]}" first_patched={finding["first_patched"]} '
        f"manifest={finding['manifest']} published={finding['published']}"
    )


def open_issue_for(repo_label, finding):
    result = run(
        [
            "gh",
            "issue",
            "list",
            "-R",
            repo_label,
            "--state",
            "open",
            "--search",
            f"{finding['ghsa']} {finding['package']}",
            "--limit",
            "5",
            "--json",
            "number,title,url",
        ]
    )
    if result.returncode != 0:
        return None
    try:
        items = json.loads(result.stdout or "[]")
    except json.JSONDecodeError:
        return None
    for item in items:
        if finding["ghsa"] in (item.get("title") or ""):
            return item
    return None


def triage_permission(repo_label):
    result = run(["gh", "api", f"repos/{repo_label}", "--jq", ".permissions.triage"])
    if result.returncode != 0:
        return None, (result.stderr or "").strip().splitlines()[-1:] or ["unknown"]
    return result.stdout.strip() == "true", []


def file_finding(finding, state, dry_run):
    identity = finding_identity(finding)
    versions = ",".join(sorted(finding["versions"], key=version_key))
    short = f"{finding['repo']} {finding['package']}@{versions} {finding['ghsa']}"
    if identity in state.get("filed", {}):
        return ("already-filed", state["filed"][identity])
    existing = open_issue_for(finding["repo"], finding)
    if existing:
        return ("tracked", existing.get("url") or f"#{existing.get('number')}")
    has_triage, probe_errors = triage_permission(finding["repo"])
    if has_triage is False:
        reason = (
            f"permission triage:false on {finding['repo']} "
            "(yorha-operator is pull-only; issue creation requires triage)"
        )
        return ("unfiled", reason)
    if has_triage is None:
        detail = probe_errors[0] if probe_errors else "unknown error"
        return ("unfiled", f"permission probe failed: {detail}")
    if dry_run:
        return ("dry-run", "not filed (dry-run)")
    title = (
        f"[security] {finding['package']}@{versions} vulnerable "
        f"({finding['ghsa']}, severity {finding['severity']})"
    )[:200]
    body = (
        f"{finding_line(finding)}\n\n"
        "Filed by the advisory cross-check audit surface "
        "(shikanime-labs/manifests#3221): pinned version intersects "
        "the GitHub Advisory Database vulnerable range.\n"
    )
    result = run(
        [
            "gh",
            "issue",
            "create",
            "-R",
            finding["repo"],
            "--title",
            title,
            "--body",
            body,
        ]
    )
    if result.returncode == 0:
        url = result.stdout.strip().splitlines()[-1] if result.stdout.strip() else ""
        return ("filed", url)
    detail = (result.stderr or result.stdout or "unknown error").strip()
    return ("unfiled", f"filing failed: {detail} [{short}]")


def list_org_repos(org):
    result = run(
        [
            "gh",
            "api",
            "--paginate",
            f"orgs/{org}/repos?per_page=100&type=all",
            "--jq",
            ".[].name",
        ]
    )
    if result.returncode != 0:
        detail = (result.stderr or result.stdout or "").strip()
        raise SweepError(f"org repo enumeration failed for {org}: {detail}")
    names = [line.strip() for line in result.stdout.splitlines() if line.strip()]
    return sorted(set(names))


def clone_repo(org, repo, dest):
    url = f"https://github.com/{org}/{repo}.git"
    result = run(
        [
            "git",
            "-c",
            "credential.helper=!gh auth git-credential",
            "clone",
            "--depth",
            "1",
            "--quiet",
            url,
            dest,
        ]
    )
    if result.returncode != 0:
        detail = (result.stderr or result.stdout or "").strip().splitlines()
        tail = detail[-1] if detail else f"exit {result.returncode}"
        raise SweepError(tail)
    return dest


def load_state(path):
    if path and os.path.exists(path):
        try:
            with open(path, encoding="utf-8") as handle:
                state = json.load(handle)
            if isinstance(state, dict):
                state.setdefault("filed", {})
                return state
        except (OSError, json.JSONDecodeError):
            pass
    return {"filed": {}}


def save_state(path, state):
    if not path:
        return
    directory = os.path.dirname(path)
    if directory:
        os.makedirs(directory, exist_ok=True)
    with open(path, "w", encoding="utf-8") as handle:
        json.dump(state, handle, indent=2, sort_keys=True)
        handle.write("\n")


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--org", default="cloud-pi-native")
    parser.add_argument(
        "--repos", help="comma-separated repo names, overrides --org listing"
    )
    parser.add_argument("--days", type=int, default=365)
    parser.add_argument("--end-date")
    parser.add_argument("--ecosystems", help="comma-separated API ecosystems to pull")
    parser.add_argument("--advisory-cache")
    parser.add_argument(
        "--advisories-file", help="load advisories from a JSON file instead of pulling"
    )
    parser.add_argument(
        "--local-root",
        help="read repo dirs under this root instead of cloning (eval/offline)",
    )
    parser.add_argument("--workdir")
    parser.add_argument("--keep-clones", action="store_true")
    parser.add_argument("--state", default=DEFAULT_STATE_PATH)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--json-out")
    args = parser.parse_args(argv)

    end = (
        datetime.date.fromisoformat(args.end_date)
        if args.end_date
        else datetime.date.today()
    )
    start = end - datetime.timedelta(days=args.days)
    start_text, end_text = start.isoformat(), end.isoformat()

    if args.repos:
        repo_names = [r.strip() for r in args.repos.split(",") if r.strip()]
    elif args.local_root:
        repo_names = sorted(
            name
            for name in os.listdir(args.local_root)
            if os.path.isdir(os.path.join(args.local_root, name))
        )
    else:
        repo_names = list_org_repos(args.org)

    workdir = args.workdir or tempfile.mkdtemp(prefix="advisory-crosscheck-")
    os.makedirs(workdir, exist_ok=True)
    state = load_state(args.state)

    collected = []
    needed_ecosystems = set()
    for repo in repo_names:
        label = f"{args.org}/{repo}"
        root = None
        cloned = False
        try:
            if args.local_root:
                root = os.path.join(args.local_root, repo)
            else:
                root = clone_repo(args.org, repo, os.path.join(workdir, repo))
                cloned = True
            manifests, pins = collect_pins(root)
            for ecosystem, _key in pins:
                needed_ecosystems.add(ecosystem)
            collected.append((label, manifests, pins, None))
        except SweepError as error:
            collected.append((label, [], {}, str(error)))
        finally:
            if cloned and not args.keep_clones:
                shutil.rmtree(root, ignore_errors=True)

    if args.ecosystems:
        pull_ecosystems = [e.strip() for e in args.ecosystems.split(",") if e.strip()]
    else:
        pull_ecosystems = sorted(needed_ecosystems)

    if args.advisories_file:
        with open(args.advisories_file, encoding="utf-8") as handle:
            raw = json.load(handle)
        advisory_index = index_advisories(raw if isinstance(raw, list) else [])
        advisory_counts = {"file": len(raw) if isinstance(raw, list) else 0}
    else:
        advisory_index, advisory_counts = pull_advisories(
            pull_ecosystems, start_text, end_text, args.advisory_cache
        )

    print(
        f"sweep: advisory cross-check org={args.org} "
        f"window={start_text}..{end_text} ({args.days}d)"
    )
    counts_text = " ".join(
        f"{eco}={advisory_counts.get(eco, 0)}" for eco in sorted(advisory_counts)
    )
    print(f"advisories: {counts_text or 'none pulled'} (published in window)")

    report_repos = []
    all_findings = []
    with_manifests = 0
    errors = 0
    for label, manifests, pins, error in collected:
        if error:
            errors += 1
            print(f'verdict: {label} status=error reason="{error}"')
            report_repos.append({"repo": label, "status": "error", "reason": error})
            continue
        if not manifests:
            print(f"verdict: {label} status=no-manifest")
            report_repos.append({"repo": label, "status": "no-manifest"})
            continue
        with_manifests += 1
        findings, unknown_ranges = intersect_pins(label, pins, advisory_index)
        findings = sort_findings(findings)
        all_findings.extend(findings)
        package_count = sum(len(slot["versions"]) for slot in pins.values())
        manifest_text = ",".join(manifests)
        status = "finding" if findings else "clean"
        print(
            f"verdict: {label} status={status} manifests={manifest_text} "
            f"packages={package_count} findings={len(findings)}"
        )
        for finding in findings:
            print(finding_line(finding))
            outcome, detail = file_finding(finding, state, args.dry_run)
            if outcome == "filed":
                state["filed"][finding_identity(finding)] = detail
                print(f"filed: {finding['repo']} {finding['ghsa']} -> {detail}")
            elif outcome == "already-filed":
                print(f"already-filed: {finding['repo']} {finding['ghsa']} -> {detail}")
            elif outcome == "tracked":
                print(f"tracked: {finding['repo']} {finding['ghsa']} -> {detail}")
            elif outcome == "dry-run":
                print(f"dry-run: not filed ({finding['ghsa']})")
            else:
                print(f"unfiled: {finding_line(finding)} reason={detail}")
            finding["filing"] = outcome
            finding["filing_detail"] = detail
        if unknown_ranges:
            print(
                f"observation: {label} {unknown_ranges} advisory ranges "
                "could not be evaluated"
            )
        report_repos.append(
            {
                "repo": label,
                "status": status,
                "manifests": manifests,
                "packages": package_count,
                "findings": len(findings),
                "unknown_ranges": unknown_ranges,
            }
        )

    filed_count = sum(1 for f in all_findings if f.get("filing") == "filed")
    unfiled_count = sum(1 for f in all_findings if f.get("filing") == "unfiled")
    print(
        f"sweep: {len(repo_names)} repos enumerated "
        f"({with_manifests} with manifests, {len(repo_names) - with_manifests - errors} no-manifest, "
        f"{errors} errors); {len(all_findings)} findings "
        f"({filed_count} filed, {unfiled_count} unfiled); "
        f"advisory window {start_text}..{end_text}"
    )

    state["last_run"] = datetime.datetime.now(datetime.UTC).isoformat()
    state["last_window"] = f"{start_text}..{end_text}"
    state["last_org"] = args.org
    state["last_repos"] = len(repo_names)
    state["last_findings"] = len(all_findings)
    save_state(args.state, state)

    if args.json_out:
        report = {
            "org": args.org,
            "window": f"{start_text}..{end_text}",
            "advisory_counts": advisory_counts,
            "repos": report_repos,
            "findings": [
                {
                    **{k: v for k, v in f.items() if k != "versions"},
                    "versions": sorted(f["versions"], key=version_key),
                }
                for f in sort_findings(all_findings)
            ],
        }
        with open(args.json_out, "w", encoding="utf-8") as handle:
            json.dump(report, handle, indent=2, sort_keys=False)
            handle.write("\n")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except SweepError as error:
        print(f"error: {error}", file=sys.stderr)
        sys.exit(2)
