#!/usr/bin/env nix-shell
#! nix-shell -i python3 -p python3
"""List open issues and PRs whose triage metadata is incomplete.

Computed against what the repo or its org actually supports: a class with
no supported values is never a gap. Milestones are not a triage class —
sks-plan / sks-milestone own their assignment. Assignment follows the
triage doctrine: every open item carries the default assignee
(participation role), so an unassigned item is a gap. `body` flags an
empty or missing body — section-level completeness against the repo's
issue template is judged per item in SKILL.md step 3, not here. One
paginated call per repo. Output: TSV number, kind, missing classes.
"""

import argparse
import json
import subprocess
import sys


def _gh(*args: str) -> str:
    """Run gh, return stdout; raises CalledProcessError on failure."""
    return subprocess.run(
        ["gh", *args], check=True, capture_output=True, text=True
    ).stdout


def _supported(repo: str, owner: str) -> tuple[int, int]:
    """(enabled issue types, org issue fields); an absent endpoint means 0."""
    try:
        types = [
            t
            for t in json.loads(_gh("api", f"repos/{repo}/issue-types"))
            if t.get("is_enabled")
        ]
    except subprocess.CalledProcessError:
        types = []
    try:
        fields = json.loads(_gh("api", f"orgs/{owner}/issue-fields"))
    except subprocess.CalledProcessError:
        fields = []
    return len(types), len(fields)


def gaps_for(item: dict, types: int, fields: int) -> list[str]:
    """Missing triage classes for one issue/PR API object."""
    kind = "pr" if "pull_request" in item else "issue"
    gaps = []
    if not (item.get("body") or "").strip():
        gaps.append("body")
    if kind == "issue" and types and not item.get("type"):
        gaps.append("type")
    if not item.get("labels"):
        gaps.append("labels")
    if not item.get("assignees"):
        gaps.append("assignee")
    if kind == "issue" and fields and not item.get("issue_field_values"):
        gaps.append("fields")
    return gaps


def scan(repo: str) -> int:
    """Print the untriaged TSV; return how many rows it carried."""
    owner = repo.split("/")[0]
    types, fields = _supported(repo, owner)
    print(f"# classes: type={types} fields={fields}")
    issues = json.loads(
        _gh("api", "--paginate", f"repos/{repo}/issues?state=open&per_page=100")
    )
    untriaged = 0
    for item in issues:
        gaps = gaps_for(item, types, fields)
        if gaps:
            untriaged += 1
            kind = "pr" if "pull_request" in item else "issue"
            print(f"{item['number']}\t{kind}\t{','.join(gaps)}")
    return untriaged


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="scan-untriaged.py",
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("repo", help="OWNER/REPO")
    args = parser.parse_args(argv)
    if not args.repo:
        parser.error("repo must not be empty")
    try:
        scan(args.repo)
    except subprocess.CalledProcessError as e:
        print(e.stderr, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
