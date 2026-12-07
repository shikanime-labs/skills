# Fallback PR Body (Machines-Class Repos)

Use when the template probe finds no template at repo, org, and docs
level. Fill every field, keep the order, keep the prose under ~15 lines.

## Rules

Rules baked into the shape:

- One subject per PR; `Closes #N` resolves exactly one issue.
- Evidence fences paste REAL gate output captured from your own run,
  never a paraphrase or an elided-looking line — a fabricated gate line
  defeats the block.
- `Related:` carries all sibling refs comma-separated under one label;
  standalone `#N` refs render rich, do not substitute bare URLs.
- No parenthetical asides; exactly one org co-author trailer (see
  `references/github-text-shikanime.md`).

## Template

---

Closes #<issue>

<One paragraph, conclusion first: what changed, why it is the right
shape. Cite the upstream default or consumer fact that pins any value
the diff sets.>

<Optional one-sentence note when the commit folds in mechanical changes
(sorts, fmt passes): state what was folded and paste the value-identity
proof, e.g. a rendered-config deep-compare verdict.>

Evidence — gates on head `<head sha>`:

```text
$ nix eval --raw .#<first gate path>
<real pasted output>
$ nix eval --raw .#<second gate path>
<real pasted output>
```

Related: #<related issue>, #<related PR>

Co-authored-by: Automata <automata@shikanime.studio>
