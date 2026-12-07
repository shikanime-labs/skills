# Cleanup

Resources one loop iteration creates, and their removal.

## Unit workspaces

Units run through `sks-delegate` or `sks-async` workspaces.
When a unit lands or is abandoned, remove its workspace per
that skill's cleanup (`jj workspace forget` plus `rm -rf` of
the directory). A leftover workspace from a finished unit is
garbage, whatever its name suggests.

## Scratch files and checkouts

Probe scripts and scratch checkouts live in the session scratch
dir. Remove the ones this iteration created once their verdict
is recorded. Never trust a scratch checkout by directory name
when deciding it is yours to delete — confirm from content.
Commits the loop created are deliverables, not cleanup: they
leave through the normal landing path or not at all.
