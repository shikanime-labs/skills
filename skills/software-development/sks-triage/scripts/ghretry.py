#!/usr/bin/env python3
"""ghretry.py OUTFILE gh-args... — run gh with retries against transport flakes.

Success: gh stdout lands in OUTFILE, exit 0. Exhausted: last stderr printed
to stderr, exit 1 — never silent.
"""

import argparse
import subprocess
import sys
import time


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="ghretry.py",
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("out", help="file that receives gh stdout on success")
    parser.add_argument(
        "gh_args", nargs=argparse.REMAINDER, metavar="gh-args", help="the gh invocation"
    )
    args = parser.parse_args(argv)
    if not args.gh_args:
        parser.error("gh-args is required")
    err = b""
    for attempt in range(1, 7):
        proc = subprocess.run(["gh", *args.gh_args], check=False, capture_output=True)
        if proc.returncode == 0:
            with open(args.out, "wb") as f:
                f.write(proc.stdout)
            return 0
        err = proc.stderr
        time.sleep(attempt * 2)
    sys.stderr.buffer.write(err)
    return 1


if __name__ == "__main__":
    sys.exit(main())
