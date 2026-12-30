# Harness gaps

What this catalog does only because a harness does not do it yet. One line per
gap. Read this file when a harness is upgraded: when a gap has closed, delete
the text that fills it, then delete its line.

Checked on 2026-12-30 against Claude Code's published docs, the Hermes Agent
docs, Mistral Vibe 3.2.9 and dsh 0.4.1-alpha.1. The settings were read, not
tried.

| Harness | What is missing | Filled by | Closes when |
| --- | --- | --- | --- |
| Claude Code | Project cloud threads do not load a repo's hooks, permission rules or `env` | commit and push rules in `sks-commit` and `sks-harness` | threads load `.claude/settings.json` |
| Hermes | `worktree: true` covers CLI sessions only | `sks-harness` `references/worktree.md` | gateway and scheduled sessions get one too |
| Hermes | No setting found for the co-author trailer | trailer rule in `sks-commit` | a setting writes it |
| Hermes | `user-invocable` is ignored, so every skill is a command | none | it honors the key |
| Hermes | Descriptions are cut to 60 characters in the skill index unless `skills.index_desc_limit` raises it | trigger words first, `docs/authoring-practices.md` | the default shows a full description |
| Mistral Vibe | Its own co-author line can only be turned on or off | trailer rule in `sks-commit` | the text can be set |
| Mistral Vibe | PR auto-fix, auto-merge and archive after merge are experimental, and Desktop only | `sks-autopilot` `references/vibe.md` | they are stable |
| dsh | Worktree tools are experimental, and start from `HEAD` by default | `sks-harness` `references/worktree.md` | they start from the remote branch |

Rules that hold on every harness are not gaps. They are Shikanime's conventions
or corrections to what a model assumes, and they stay in the skill body.
