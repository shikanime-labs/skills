# Finding Format

Format rules for review findings. Load before posting findings.

One line per finding: `<file>:L<line>: <severity>: <problem>. <fix>.` Keep the
exact line and exact symbol name in backticks, and a concrete fix, not
"consider refactoring". Drop restating what the line does, hedging ("perhaps"),
and throat-clearing. If the fix is not obvious from the problem, add the why.
Cite the full URL of a related issue when it confirms or contradicts the
finding. Full paragraphs only for security/architecture findings; resume the
one-line format after.
