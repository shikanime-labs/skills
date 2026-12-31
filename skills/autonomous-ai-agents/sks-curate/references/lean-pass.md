# Lean Pass

Make a skill catalog smaller and sharper by removing what does not need a
skill. The curation procedure in `SKILL.md` improves one skill, and
`whole-catalog.md` repairs what the audit flags. This pass questions whether
each rule and each skill should exist at all.

Distilled from the passes that took this catalog from 48 skills to 34 and cut
the code-change skills by 64% (PRs 1036, 1038, 1039, 1074, 1076 and 1077).
No pass ran its evals with an agent, so the word counts are measured and the
effect on agent behavior is not.

## Procedure

1. **Find where the cost is.** Count skills and words (`wc -w`), and run
   `scripts/catalog-audit.py`. When the complaint is tokens or speed, read the
   harness's session records before editing text. In the worst case seen here,
   half the tokens went to automatic reviews that started subagents with no
   step limit. The answer was a cap in the harness settings, not a shorter skill.
   Done when the largest cost has a number and a cause.

2. **Check what each harness does now.** Read the current docs of every harness
   in use, never memory. Record each setting as documented, seen only in the
   code, or tried. Update `docs/harness-gaps.md` with what changed.

3. **Sort every rule** with the four questions in `docs/authoring-practices.md`,
   What a skill is for: setting, skill body, harness file, or delete. Sort a
   sample first when the catalog is large, and call the result an estimate.

4. **Let the user choose the scope.** Show the sorted sample, two or three
   before and after examples, and the families it could start with. Recommend
   the family that loads most often, because both the saving and any mistake
   show up soonest there. One family is one PR. Agreement to one family is not
   agreement to the next.

5. **Fix the structure, then the text.** In this order, so no text is polished
   and then deleted:
   1. Break dependency loops and fold single-step skills into their owner.
      `docs/agent-workflow.md`, Roles and dependencies, says how.
   2. Put a rule that several skills repeat in the lowest skill they all load,
      and the rules of one organization in one file.
   3. Set `role`, and hide what no person starts.
   4. Rewrite the bodies that remain.

6. **Account for every rule you remove.** List each one in the PR with where it
   went: a setting, another file, already known to the model, or no reason to
   exist. Two checks catch what the list misses:
   - Search the whole catalog and `profiles/` for the subject of each rule you
     keep or change. A body can say one thing and its own references the
     opposite: triage was told both to set milestones and never to.
   - A rule that looks arbitrary may be the user's own. Ask before dropping it.

7. **Find who names the skills you remove.** Search the prompts, webhooks, cron
   jobs, profiles and other repositories that call skills by name. Change them
   in their own PRs, and state the merge order. A caller moves to the surviving
   skill first and is deployed, then the old skill goes.

8. **Prove it.** Run the gates in `SKILL.md`, step 5. Try each command you
   wrote or kept, or say that you did not. Say in the PR whether an agent has
   run the new text. Running the evals with an agent costs tokens, so offer it
   and let the user decide.

9. **Ship.** Follow `sks-pr`, then `sks-land` when the user says to merge this
   PR. Read the review comments on the current head before it enters the merge
   queue: PR 1084 was queued with a security finding unread, and merged before
   it could be pulled out.

10. **Update the installed copies.** An update leaves removed skills in place,
    where they still trigger. Read `references/local-copies.md` before you
    overwrite a copy, and confirm that every profile's skill path exists: two
    profiles here had loaded no catalog skill at all, without an error. Then
    let real use show what was lost before you offer the next family.

## Another team's catalog

The method carries over, the conventions do not. Follow that repository's own
instructions for language, commits, approval and merging, run its own checks
instead of the gates in step 8, and keep personal conventions and private
details out. Ask before hiding skills from the menu or
reversing a choice an earlier PR made, because both change how teammates work.
Read the merge method from the branch rules of each repository.

## Pitfalls

- **Fewer words is not the goal.** A gate that prevents data loss or an unsafe
  merge stays, however long it is.
- **A new limit is a guess until measured.** Say so beside the number, or take
  it from recorded runs.
- **Text is not a limit.** A rule that must hold when nobody is watching goes
  in a harness setting or a repository rule.
- **Do not add process to remove process.** No new skill, checklist or report
  unless one of the four questions earns it.
