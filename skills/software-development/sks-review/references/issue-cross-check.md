# Issue Cross-Check

Search syntax for step 1b in `SKILL.md`. Load when running the
issue cross-check.

Search by changed file paths, symbols, and the subject keyphrase
(`gh issue list -R <org>/<repo> --state all --search
"<symbol or path>" --limit 10` — current gh accepts `--state all`;
only if an older gh rejects it, fall back to `gh api
"search/issues?q=repo:<org>/<repo>+<terms>"` or run the list
twice, open then closed, and merge).
