# Cleanup

Resources a review leaves behind, and their removal.

## Scratch checkouts

Unattended org-repo reviews clone a fresh uniquely-named
scratch checkout (`references/unattended-pr-fetch.md`). Remove
the directory after posting (`rm -rf <scratch-dir>`); the
cloned head ref goes with it. Local reviews create no checkout.

## Review scratch files

Diff dumps and delegated-reviewer inputs live in `/tmp` or the
scratch dir. Remove the ones this review created once the
review is posted and read back. Posted comments and reviews
are records on the PR, never cleanup targets.
