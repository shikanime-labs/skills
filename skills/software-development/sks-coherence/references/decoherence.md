# Decoherence Concept

Source: Maevyn, [The Decoherence Trap](https://maevyn.codes/decoherence)
(October 14, 2026). Load this file when the concept needs its full
grounding: selling a recohesion effort up-chain, classifying an
ambiguous debt, or judging whether agent-driven volume is progress.

## Definition

Decoherence: the accumulation of locally valid but mutually
incompatible or redundant models within a system, such that the
cost of change is dominated by translating among those models and
preventing unintended side-effects.

Properties:

- Grows with **change**, not time. A decoherent system left
  untouched for ten years is exactly as decoherent as you left it.
- Self-amplifying: each unit of decoherence raises the cost and
  complexity of the next change, so growth is exponential once
  pressure cuts analysis short.
- Combinatorial with three or more paradigms: A→B, A→C, B→C,
  A→B→C, and so on.

## The Three Debts

- **Infrastructural debt**: plain wear and tear; pipes degrade and
  get replaced with the same material.
- **Technical advancement debt**: the need to migrate because the
  world moved on (new standards, old material unavailable).
- **Decoherence**: debt created by *how* the transition is done.
  By far the worst form, because it is invisible and compounds.

Transition strategies (building-pipes analogy): replace everything
at once (disruptive, complete); replace floor by floor (less
disruptive, pricier); replace as pipes fail (cheapest per repair,
and it is the one that manufactures decoherence).

## Ship of Theseus

Replacing pieces with the same material preserves the design.
There is no designed intermediate between a wooden man-of-war and
a steel destroyer: incremental cross-material transitions produce
a hybrid that is good at neither, and every joint needs an expert
fluent in both systems. The half-finished migration is the
default state of decoherent software.

## The Sweet Spot

From the essay's graph simulation (actors mutating a codebase
graph; coherence factor controls care per change):

- **Above the sweet spot**: every node is forced into existing
  paradigms; slow, but the system stays iterable.
- **In the sweet spot**: a few dominant paradigms with enough
  jitter to adapt; the sustainable operating point.
- **Below the sweet spot**: a precipitous drop-off. Each change
  adds transitions and connection degree, which lengthens the
  context walk of the next change, without bound.

Most companies cycle: decoherence grows until features stall, a
big recohesion effort ships again, the effort is never completed,
focus shifts, and decoherence regrows.

## Evidence

- Harvard study of 718 companies: adopting coding agents raised
  code written by 30% with no measurable increase in finished
  work; PRs took 49% longer to review and nearly twice as many
  were sent back for changes.
- Carnegie Mellon study of OSS projects adopting Cursor
  (arXiv:2511.04427): a velocity jump that did not last, with an
  increase in code complexity that did; the complexity itself
  caused the later slowdown.
- Analysis of 300,000+ AI-authored commits across 6,000+ repos
  (arXiv:2603.28592): about 1 in 11 commits (up to 1 in 7 by
  assistant) introduced at least one quality issue, and nearly a
  quarter of those issues remain in the code.

## Why Agents Do Not Escape It

- Agents map the maze tirelessly, but if complexity grows
  exponentially with change, more compute only pushes the wall
  out a little.
- Agents can navigate a larger maze than humans but cannot back
  out of it; the region beyond is unreachable with all the compute
  on Earth.
- Coherence cannot be measured inside a training bubble: it is
  how well an abstraction holds across contexts and over time,
  which requires real-world round trips. Optimizing only for
  in-bubble metrics (size, speed) produces fast, small,
  completely decoherent software — the Goodhart trap.
- Software is not the textile; it is the textile-machine. Code is
  the production process, not the finished good, so "ship
  inferior volume now, fix it with better models later" adds
  decoherence every cycle instead of wear and tear.

## Ecosystem Lesson

Coherence-building is what advanced the field: Linux unifying the
*nix ecosystem, futures unifying async. The failure mode is
slash-and-burn: rebuilding or forking every dependency and
customizing every piece to solve a short-term problem, discarding
shared coherence each time. Experimentation at the edge is fine;
forgetting that everyone is climbing the same mountain is not.
