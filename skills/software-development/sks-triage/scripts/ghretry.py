#!/usr/bin/env python3
"""ghretry.py OUTFILE gh-args... — run gh with retries against transport flakes.

Usage:
    python ghretry.py out.json api "repos/$R/issues/$N" --jq '...'
    python ghretry.py out.json issue edit 3391 --repo R --type Bug

Success: gh stdout lands in OUTFILE, exit 0. Exhausted: last stderr printed
to stderr, exit 1 — never silent. Invoke via `python <path>` (may lack the
execute bit).
"""

import subprocess
import sys
import time


def main() -> int:
    if len(sys.argv) < 3:
        print(__doc__, file=sys.stderr)
        return 2
    out = sys.argv[1]
    gh_args = sys.argv[2:]
    err = b""
    for attempt in range(1, 7):
        proc = subprocess.run(["gh", *gh_args], check=False, capture_output=True)
        if proc.returncode == 0:
            with open(out, "wb") as f:
                f.write(proc.stdout)
            return 0
        err = proc.stderr
        time.sleep(attempt * 2)
    sys.stderr.buffer.write(err)
    return 1


if __name__ == "__main__":
    sys.exit(main())
