# Record What Changed and What Was Learned

The closing step of every unit of work. Read this when a work loop
(`sks-dev`, `sks-iterate`, `sks-maintenance`, `sks-autopilot`,
`sks-coordinate`) reaches it, so that the next person or agent can do the same
work without this session. A unit without this step is not done.

Do it twice, and keep each pass short: before the pull request opens, so the
update is in the same diff, and once more when the result is known, because
landing and the running system teach things too.

## 1. Update the docs

Ask what a reader of the docs would now get wrong. Then update, in the same
pull request:

| The unit changed | Update |
| --- | --- |
| behavior, an option, a command, an address | the page in `docs/` or the `README.md` that states it |
| how something is run, checked or repaired | the runbook in `docs/` |
| a choice between real alternatives | a decision record, once the user agrees (`references/adr.md`) |
| nothing a reader relies on | nothing |

Search for the old name or value to find the pages. When it is a count or a
version that the reader does not need, take it out instead of raising it.
Update the ones they do need, such as a limit or a minimum version
(`references/governance.md`). Fix a page that is wrong; do not add a second page
beside it. A wiki that indexes `docs/` follows after the merge.

## 2. Record the lesson

A lesson is something that would have saved time or prevented a mistake, and
that the code, the history and the docs do not already say. Typical signs: a
step failed for a reason you did not expect, the user corrected you, a check
passed and the result was still wrong, or you had to work out a procedure.

Write it as an instruction with its reason: when you see X, do Y, because Z.
Then pick one home:

| The lesson holds for | Home | How |
| --- | --- | --- |
| this repository | the matching skill in its `.agents/skills/` | same pull request |
| several repositories, or the way of working | the shared skill catalog | its own small pull request, per `sks-curate` |
| no repository: research, a comparison, a source or a decision worth finding again | the knowledge base | per `references/knowledge.md` |
| this machine, account or person only | the memory of the harness | never a repository |
| this one event | the issue or the pull request | a comment |

- Change the line that was wrong or missing. Add a new skill only when no
  existing one owns the job.
- Keep it short enough for a small model: exact commands, a stop condition, no
  story about the session.
- A repository without `.agents/skills/` gets its first skill only when the
  lesson describes a job that will come back. Copy the layout and
  the names from a sibling repository of the same organization.
- An outside source, such as an article or a manual, goes in the knowledge base.
  Only one that should change how agents work goes through the learning path of
  `sks-curate`.

## 3. Say what you did

End the unit with one line in its report or pull request:

```text
Recorded: <docs page, skill or note, linked>, or nothing, because <reason>
```

"Nothing" is a good answer for a routine unit. An empty answer is not.

## Limits

- Before writing to a public repository, remove names of private repositories,
  personal data, secret values, incident details and open weaknesses. When the
  lesson makes no sense without them, keep it in the knowledge base or in memory,
  and never put a secret in either.
- Record what was checked, not what was guessed.
- Recording never approves anything. The change is reviewed and merged like any
  other, and an unattended run opens it for review.
- One lesson, one home. Link to it from elsewhere.
