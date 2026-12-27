#!/usr/bin/env nix-shell
#! nix-shell -i python3 -p python3 git gh
"""Discover GC candidates in a shikanime git repo: stale branches (not on
trunk, no open PR) and skill-created worktrees (<repo>.<unit> or
<repo>-fix), with the dirty working-copy guard. Dry-run only — never
deletes or removes. Default REPO_DIR is the cwd; run from the repo root.
"""

import argparse
import json
import subprocess
import sys
from pathlib import Path

TRUNK_NAMES = ("main", "trunk", "master")


def sh(*cmd: str, cwd: str | None = None) -> str:
    r = subprocess.run(cmd, capture_output=True, text=True, cwd=cwd, check=False)
    return r.stdout


def discover(repo_dir: str) -> None:
    repo = Path(repo_dir).resolve()
    if not (repo / ".git").exists():
        raise SystemExit(f"Error: {repo} has no .git/ — run from a git repo root.")

    open_prs = {
        p["headRefName"]
        for p in json.loads(
            sh(
                "gh",
                "pr",
                "list",
                "--state",
                "open",
                "--limit",
                "200",
                "--json",
                "headRefName",
                cwd=str(repo),
            )
            or "[]"
        )
    }

    print("== stale branches (not trunk, no open PR) ==")
    # A branch is a candidate only while it carries work that is not on
    # trunk; a branch fully merged into trunk is not dangling.
    branches = sh("git", "branch", "--format=%(refname:short)", cwd=str(repo)).split()
    trunk = next((t for t in TRUNK_NAMES if t in branches), None)
    candidates = set(branches) - set(TRUNK_NAMES) - open_prs
    if trunk:
        merged = set()
        for b in candidates:
            r = subprocess.run(
                ["git", "merge-base", "--is-ancestor", b, trunk],
                cwd=str(repo),
                capture_output=True,
                check=False,
            )
            if r.returncode == 0:
                merged.add(b)
        candidates -= merged
    for branch in sorted(candidates):
        print(branch)

    print("== skill worktrees (<repo>.<unit> or <repo>.fix) ==")
    # skill worktrees are <repo>.<unit> or <repo>-fix (dash: fix only)
    repo_name = repo.name
    for line in sh(
        "git", "worktree", "list", "--porcelain", cwd=str(repo)
    ).splitlines():
        if not line.startswith("worktree "):
            continue
        path = line[len("worktree ") :]
        name = Path(path).name
        if not name.startswith((f"{repo_name}.", f"{repo_name}-fix")):
            continue
        # canonical repo-named worktree is never a candidate
        status = sh("git", "-C", path, "status", "--porcelain")
        if not status.strip():
            print(f"CLEAN {name} {path}")
        else:
            print(f"DIRTY {name} {path}   # skip: uncommitted changes (data loss)")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument(
        "repo_dir",
        nargs="?",
        default=".",
        help="git repo root (default: current directory)",
    )
    args = ap.parse_args()
    discover(args.repo_dir)
    return 0


if __name__ == "__main__":
    sys.exit(main())
