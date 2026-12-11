#!/usr/bin/env python3
"""Land one pull request: read its gates, squash-merge it pinned to its
signed head, prove the landed tree, then delete the branch."""

import argparse
import json
import re
import subprocess
import sys

QUERY = (
    "query($owner:String!,$name:String!,$number:Int!){"
    "repository(owner:$owner,name:$name){pullRequest(number:$number){"
    "reviewDecision reviewThreads(first:50){nodes{isResolved}}}}}"
)
TRAILERS = ("Signed-off-by:", "Co-authored-by:")


def capture(*cmd, check=True):
    return subprocess.run(list(cmd), check=check, capture_output=True, text=True)


def ask(*cmd):
    """Run one gh api call and return its parsed answer."""
    return json.loads(capture(*cmd).stdout)


def pull(repo, number):
    return ask("gh", "api", f"repos/{repo}/pulls/{number}")


def failed_gates(repo, number, head):
    """Return the gates the pull request fails against the signed head."""
    owner, name = repo.split("/", 1)
    state = pull(repo, number)
    review = ask(
        "gh",
        "api",
        "graphql",
        "-f",
        f"query={QUERY}",
        "-F",
        f"owner={owner}",
        "-F",
        f"name={name}",
        "-F",
        f"number={number}",
    )["data"]["repository"]["pullRequest"]
    runs = ask("gh", "api", f"repos/{repo}/commits/{head}/check-runs?per_page=100")[
        "check_runs"
    ]
    threads = [t for t in review["reviewThreads"]["nodes"] if not t["isResolved"]]
    red = [
        run["name"]
        for run in runs
        if run["status"] != "completed"
        or run["conclusion"] not in ("success", "skipped", "neutral")
    ]
    return [
        text
        for text, failed in (
            (f"the pull request is {state['state']}", state["state"] != "open"),
            ("the pull request is a draft", state["draft"]),
            (
                f"head is {state['head']['sha'][:12]}, not the signed {head[:12]}",
                state["head"]["sha"] != head,
            ),
            (
                f"merge state is {state['mergeable_state']}",
                state["mergeable_state"] != "clean",
            ),
            (
                f"review decision is {review['reviewDecision']}",
                review["reviewDecision"] != "APPROVED",
            ),
            (f"{len(threads)} review threads are unresolved", threads),
            (f"checks are not green: {', '.join(red[:5])}", red),
        )
        if failed
    ]


def land(repo, number, head):
    """Squash-merge pinned to the head, then prove the landed tree."""
    message = capture("git", "show", "-s", "--format=%B", head).stdout.strip()
    state = pull(repo, number)
    if not state["merged"]:
        failed = failed_gates(repo, number, head)
        if failed:
            print("STOP: " + "; ".join(failed))
            return 1
        subject, _, body = message.partition("\n")
        answered = capture(
            "gh",
            "api",
            f"repos/{repo}/pulls/{number}/merge",
            "-X",
            "PUT",
            "-f",
            "merge_method=squash",
            "-f",
            f"sha={head}",
            "-f",
            f"commit_title={subject} (#{number})",
            "-f",
            f"commit_message={body.strip()}",
            check=False,
        )
        if answered.returncode:
            print(
                "STOP: " + " ".join((answered.stdout + answered.stderr).split())[-600:]
            )
            return 1
        state = pull(repo, number)
        if not state["merged"]:
            print("STOP: the merge call returned and the pull request is still open")
            return 1
    squash = state["merge_commit_sha"]
    capture("git", "fetch", "-q", "origin", squash)
    landed, signed = capture(
        "git", "rev-parse", f"{squash}^{{tree}}", f"{head}^{{tree}}"
    ).stdout.split()
    proof = "the landed tree equals the signed tree"
    if landed != signed:
        parent = capture("git", "rev-parse", f"{squash}^").stdout.strip()
        merged = capture(
            "git", "merge-tree", "--write-tree", parent, head, check=False
        ).stdout.split()
        if merged[:1] != [landed]:
            print(
                f"STOP: landed tree {landed[:12]} is neither the signed tree"
                f" nor its merge onto {parent[:12]}"
            )
            return 1
        proof = f"the landed tree equals the signed head merged onto {parent[:12]}"
    kept = ask("gh", "api", f"repos/{repo}/commits/{squash}")["commit"]["message"]
    lost = [
        line
        for line in message.splitlines()
        if line.startswith(TRAILERS) and line not in kept
    ]
    if lost:
        print("DEFECT: the landed message lost " + " | ".join(lost))
        return 1
    print(f"merged #{number} as {squash[:12]}: {proof}")
    return 0


def cleanup(repo, number):
    """Delete the branch of a merged pull request, and read its absence back."""
    state = pull(repo, number)
    branch = state["head"]["ref"]
    if not state["merged"]:
        print(f"STOP: #{number} is not merged, so {branch} stays")
        return 1
    capture("gh", "api", "-X", "DELETE", f"repos/{repo}/git/refs/heads/{branch}")
    gone = capture("gh", "api", f"repos/{repo}/git/ref/heads/{branch}", check=False)
    if "404" not in gone.stderr:
        print(f"STOP: {branch} still exists")
        return 1
    print(f"deleted {branch}")
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("check", "land", "cleanup"))
    parser.add_argument("--repo", required=True, help="owner/name")
    parser.add_argument("--pr", required=True, type=int)
    parser.add_argument("--head", help="full commit id of the signed head")
    args = parser.parse_args(argv)
    if args.action != "cleanup" and not re.fullmatch(r"[0-9a-f]{40}", args.head or ""):
        parser.error(f"{args.action} needs --head as a full commit id")
    try:
        if args.action == "check":
            failed = failed_gates(args.repo, args.pr, args.head)
            print(
                "STOP: " + "; ".join(failed)
                if failed
                else f"#{args.pr} is landable at {args.head[:12]}"
            )
            return 1 if failed else 0
        if args.action == "land":
            return land(args.repo, args.pr, args.head)
        return cleanup(args.repo, args.pr)
    except subprocess.CalledProcessError as err:
        print((err.stdout + err.stderr)[-1200:])
        return 1


if __name__ == "__main__":
    sys.exit(main())
