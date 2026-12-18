#!/usr/bin/env python3
"""Watch one GitHub surface to a terminal state, bounded.

Polls the gh CLI for a pull request, check run, or issue until it
reaches the requested terminal state. One line per state change on
stdout. Exit codes: 0 terminal success, 1 terminal failure, 2 timeout,
3 usage error.
"""

import argparse
import json
import subprocess
import sys
import time

TERMINALS = {
    "pr": {"success": ["MERGED"], "failure": ["CLOSED"]},
    "run": {"success": ["completed"], "failure": []},
    "issue": {"success": ["CLOSED"], "failure": []},
}

TERMINAL_SUCCESS_EXIT = 0
TERMINAL_FAILURE_EXIT = 1
TIMEOUT_EXIT = 2
USAGE_EXIT = 3


def gh(*args):
    return subprocess.run(
        ["gh"] + list(args), capture_output=True, text=True, check=True
    ).stdout


def fetch(kind, repo, target):
    if kind == "pr":
        out = gh("pr", "view", target, "-R", repo, "--json", "state")
        return json.loads(out)["state"]
    if kind == "run":
        out = gh(
            "run", "view", target, "-R", repo, "--json", "status", "conclusion"
        )
        d = json.loads(out)
        if d["status"] != "completed":
            return "RUNNING"
        return "SUCCESS" if d["conclusion"] == "success" else "FAILED"
    out = gh("issue", "view", target, "-R", repo, "--json", "state")
    return json.loads(out)["state"]


def terminal(kind, state, until):
    """Return 'success', 'failure', or None for a polled state."""
    if until and state == until:
        return "success"
    if state in TERMINALS[kind]["success"]:
        return "success"
    if state in TERMINALS[kind]["failure"]:
        return "failure"
    if kind == "run" and state == "FAILED":
        return "failure"
    return None


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("repo", help="OWNER/REPO")
    kind = ap.add_mutually_exclusive_group(required=True)
    kind.add_argument("--pr", help="pull request number")
    kind.add_argument("--run", help="check run id")
    kind.add_argument("--issue", help="issue number")
    ap.add_argument(
        "--until",
        help="also treat this exact state as terminal success",
    )
    ap.add_argument("--interval", type=int, default=30)
    ap.add_argument("--timeout", type=int, default=1800)
    args = ap.parse_args()

    kind = "pr" if args.pr else "run" if args.run else "issue"
    target = args.pr or args.run or args.issue
    deadline = time.monotonic() + args.timeout
    last = None
    while True:
        try:
            state = fetch(kind, repo=args.repo, target=target)
        except subprocess.CalledProcessError as e:
            print(f"WATCH fetch-failed {e.stderr.strip()[:120]}", flush=True)
            if time.monotonic() >= deadline:
                sys.exit(TIMEOUT_EXIT)
            time.sleep(args.interval)
            continue
        if state != last:
            print(f"WATCH {target} {state}", flush=True)
            last = state
        verdict = terminal(kind, state, args.until)
        if verdict == "success":
            sys.exit(TERMINAL_SUCCESS_EXIT)
        if verdict == "failure":
            sys.exit(TERMINAL_FAILURE_EXIT)
        if time.monotonic() >= deadline:
            print(f"WATCH timeout {target} {state}", flush=True)
            sys.exit(TIMEOUT_EXIT)
        time.sleep(args.interval)


if __name__ == "__main__":
    main()
