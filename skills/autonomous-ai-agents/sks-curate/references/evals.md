# Refreshing Evals

Read this when a rework changes `evals/`.

1. Write the new assertions FIRST, from the old body plus the intended change.
   Assertions written after reading the new body always pass.
2. Pre-check each one with the snippet in `sks-edit` `references/toolchain.md`,
   Contrastive grading, in a script that exits before the write on any miss.
3. Run the contrastive probe: grade the UNCHANGED assertion set over the old
   text (`git show <old-ref>:<path>`) and the new text, and compare. A
   true-to-false flip is a regression: restore the rule, or name it in the PR
   as removed on purpose. On a rename, only assertions that name the old slug
   may flip.
4. Update `expected_output` for each prompt whose behavior changed, then
   JSON-parse the file.

## What trips the literal grader

- Every word of four or more letters outside the stopwords must appear in the
  text, so copy the text's own words. `verdict` does not match `verdicts`.
- A quoted literal must sit on ONE line of the wrapped body.
- A rule that lives in a `references/<file>.md` body grades against THAT file.
- The frame counts too: write "Body: read …", not "Body documents …".
- A new assertion must be false on the old text. That proves the text is new,
  not true: check each command against the binary (`<cmd> --help`, a dry run).
- Assert behavior, not the absence of a string that may appear legitimately,
  such as the skill's own name.

## Editing the JSON

Loading and dumping the file rewrites assertions you never touched. Replace
raw strings instead, asserting exactly one match for each anchor. Start a
multi-edit script with `set -e`, make it safe to run twice, and anchor each
edit on one physical line the formatter cannot rewrap. Renames come first,
because later anchors may quote the renamed text.

Snippets write `__pycache__` into the tree: set `PYTHONDONTWRITEBYTECODE=1`,
and delete the scratch files when the pass closes.
