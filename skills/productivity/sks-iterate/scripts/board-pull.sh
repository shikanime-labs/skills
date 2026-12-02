#!/usr/bin/env bash
# Usage: board-pull.sh <org-login> <project-number> <out.json>
# Prints "project: <id> <title>" and "cards: N / total M"; one ledger line
# per non-Done card when LEDGER=1. Verify the printed project id/title is the
# board you meant before trusting the cards — project numbers collide across orgs.
# Exit: 0 when every page was read (N == M); 1 query failed; 2 parse failed; 3 partial read.
set -uo pipefail
ORG=${1:?org login}
NUM=${2:?project-number}
OUT=${3:?output json path}

# shellcheck disable=SC2016  # single-quoted: no shell expansion wanted
Q='query($org: String!, $num: Int!, $end: String) {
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
}'

: >"$OUT"
END=""
while :; do
	if [ -z "$END" ]; then
		PAGE=$(gh api graphql -f query="$Q" -F org="$ORG" -F num="$NUM" 2>&1) || {
			printf '%s\n' "$PAGE" >"$OUT"
			echo "QUERY FAILED (first page)"
			exit 1
		}
	else
		PAGE=$(gh api graphql -f query="$Q" -F org="$ORG" -F num="$NUM" -f end="$END" 2>&1) || {
			printf '%s\n' "$PAGE" >"$OUT"
			echo "QUERY FAILED (after=$END)"
			exit 1
		}
	fi
	printf '%s\n' "$PAGE" >>"$OUT"
	NEXT=$(printf '%s' "$PAGE" | python3 -c 'import json,sys; d=json.load(sys.stdin)["data"]["organization"]["projectV2"]["items"]; print(("more " + d["pageInfo"]["endCursor"]) if d["pageInfo"]["hasNextPage"] else "done")' 2>/dev/null) || {
		echo "PARSE FAILED on a page"
		exit 2
	}
	[ "$NEXT" = "done" ] && break
	END=${NEXT#more }
done

python3 - "$OUT" "${LEDGER:-0}" <<'PY'
import json, sys
pages = [json.loads(l) for l in open(sys.argv[1]) if l.strip()]
proj = pages[0]["data"]["organization"]["projectV2"]
print(f"project: {proj['id']} {proj.get('title') or '(untitled)'}")
total = proj["items"]["totalCount"]
items = [n for p in pages for n in p["data"]["organization"]["projectV2"]["items"]["nodes"]]
print(f"cards: {len(items)} / total {total}")
if len(items) != total:
    sys.exit(3)
if sys.argv[2] == "1":
    import subprocess, re
    for it in items:
        st = (it.get("status") or {}).get("name") or "-"
        if st == "Done":
            continue
        c = it.get("content") or {}
        repo = c.get("repository", {}).get("nameWithOwner", "?")
        n = c.get("number")
        body = subprocess.run(["gh", "api", f"repos/{repo}/issues/{n}", "--jq", ".body"], capture_output=True, text=True).stdout
        open_b = len(re.findall(r"^\s*- \[ \]", body, re.M))
        done_b = len(re.findall(r"^\s*- \[x\]", body, re.M | re.I))
        last = subprocess.run(["gh", "api", f"repos/{repo}/issues/{n}/comments?per_page=100", "--jq", ".[-1] | \"[\(.created_at)] \(.user.login): \(.body[0:200])\""], capture_output=True, text=True).stdout.strip()
        print(f"{repo}#{n} [{st}/{(it.get('queue') or {}).get('name', '-')}] boxes={done_b}/{done_b+open_b}\n    last: {(last or '(no comments)').replace(chr(10), ' ')}")
PY
