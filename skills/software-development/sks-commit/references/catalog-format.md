# Committing catalog files

Load it when the commit touches a catalog `SKILL.md`, a plugin or a script.

## Markdown and the formatter gate

Catalog `SKILL.md` files are gated by `nix fmt` under MD013 at 80 columns, the
exception to the never-format rule that `sks-edit` states for GitHub bodies.
When an edit changes a line's length:

- Rewrap the WHOLE paragraph in one pass, each line under 80 by character
  count. Moving the overflow one word onto the next line only relocates the
  MD013 violation; the gate reports only the first overlong line per run.
- `--fail-on-change` reports a bare `formatting failures detected` with no
  file or line. Run `nix fmt <file>` per file and read the `rumdl-check` block
  for the `file:line:col`: it is the real message.
- Hand-wrapping is for reverting to a known-good form only. For new text, run
  `nix fmt <file>` first and edit the result, so the gate is green before the
  commit rather than after three rounds.
- Reverting a rule edit means restoring the ORIGINAL wrapping too: the bare
  form of a sentence was wrapped differently from its qualified form, and
  pasting the old words with the new line breaks fails the gate.
- Read the formatted diff before staging. A formatter that meets a list or a
  code fence at the wrong indentation reflows it into prose, and the gate
  stays green.

## Plugins and scripts

A partial revert that removes a variable leaves its other uses behind: the
diff shows the removal but the success path still names it. Run the runnable
check against the LIVE store before pushing, with a case for every branch the
revert touched. A passing lint does not catch a `NameError` on the hit path.
