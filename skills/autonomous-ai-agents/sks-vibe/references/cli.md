# Vibe CLI

The terminal app's own surface: flags and slash commands the Desktop lacks.
Shared config and skill facts live in `SKILL.md`; read this when the
question names the CLI.

## Flags

- `vibe -p` or `--prompt` runs programmatically and never prompts for trust;
  the folder stays untrusted. `--trust` trusts the cwd for the invocation
  only; `--worktree` grants the new worktree trust for the session.
- `--continue` picks among sessions whose `cwd` matches the launch folder;
  `--resume <SESSION_ID>` resolves one by id regardless of folder.
- Interactive mode prompts to trust unknown folders, targeting the closest
  ancestor of the cwd with a `.git` entry.

## Slash commands

`/config`, `/reload`, `/skills`, `/plugins`, `/reload-plugins`, `/mcp`,
`/trusted-folders`, `/model`, `/thinking`, `/log-level`, `/rename`,
`/compact`, `/clear`, `/sessions`, `/voice`. A `/` at the start of the
input opens the menu of commands and skills; a `/word` mid-prompt opens
completion of matching user-invocable skills.

## Other CLI-only surface

- `vibe config schema` prints the JSON schema of every setting for
  validating `config.toml`.
- `vibe update` updates the CLI itself.
- Terminal UI settings and keys: themes, vim keys, mouse capture, `@` file
  completion, the footer.
- Headless runs, `vibe -p`, and subagents get no generated session titles.

## Config reload

`/reload` re-reads `config.toml` in CLI and ACP editor sessions; a failed
reload keeps the old settings, so fix the file. Hooks and agents load only
at startup — restart the app or `/clear`. See `SKILL.md` for the safe
config edit procedure.
