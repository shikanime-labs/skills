# Cleanup

Resources board work creates, and their removal. Items the
board asked for are deliverables; cleanup covers only what
this session added by mistake or as scaffolding.

## Board items

An item added to the wrong project or duplicated during
boarding is removed from the project (`gh project
item-delete`), leaving any underlying issue or PR untouched.
Verify removal on the board before reporting done.

## Draft issues

Placeholder draft issues created while boarding are closed
once the real issue exists, or deleted when they were never
real. A linked issue that carries the work is never a cleanup
target.
