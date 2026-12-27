# Shikanime Brief Specifics

Common org rules: `sks-harness` → `references/shikanime.md`.

- Orgs: `shikanime-labs`, `shikanime-studio`, `shikanime-x`; scope boards
  Nishir #4 (infra), Automata #5, Hakurei #7 (`shikanime-studio`);
  `shikanime-x` carries no board.
- Reply identity `yorha-operator` — but the morning brief posts nothing;
  all writes route through the owning skills.
- Cloud-pi-native console repos are in scope only when the operator names
  them (`sks-harness` owns the ecosystem map).
- Noise classes and known-red CI signatures: `sks-triage`'s
  `references/known-noise.md` when present — match before spending a brief
  bullet; when the file is absent, report the calibration gap and classify
  conservatively rather than inventing noise classes.
- Timezone `Europe/Paris`; "overnight" ends at the brief's collection run.
- Board field ids: read from the live board, never from a carried copy
  (`field(name:"Status"){options{id name}}`).
