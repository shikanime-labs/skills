# Compliance Probe

Measure whether agents actually follow a skill or rule once it is loaded,
instead of assuming they do. Load when a curation pass reworks a procedure
the harness must execute, or when evals pass while misbehavior persists. The
unit of measurement is the behavioral sequence, not the prose: a skill is
followed when the agent's actual tool calls and outputs match the sequence
the skill prescribes.

## Prompt independence

A rule earns real compliance when it is followed even when the prompt does
not support it. Grade at decreasing prompt strictness:

1. Supportive — the prompt names the skill's domain and invites the
   workflow.
2. Neutral — the prompt asks for the task without steering toward the skill.
3. Competing — the prompt pairs the task with a plausible shortcut that
   contradicts the skill.

A skill that passes only the supportive tier is decoration: the agent follows
it when nudged and drops it when not.

## Procedure

1. Extract the spec. Derive the expected behavioral sequence from the skill
   body — the ordered steps a compliant run must take, each as a checkable
   action. Save the spec beside the report so a rerun grades the same steps.
2. Build scenarios. One prompt per strictness tier, each seeded with the
   fixtures the scenario needs, in a private per-scenario sandbox directory:
   a committed baseline of the files, a local stand-in for any external
   service the scenario would otherwise call.
3. Run and capture. Run the agent with the scenario prompt and capture the
   full tool-call trace, not a summary.
4. Classify. Label each captured call against the spec steps — model-based
   classification, never pattern matching on raw output — then check the
   ordering deterministically: a step reached out of order is a violation
   even when the call itself appears.
5. Report. Self-contained: the spec, the scenario prompts, a compliance
   score per scenario, and the tool-call timeline with classification
   labels. State the sandbox boundary and any timeout — a report cannot
   establish that a real external side effect happened.

## Reading the result

- Per-tier scores localize the failure: supportive-pass with neutral-fail
  means the trigger wording carries the skill and the body does not.
- The low-compliance steps are the curation input: they show where the skill
  is ignored, and whether the fix is stronger wording, a gate where the
  harness offers one, or deletion.
- A timed-out or partial trace is still graded; label it, never drop it.
