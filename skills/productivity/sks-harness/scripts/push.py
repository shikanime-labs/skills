#!/usr/bin/env python3
import argparse
import subprocess
import sys


def capture(*cmd):
    return subprocess.run(list(cmd), check=True, capture_output=True, text=True)


def login():
    return capture("gh", "api", "user", "--jq", ".login").stdout.strip()


def commit_ids(revset):
    proc = capture("jj", "log", "-r", revset, "--no-graph", "-T", "commit_id")
    return proc.stdout.split()


def push(repo, branch, change, base, push_as, pull=()):
    start = login()
    above = commit_ids(f"::({change}) ~::({base}@origin)")
    if len(above) != 1:
        print(f"STOP: {len(above)} commits sit above {base}, and a landing pushes one")
        return None
    head = commit_ids(change)[0]
    created = ""
    try:
        capture("gh", "auth", "switch", "--hostname", "github.com", "--user", push_as)
        if login() != push_as:
            print(f"STOP: gh runs as {login()}, not as {push_as}")
            return None
        capture("jj", "bookmark", "set", branch, "--allow-backwards", "-r", change)
        capture("jj", "git", "push", "-b", branch)
        if pull:
            opened = capture(
                "gh",
                "pr",
                "create",
                "--repo",
                repo,
                "--base",
                base,
                "--head",
                branch,
                *pull,
            )
            created = opened.stdout.strip().splitlines()[-1]
    finally:
        capture("gh", "auth", "switch", "--hostname", "github.com", "--user", start)
    remote = capture(
        "gh", "api", f"repos/{repo}/git/ref/heads/{branch}", "--jq", ".object.sha"
    ).stdout.strip()
    if remote != head:
        print(
            f"STOP: the remote head {remote[:12]} is not the local commit {head[:12]}"
        )
        return None
    print(f"pushed {branch} as {push_as}: {head}")
    if created:
        print("pull: " + created)
    return head


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Push one commit as a branch under a chosen gh identity,"
        " then open its pull request under the same identity."
    )
    parser.add_argument("--repo", required=True, help="owner/name")
    parser.add_argument("--branch", required=True)
    parser.add_argument("--push-as", required=True, help="gh account that pushes")
    parser.add_argument("--change", default="@")
    parser.add_argument("--base", default="main")
    parser.add_argument("--title", help="title of the pull request to open")
    parser.add_argument("--body-file", help="body of the pull request to open")
    parser.add_argument(
        "--ready", action="store_true", help="open ready instead of as a draft"
    )
    parser.add_argument("--label", action="append", default=[])
    parser.add_argument("--assignee")
    args = parser.parse_args(argv)
    if args.title and not args.body_file:
        parser.error("--title needs --body-file")
    pull = (
        [
            "--title",
            args.title,
            "--body-file",
            args.body_file,
            *([] if args.ready else ["--draft"]),
            *[part for label in args.label for part in ("--label", label)],
            *(["--assignee", args.assignee] if args.assignee else []),
        ]
        if args.title
        else []
    )
    try:
        pushed = push(
            args.repo, args.branch, args.change, args.base, args.push_as, pull
        )
        return 0 if pushed else 1
    except subprocess.CalledProcessError as err:
        print((err.stdout + err.stderr)[-1200:])
        return 1


if __name__ == "__main__":
    sys.exit(main())
