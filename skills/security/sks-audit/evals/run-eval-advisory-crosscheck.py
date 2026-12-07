#!/usr/bin/env python3
"""Synthetic-reproduction eval for the advisory cross-check sweep.

Offline: builds three synthetic repos (vulnerable pin, safe pin,
no-manifest) plus a synthetic advisory feed, runs the sweep twice in
dry-run, and asserts flagging, clean/sibling verdicts, and stable
dedup identity. Scratch state cleans up on exit.
"""

import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(
    0,
    str(
        Path(__file__).resolve().parents[3]
        / "software-development/sks-review/scripts"
    ),
)
from eval_harness import fail, passed, stage

SWEEP = Path(__file__).resolve().parent.parent / "scripts" / "sweep-advisory-crosscheck.py"
PY = "python3"


def write_json(path, payload):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2) + "\n")


def run_sweep(work, out_name):
    out_path = work / out_name
    result = subprocess.run(
        [
            PY,
            str(SWEEP),
            "--org",
            "eval-org",
            "--local-root",
            str(work / "repos"),
            "--workdir",
            str(work / "clones"),
            "--advisories-file",
            str(work / "advisories.json"),
            "--state",
            str(work / "state.json"),
            "--dry-run",
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    text = result.stdout + result.stderr
    out_path.write_text(text)
    return text


def main() -> int:
    work = Path(tempfile.mkdtemp())
    try:
        write_json(
            work / "repos/vuln-pin/package-lock.json",
            {
                "name": "vuln-pin",
                "lockfileVersion": 3,
                "packages": {
                    "node_modules/lodash": {"version": "4.17.20"},
                    "node_modules/serde-holder": {"version": "1.0.0"},
                },
            },
        )
        write_json(
            work / "repos/safe-pin/package-lock.json",
            {
                "name": "safe-pin",
                "lockfileVersion": 3,
                "packages": {
                    "node_modules/lodash": {"version": "4.17.21"},
                },
            },
        )
        readme = work / "repos/no-manifest/README.md"
        readme.parent.mkdir(parents=True, exist_ok=True)
        readme.write_text("# no deps here\n")
        write_json(
            work / "advisories.json",
            [
                {
                    "ghsa_id": "GHSA-eval-0001",
                    "cve_id": "CVE-0000-0001",
                    "severity": "high",
                    "published_at": "2026-01-01T00:00:00Z",
                    "vulnerabilities": [
                        {
                            "package": {"name": "lodash", "ecosystem": "npm"},
                            "vulnerable_version_range": "< 4.17.21",
                            "first_patched_version": "4.17.21",
                        }
                    ],
                }
            ],
        )

        stage(1, "offline sweep over synthetic repos")
        out = run_sweep(work, "out.txt")
        print(out, end="")

        stage(2, "vulnerable pin flags, safe pin clean, sibling no-manifest")
        finding_lines = [l for l in out.splitlines() if "finding: advisory" in l]
        verdicts = {
            l.split("verdict: ", 1)[1].split()[0]: l
            for l in out.splitlines()
            if "verdict: " in l
        }
        checks = [
            ("status=finding" in out, "no status=finding line"),
            (
                any("vuln-pin lodash@4.17.20" in l for l in finding_lines),
                "vulnerable pin not flagged",
            ),
            (
                any("GHSA-eval-0001" in l for l in finding_lines),
                "finding carries no GHSA id",
            ),
            (
                "status=finding" in verdicts.get("eval-org/vuln-pin", ""),
                "vuln-pin verdict not finding",
            ),
            (
                "status=clean" in verdicts.get("eval-org/safe-pin", ""),
                "safe-pin verdict not clean",
            ),
            (
                "status=no-manifest" in verdicts.get("eval-org/no-manifest", ""),
                "no-manifest verdict not recorded",
            ),
            ("repos enumerated" in out, "completion line missing"),
        ]
        for ok, message in checks:
            if not ok:
                fail(message)

        stage(3, "dedup identity stable across runs, state snapshot")
        if '"last_run"' not in (work / "state.json").read_text():
            fail("state file carries no last_run snapshot")
        out2 = run_sweep(work, "out2.txt")
        if len(finding_lines) != sum(
            1 for l in out2.splitlines() if "finding: advisory" in l
        ):
            fail("finding count unstable across runs")
        if "1 findings" not in out2:
            fail("second sweep summary line missing")
    finally:
        shutil.rmtree(work, ignore_errors=True)
    passed("vulnerable pin flagged, safe pin clean, no-manifest recorded (scratch deleted)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
