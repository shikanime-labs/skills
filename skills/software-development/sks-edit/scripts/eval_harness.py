"""Shared harness for synthetic-reproduction evals.

Owned by the sks-edit skill topic (the skill-creator toolchain). A
per-surface runner imports fail/stage/passed/load_sweep/run_sweep from
here and keeps only its fixtures, synthetic targets, and assertions.
"""

import importlib.util
import subprocess
import sys


def fail(message):
    print(f"FAIL: {message}")
    sys.exit(1)


def stage(number, title):
    print(f"== eval stage {number}: {title} ==")


def passed(message):
    print(f"EVAL PASS: {message}")


def load_sweep(path):
    spec = importlib.util.spec_from_file_location("sweep", str(path))
    assert spec is not None and spec.loader is not None, path
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def run_sweep(sweep, py, state, out_path, *, merge_stderr=False):
    with open(out_path, "w") as handle:
        subprocess.run(
            [py, str(sweep), "--state", state, "--dry-run"],
            stdout=handle,
            stderr=subprocess.STDOUT if merge_stderr else None,
            check=True,
        )
    with open(out_path) as handle:
        return handle.read()
