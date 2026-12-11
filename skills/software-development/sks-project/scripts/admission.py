#!/usr/bin/env python3
"""Admission gate: may this agent take another card on this board?

Counts the board's cards in the active columns (`In progress`, `In review`)
and prints one line: `active=<n> limit=<n> ADMIT` or `... REFUSE`, followed by
one line per active card. The count is board-wide: the assignee is a
participation role, so it does not say who holds a card.

`board-owner` is the login that owns the board, a user or an org. A login
that is both is read as an org; pass `user:<login>` to force the user side.

Exit: 0 admitted; 1 refused; 2 read failed (bad args, API error, partial
read). A failed read prints no verdict, so a missing verdict means no pull.

Costs one GraphQL request per 100 cards (about 1 point each). `gh project
item-list` answers the same question for about 100 points, which rate-limits
the identity the gate runs under.
"""

import argparse
import json
import subprocess
import sys

ACTIVE = ("In progress", "In review")
QUERY = """query($login: String!, $num: Int!, $end: String) {
  OWNER(login: $login) {
    projectV2(number: $num) {
      items(first: 100, after: $end) {
        totalCount
        pageInfo { hasNextPage endCursor }
        nodes {
          status: fieldValueByName(name: "Status") { ... on ProjectV2ItemFieldSingleSelectValue { name } }
          content {
            ... on Issue { number repository { nameWithOwner } }
            ... on PullRequest { number repository { nameWithOwner } }
          }
        }
      }
    }
  }
}"""


def fail(msg: str) -> int:
    print(f"READ FAILED: {msg}", file=sys.stderr)
    return 2


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="admission.py",
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "owner", help="login that owns the board; `user:<login>` forces the user side"
    )
    parser.add_argument("number", help="project number")
    parser.add_argument(
        "limit", type=int, help="admit only below this many active cards"
    )
    parser.add_argument("--json", action="store_true", help="print the verdict as JSON")
    args = parser.parse_args(argv)
    owner, number, limit = args.owner, args.number, args.limit
    scope, _, login = owner.rpartition(":")
    is_user = scope == "user"
    query = QUERY.replace("OWNER", "user" if is_user else "organization")

    cards, end, seen, total = [], None, 0, None
    while True:
        cmd = [
            "gh",
            "api",
            "graphql",
            "-f",
            f"query={query}",
            "-f",
            f"login={login}",
            "-F",
            f"num={number}",
        ]
        if end:
            cmd += ["-f", f"end={end}"]
        r = subprocess.run(cmd, capture_output=True, text=True, check=False)
        if r.returncode != 0:
            return fail(
                r.stderr.strip().splitlines()[0]
                if r.stderr.strip()
                else "gh exited non-zero"
            )
        try:
            data = json.loads(r.stdout)
            items = data["data"]["user" if is_user else "organization"]["projectV2"][
                "items"
            ]
        except (json.JSONDecodeError, KeyError, TypeError):
            return fail(
                "unexpected response shape (board missing under this login, or no access)"
            )
        seen += len(items["nodes"])
        for n in items["nodes"]:
            name = ((n.get("status") or {}).get("name")) or ""
            if name in ACTIVE:
                c = n.get("content") or {}
                cards.append(
                    {
                        "status": name,
                        "repo": (c.get("repository") or {}).get("nameWithOwner"),
                        "number": c.get("number"),
                    }
                )
        total = items["totalCount"]
        if not items["pageInfo"]["hasNextPage"]:
            break
        end = items["pageInfo"]["endCursor"]
    if seen != total:
        return fail(f"partial board read: {seen} of {total}")

    verdict = "REFUSE" if len(cards) >= limit else "ADMIT"
    if args.json:
        print(
            json.dumps(
                {
                    "active": len(cards),
                    "limit": limit,
                    "verdict": verdict,
                    "cards": cards,
                }
            )
        )
    else:
        print(f"active={len(cards)} limit={limit} {verdict}")
        for c in cards:
            print(f"  {c['status']}  {c['repo']}#{c['number']}")
    return 1 if verdict == "REFUSE" else 0


if __name__ == "__main__":
    sys.exit(main())
