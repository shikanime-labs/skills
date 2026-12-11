#!/usr/bin/env nix-shell
#! nix-shell -i python3 -p python3
"""Pull every page of a Projects V2 board and summarize it.

Prints "project: <id> <title>" and "cards: N / total M"; one ledger line
per non-Done card when LEDGER=1. Verify the printed project id/title is the
board you meant before trusting the cards — project numbers collide across orgs.
Exit: 0 when every page was read (N == M); 1 query failed; 2 parse failed; 3 partial read.
"""

import argparse
import json
import os
import re
import subprocess
import sys

QUERY = """query($org: String!, $num: Int!, $end: String) {
  organization(login: $org) {
    projectV2(number: $num) {
      id title
      items(first: 100, after: $end) {
        totalCount pageInfo { hasNextPage endCursor }
        nodes {
          id
          ... on ProjectV2Item {
            status: fieldValueByName(name: "Status") { ... on ProjectV2ItemFieldSingleSelectValue { name } }
            queue: fieldValueByName(name: "Queue") { ... on ProjectV2ItemFieldSingleSelectValue { name } }
            content {
              ... on Issue { number title state url repository { nameWithOwner } assignees(first:3){nodes{login}} milestone{title} }
              ... on PullRequest { number title state url repository { nameWithOwner } }
            }
          }
        }
      }
    }
  }
}"""


def run(args):
    return subprocess.run(args, capture_output=True, text=True, check=False)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="board-pull.py",
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("org", help="login that owns the board")
    parser.add_argument("num", type=int, help="project number")
    parser.add_argument("out", help="file that receives the pages as JSON")
    args = parser.parse_args(argv)
    org, num, out_path = args.org, args.num, args.out

    pages = []
    end = None
    while True:
        args = [
            "gh",
            "api",
            "graphql",
            "-f",
            f"query={QUERY}",
            "-F",
            f"org={org}",
            "-F",
            f"num={num}",
        ]
        if end:
            args += ["-f", f"end={end}"]
        r = run(args)
        if r.returncode != 0:
            with open(out_path, "w") as f:
                f.write(r.stderr)
            print("QUERY FAILED" + (f" (after={end})" if end else " (first page)"))
            return 1
        try:
            data = json.loads(r.stdout)["data"]["organization"]["projectV2"]
            pages.append(data)
            info = data["items"]["pageInfo"]
        except (json.JSONDecodeError, KeyError):
            print("PARSE FAILED on a page")
            return 2
        if not info["hasNextPage"]:
            break
        end = info["endCursor"]

    with open(out_path, "w") as f:
        json.dump(pages, f)

    proj = pages[0]
    print(f"project: {proj['id']} {proj.get('title') or '(untitled)'}")
    total = proj["items"]["totalCount"]
    items = [n for p in pages for n in p["items"]["nodes"]]
    print(f"cards: {len(items)} / total {total}")
    if len(items) != total:
        return 3

    if os.environ.get("LEDGER") == "1":
        for it in items:
            st = (it.get("status") or {}).get("name") or "-"
            if st == "Done":
                continue
            c = it.get("content") or {}
            repo = (c.get("repository") or {}).get("nameWithOwner", "?")
            n = c.get("number")
            body = run(
                ["gh", "api", f"repos/{repo}/issues/{n}", "--jq", ".body"]
            ).stdout
            open_b = len(re.findall(r"^\s*- \[ \]", body, re.MULTILINE))
            done_b = len(re.findall(r"^\s*- \[x\]", body, re.MULTILINE | re.IGNORECASE))
            last = run(
                [
                    "gh",
                    "api",
                    f"repos/{repo}/issues/{n}/comments?per_page=100",
                    "--jq",
                    '.[-1] | "[\\(.created_at)] \\(.user.login): \\(.body[0:200])"',
                ]
            ).stdout.strip()
            q = (it.get("queue") or {}).get("name", "-")
            print(f"{repo}#{n} [{st}/{q}] boxes={done_b}/{done_b + open_b}")
            print(f"    last: {(last or '(no comments)').replace(chr(10), ' ')}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
