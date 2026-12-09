# cloud-pi-native Discussion Specifics

Load when working in a cloud-pi-native org repo.

## Org identity

- Target repo: `cloud-pi-native/console` — **Issues disabled, Discussions
  active** (the inverse of the shikanime layout); GraphQL examples use
  `repository(owner: "cloud-pi-native", name: "console")`.
- Artifact language: **français** — discussion bodies, sections, and comments
  follow the French house structure (`## Contexte`, open-question sections,
  `## PR liée` with a `#NNNN` link, not a raw URL).
- Categories: `General` (défaut pour une ouverture), `Ideas`.
- Links: full URL or `owner/repo#N` for cross-repo refs; bare `#N` links only
  within console.
- A discussion is an **ouverture** (contexte + questions ouvertes), never
  « Décision attendue » / « Définition du fini » (issue scope); lifecycle
  discussion → issue → issue comments → PR.

## Org-level surface

- `cloud-pi-native/.github` has `has_discussions: false` (probed
  2026-12-09) — unlike the shikanime org, there is **no org-level RFC
  surface** here. Cross-repo / org-level topics go to `console`
  Discussions, `General` category; never propose `.github` as a
  discussion surface in this org.
