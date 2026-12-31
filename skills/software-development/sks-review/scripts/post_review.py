#!/usr/bin/env python3
"""Post one pull request review, and nothing else.

Usage: post_review.py OWNER/REPO NUMBER FILE
"""

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

REPOSITORY = re.compile(r"(?:shikanime-labs|shikanime-studio)/(?!\.+$)[A-Za-z0-9._-]+")
NUMBER = re.compile(r"[1-9][0-9]*")
COMMIT = re.compile(r"[0-9a-f]{40}")
EVENTS = {"APPROVE", "COMMENT", "REQUEST_CHANGES"}
FIELDS = {"body", "comments", "commit_id", "event"}


def matching(pattern, meaning):
    def check(value):
        if not pattern.fullmatch(value):
            raise argparse.ArgumentTypeError(f"{value!r} is not {meaning}")
        return value

    return check


def review(path):
    try:
        payload = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise argparse.ArgumentTypeError(f"cannot read {path}: {error}") from error
    if not isinstance(payload, dict) or not payload.keys() <= FIELDS:
        raise argparse.ArgumentTypeError(f"only {', '.join(sorted(FIELDS))} may be set")
    if payload.get("event") not in EVENTS:
        raise argparse.ArgumentTypeError(f"event must be one of {sorted(EVENTS)}")
    if not COMMIT.fullmatch(str(payload.get("commit_id"))):
        raise argparse.ArgumentTypeError("commit_id must be the full head sha")
    return payload


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("repository", type=matching(REPOSITORY, "one of our repos"))
    parser.add_argument("number", type=matching(NUMBER, "a pull request number"))
    parser.add_argument("review", type=review, metavar="file")
    args = parser.parse_args(argv)
    endpoint = f"repos/{args.repository}/pulls/{args.number}/reviews"
    return subprocess.run(
        [
            "gh",
            "api",
            "--method",
            "POST",
            endpoint,
            "--input",
            "-",
            "--jq",
            ".html_url",
        ],
        check=False,
        input=json.dumps(args.review),
        text=True,
    ).returncode


if __name__ == "__main__":
    sys.exit(main())
