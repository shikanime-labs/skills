# Raw-API Merge When gh Stays Dead

## Merge call

When retries AND the DoH proxy both fail, the merge itself is still one REST
call the curl helper can carry — no `gh` required:

```bash
# payload: {"merge_method":"squash","sha":"<head sha>",
#           "commit_title":"<title> (#<n>)","commit_message":"<body>"}
~/scratch/gh-doh.sh PUT "/repos/<org>/<repo>/pulls/<n>/merge" \
  -d @"$HOME/scratch/merge-payload.json"
```

## Wrapper gotchas

The `sha` field is the REST equivalent of `--match-head-commit`: the API
rejects with 409 when the head moved, so freeze the approved head into it.
Wrapper gotchas: `-d @~/file` does NOT tilde-expand after `@` — use
`$HOME/...`; the helper is raw curl, so there is no `--jq` — save the
response to a file and grep it, and responses are pretty-printed so greps
must match the spaced form (`"key": "`), not compact JSON.

## Bypass decision

Check `mergeStateStatus` before escalating to `--admin` on red CI: red
checks that leave the state `UNSTABLE` (not `BLOCKED`) are non-required —
plain merge (no bypass flag, no admin) succeeds. `BLOCKED` is the state
that needs a bypass path.
