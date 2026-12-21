# GitHub Gist Commands

The `gh gist` commands and flag semantics the procedure names — create,
edit, delete, search and read-back, plus the pitfalls that are CLI facts.
Not needed at default skill load; read it when creating, refreshing,
deleting or verifying a gist.

## Create the gist

Create the gist from files; it is SECRET by default — never pass `-p`
unless reuse requires discoverability. The trailing capture prints the
new gist's id:

```bash
gh gist create <file>... -d "<what + when to reuse>" | grep -o '[0-9a-f]\{32\}$'
```

There is no `--secret` flag — gists are secret unless `-p`; the
unknown-flag error is the tell you were about to pass a no-op. The
handle in URLs and every subcommand is the full 32-hex id — do not
shorten it.

## Maintain by edit

Maintain by edit, not re-create — the URL is stable:

```bash
gh gist edit <id> -a <file>... -d "<updated description>"
```

`edit -a` renames the file when the name differs — a rename changes the
raw URL any consumer already embeds.

## Delete

Delete when superseded (explicit consent required in agent runs):

```bash
gh gist delete <id> --yes
```

`delete` refuses without `--yes` when stdin is not a TTY — agent runs
must pass it.

## Search is not discovery

`gh search gists` only searches your own gists and takes no `--limit`;
it is not a discovery tool.

## Read-back

```bash
gh gist view <id> --files      # file list matches what you published
```
