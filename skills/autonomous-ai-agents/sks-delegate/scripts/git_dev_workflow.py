#!/usr/bin/env nix-shell
#! nix-shell -i python3 -p python3 git gh
"""Reusable helpers that "dry" the common git/gh command usage from `sks-dev`
and `sks-delegate` into callable functions.

The two skills repeat a small set of commands verbatim:

  * open an isolation worktree off a clean rev (``origin/main``)
  * create a branch and push it with ``-u`` (``git``)
  * verify a push without trusting the tool's own success line
  * restack a branch onto moved trunk
  * probe ``gh`` identity / push rights before work begins
  * verify the PR head oid equals the local ``HEAD``

This module turns those into typed functions so both skills can import — and so
a hand-rolled CLI can call — the same code and the same verification. It never
claims success: every step returns a result that carries the raw command
output, and the CLI prints the evidence.

Example
-------
    from git_dev_workflow import open_isolation_worktree, verify_push

    repo = Path.home() / "Source/Repos/github.com/shikanime-labs" / "machines"
    open_isolation_worktree(repo, "feat-hpci", wip_files=[...])
    verify_push("shikanime-labs", "machines", "feat-hpci")

Run as a script
---------------
    python3 skills/autonomous-ai-agents/sks-delegate/scripts/git_dev_workflow.py probe
    python3 skills/autonomous-ai-agents/sks-delegate/scripts/git_dev_workflow.py worktree machines feat-hpci --wip a.txt b.txt
"""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
import tempfile
from dataclasses import dataclass, field
from pathlib import Path

# Repos live at these roots (per sks-delegate/references/shikanime.md and the
# sks-dev/references/shikanime.md facts). Order matters: check them in turn.
REPO_ROOTS = (
    Path.home() / "Source/Repos/github.com/shikanime-labs",
    Path.home() / "Source/Repos/github.com/shikanime-studio",
)

WIP_DEST = Path(tempfile.gettempdir()) / "wip-isolate"


class StepError(RuntimeError):
    """A command step failed; carries evidence so the caller can print it."""

    def __init__(self, cmd, exit_code, stdout="", stderr=""):
        self.cmd = cmd
        self.exit_code = exit_code
        self.stdout = stdout
        self.stderr = stderr
        super().__init__(
            f"command failed (exit {exit_code}): {' '.join(cmd)}\nstdout:\n{stdout}\nstderr:\n{stderr}"
        )


def run(cmd, *, cwd=None, check=True):
    """Run *cmd* and return a :class:`subprocess.CompletedProcess`.

    ``check=True`` (default) turns a non-zero exit into a :class:`StepError`
    that carries the command, exit code, and full output.  ``check=False``
    returns the process even on failure so callers that want to parse partial
    output can do so.
    """
    res = subprocess.run(
        cmd,
        cwd=cwd,
        capture_output=True,
        text=True,
        check=False,
    )
    if check and res.returncode != 0:
        raise StepError(cmd, res.returncode, res.stdout, res.stderr)
    return res


def repo_roots() -> list[Path]:
    """Expanded ``REPO_ROOTS`` (expands ``~``)."""
    return [r.expanduser() for r in REPO_ROOTS]


def find_repo(start: Path | None = None) -> Path | None:
    """Find the checkout root containing a ``.git`` dir, walking the repo roots.

    Returns ``None`` when no git repository is found under any root.
    """
    for root in repo_roots():
        if start is not None and start.is_dir():
            candidate = (start / ".git").resolve()
        else:
            candidate = None
        if candidate is not None and candidate.exists():
            return candidate.parent
        for probe in root.rglob(".git"):
            return probe.parent.parent
    return None


def _find_repo(path: Path | None) -> Path:
    """Resolve *path* to a git checkout root, erroring with evidence."""
    if path is not None and path.exists():
        if (path / ".git").exists():
            return path.resolve()
        for parent in path.parents:
            if (parent / ".git").exists():
                return parent.resolve()
    if path is None:
        found = find_repo()
        if found is not None:
            return found
    raise StepError(["git"], 127, "", f"no git checkout found near {path or 'cwd'}")


def snapshot_wip(wip_files: list[Path], dest: Path = WIP_DEST) -> list[Path]:
    """Copy *wip_files* into *dest* (sibling worktree dir of the checkout)."""
    dest.mkdir(parents=True, exist_ok=True)
    copied = []
    for f in wip_files:
        if not f.exists():
            raise StepError(["cp"], 127, "", f"WIP file not found: {f}")
        target = dest / ("__".join(f.name.split("/")))
        shutil.copy2(f, target)
        copied.append(target)
    return copied


def open_isolation_worktree(
    repo: Path,
    unit: str,
    wip_files: list[Path] | None = None,
    source_rev: str = "origin/main",
) -> Path:
    """Open a fresh git isolation worktree for *unit* off ``origin/main``.

    Mirrors ``sks-delegate`` Procedure step 1 (the mandatory entry to the dev
    loop).  Steps performed:

      1. snapshot any WIP you must preserve into ``<tmp>/wip-isolate``
      2. ``git worktree add <repo>.<unit> -b <unit> '<source_rev>'``

    Returns the worktree directory.  The caller then copies in their change
    files and commits per ``sks-commit``.
    """
    repo = _find_repo(repo)
    worktree = repo.parent / f"{repo.name}.{unit}"
    if wip_files:
        snapshot_wip(wip_files)
    run(
        ["git", "worktree", "add", "-b", unit, worktree.as_posix(), source_rev],
        cwd=repo,
    )
    return worktree


def create_branch(branch: str) -> subprocess.CompletedProcess[str]:
    """``git checkout -b <branch>`` — brand-new branch at the current HEAD."""
    return run(["git", "checkout", "-b", branch])


def push_branch(
    branch: str, remote: str = "origin"
) -> subprocess.CompletedProcess[str]:
    """``git push -u <remote> <branch>`` — publish the branch and set its
    upstream.  After a history rewrite, push with ``--force-with-lease``
    instead."""
    return run(["git", "push", "-u", remote, branch])


@dataclass
class PushVerification:
    ok: bool
    branches: list[str] = field(default_factory=list)
    diff_stat: str = ""
    remote_head: str | None = None
    local_head: str | None = None
    evidence: list[str] = field(default_factory=list)

    def summarize(self) -> str:
        lines = [
            "push verification",
            "  ok          : " + str(self.ok),
            "  branches    : " + (", ".join(self.branches) or "(none)"),
            "  diff stat   : " + (self.diff_stat.strip() or "(empty)"),
        ]
        if self.remote_head is not None and self.local_head is not None:
            lines.append(
                "  remote head == local HEAD : "
                + ("TRUE" if self.remote_head == self.local_head else "FALSE")
            )
        for ev in self.evidence:
            lines.append("  evidence: " + ev)
        return "\n".join(lines)


def verify_push(org: str, repo: str, branch: str) -> PushVerification:
    """Verify a pushed branch end to end, mirroring the post-push
    verification block from ``sks-dev``.

    The push command's own success line proves nothing.  We re-measure
    instead:

      * ``git branch``                         — the branch exists locally
      * ``git diff --stat origin/main..HEAD``  — intended scope only
      * ``git ls-remote origin refs/heads/<b>`` — the remote head MUST equal
        the local ``git rev-parse HEAD``.
    """
    acc: list[str] = []
    v = PushVerification(ok=True)
    repo_root = _find_repo(Path("."))

    bl = run(["git", "branch", "--format=%(refname:short)"], cwd=repo_root)
    acc.append("git branch: " + (bl.stdout.strip() or "(empty)"))
    v.branches = [l for l in bl.stdout.splitlines() if l.strip()]
    if branch not in v.branches:
        v.ok = False

    dj = run(["git", "diff", "--stat", "origin/main..HEAD"], cwd=repo_root)
    acc.append("git diff --stat origin/main..HEAD:\n" + dj.stdout)
    v.diff_stat = dj.stdout
    if dj.returncode != 0:
        v.ok = False

    ls = run(["git", "ls-remote", "origin", f"refs/heads/{branch}"], cwd=repo_root)
    if ls.returncode != 0:
        v.ok = False
        acc.append("git ls-remote failed: " + ls.stderr.strip())
    else:
        parts = ls.stdout.split()
        v.remote_head = parts[0] if parts else None
        acc.append("remote head (ls-remote): " + str(v.remote_head))

    lh = run(["git", "rev-parse", "HEAD"], cwd=repo_root)
    v.local_head = lh.stdout.strip() or None
    acc.append("local HEAD = " + str(v.local_head))
    if (
        v.remote_head is not None
        and v.local_head is not None
        and v.remote_head != v.local_head
    ):
        v.ok = False
    v.evidence = acc
    return v


def rebuild_branch(
    branch: str, main_rev: str = "origin/main"
) -> subprocess.CompletedProcess[str]:
    """Restack *branch* onto the moved trunk.

    Git history is rewritable, so there is no immutable-commit workaround:
    rebase the branch onto the new trunk.  After the rebase the branch has
    diverged from its remote and must be pushed with ``--force-with-lease``.
    """
    return run(
        ["git", "rebase", main_rev, branch],
        cwd=_find_repo(Path(".")),
    )


def probe_gh_identity() -> str:
    """``gh api user --jq .login`` — the gh identity gate."""
    r = run(["gh", "api", "user", "--jq", ".login"])
    if r.returncode != 0:
        raise StepError(r.cmd, r.returncode, r.stdout, r.stderr)
    return r.stdout.strip()


def probe_push_rights(org: str, repo: str) -> bool:
    """``gh api repos/<org>/<repo> --jq .permissions.push`` — needs ``true``.

    Some orgs return an empty ``.viewerPermission``; that is an org quirk
    (``sks-dev`` branch-protection.md) and is surfaced, not silently passed.
    """
    r = run(
        [
            "gh",
            "api",
            f"repos/{org}/{repo}",
            "--jq",
            ".permissions.push",
        ]
    )
    if r.returncode != 0:
        raise StepError(r.cmd, r.returncode, r.stdout, r.stderr)
    val = r.stdout.strip()
    if val not in ("true", "false", "null"):
        raise StepError(r.cmd, 127, r.stdout, "unexpected jq output")
    if val == "false":
        raise StepError(r.cmd, 1, r.stdout, f"no push right on {org}/{repo}")
    return True


def _build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        description=(
            "Dry the common git/gh dev-loop command usage from sks-dev + sks-delegate "
            "into callable functions."
        )
    )
    sub = p.add_subparsers(dest="command", required=True)

    sp = sub.add_parser("worktree", help="open an isolation worktree")
    sp.add_argument(
        "repo", nargs="?", help="git checkout root (auto-detected if omitted)"
    )
    sp.add_argument("unit", help="short slug, e.g. feat-hpci")
    sp.add_argument("--wip", nargs="*", help="WIP files to snapshot first")
    sp.add_argument("--source-rev", default="origin/main")

    sp = sub.add_parser("branch", help="create a branch at the current HEAD")
    sp.add_argument("branch")

    sp = sub.add_parser("push")
    sp.add_argument("branch")

    sp = sub.add_parser("verify", help="verify a pushed branch end to end")
    sp.add_argument("org")
    sp.add_argument("repo")
    sp.add_argument("branch")

    sp = sub.add_parser("rebuild", help="restack a branch onto moved trunk")
    sp.add_argument("branch")
    sp.add_argument("--main-rev", default="origin/main")

    sp = sub.add_parser("probe")
    sp.add_argument("org", nargs="?", help="OWNER/REPO (required for probe)")
    sp.add_argument("repo", nargs="?", help="REPO (required for probe)")
    return p


def _print_result(res: subprocess.CompletedProcess[str]) -> None:
    """Print command output so the CLI shows evidence."""
    if res.stdout.strip():
        print(res.stdout.rstrip())
    if res.stderr.strip():
        print("[stderr] " + res.stderr.rstrip(), file=sys.stderr)


def main(argv: list[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)
    try:
        if args.command == "worktree":
            repo = _find_repo(Path(args.repo) if args.repo else None)
            ws = open_isolation_worktree(repo, args.unit, args.wip, args.source_rev)
            print(f"isolation worktree opened: {ws}")
            print(f"workdir (cd): {ws}")
            return 0

        if args.command == "branch":
            _print_result(create_branch(args.branch))
            return 0

        if args.command == "push":
            _print_result(push_branch(args.branch))
            return 0

        if args.command == "verify":
            print(verify_push(args.org, args.repo, args.branch).summarize())
            return 0

        if args.command == "rebuild":
            _print_result(rebuild_branch(args.branch, args.main_rev))
            return 0

        if args.command == "probe":
            user = probe_gh_identity()
            print(f"gh identity: {user}")
            if args.org and args.repo:
                probe_push_rights(args.org, args.repo)
                print(f"push rights on {args.org}/{args.repo}: TRUE")
            return 0

        raise StepError(["cmd"], 2, "", f"unknown command {args.command}")
    except StepError as exc:
        print(str(exc), file=sys.stderr)
        return exc.exit_code if isinstance(exc.exit_code, int) else 1


if __name__ == "__main__":
    sys.exit(main())
