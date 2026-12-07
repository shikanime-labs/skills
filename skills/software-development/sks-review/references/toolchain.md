# Toolchain

No shipped scripts: verification and eval staging are documented
procedures. Run them inline (a heredoc or a scratch file) and
clean up after (`## Cleanup` below).

## Topic verification

Before shipping a topic change in a knowledge-base skill:

1. `nix flake check` from the repo root (treefmt runs rumdl
   over the tree), or `uvx rumdl check references/<topic>.md`
   for the single topic file.
2. Eval schema: `evals/<topic>.json` parses, `skill_name` equals
   the base skill frontmatter `name` (which equals its
   directory), entry ids are unique, and prompt,
   expected_output, and assertions are non-empty.
3. Pointer resolution: every backticked
   `references|scripts|evals/...` path in the topic file exists
   on disk. Skip placeholders containing `<` or `*`, and pointers
   attributed to another skill (`sks-dev`'s `references/...` is
   that skill's own check).
4. Contrastive pass over the unchanged assertion set (next
   section) when the body restructured.

## Contrastive grading

Assertions are judge-graded by design; literal containment is
only a regression detector between revisions. An assertion
holds when every content word of four or more letters (minus
stopwords) appears in the body lowercased, code spans verbatim.
Inline snippet:

```python
import re

STOPWORDS = {
    "body",
    "frontmatter",
    "mentions",
    "contains",
    "word",
    "requires",
    "keeps",
    "yaml",
    "parses",
    "heading",
    "starts",
    "characters",
    "description",
    "license",
    "field",
    "equals",
    "least",
    "during",
    "still",
    "also",
    "must",
    "should",
    "every",
    "only",
    "never",
    "presents",
    "mines",
    "delegates",
    "merges",
    "lands",
    "ranks",
    "treats",
    "names",
    "states",
    "routes",
    "frames",
    "forbids",
    "distinguishes",
    "restricts",
    "refreshing",
    "reporting",
    "along",
    "into",
    "using",
    "same",
    "other",
    "first",
    "last",
    "more",
    "most",
    "less",
    "much",
    "many",
    "some",
    "will",
    "would",
    "than",
    "then",
    "when",
    "while",
    "where",
    "which",
    "them",
    "they",
    "their",
    "there",
    "those",
    "these",
    "have",
    "has",
    "been",
    "being",
    "were",
    "with",
    "that",
    "this",
    "from",
    "over",}

def content_words(text):
    return {w.lower() for w in re.findall(r"[a-zA-Z]{4,}", text)
            if w.lower() not in STOPWORDS}

def grade(body, assertion):
    return content_words(assertion) <= content_words(body)
```

Quoted literals in an assertion grade as verbatim substrings
of the lowercased body instead of content words.

Extract the old body (`jj file show -r <rev> <path>`), grade
both sides with the unchanged assertion set, and fix the body
on any true-to-false flip before shipping.

## Staged fixture evals

Write the eval as one python invocation:

- Stage banners (`== eval stage N: ... ==`); a failed check
  prints `FAIL:` and exits non-zero; success prints one
  `EVAL PASS: ...` line.
- Fixtures in a temp dir (`tempfile.mkdtemp`), removed in a
  `finally` block (`shutil.rmtree`).
- Import the tool under test in-process where useful:
  `importlib.util.spec_from_file_location` + `exec_module`.
- Offline fixtures first; live stages only where the surface
  demands them, with every seeded object deleted in the same
  run (see Cleanup).

Assertions stay per-surface in `evals/<topic>.json`; the staged
run asserts the same behaviours the json names.

## Cleanup

After any verification or eval run:

- Remove `__pycache__` dirs the run created
  (`find skills -name __pycache__ -type d`).
- Delete scratch state and import files the run wrote under
  the temp dir.
- Delete seeded cluster objects (certificates, pods, secrets)
  the eval created; verify absence, do not assume cleanup ran.
- The tree ends clean: `jj status` shows only intended changes.
