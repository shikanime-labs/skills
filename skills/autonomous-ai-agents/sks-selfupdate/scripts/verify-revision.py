#!/usr/bin/env python3
import argparse
import glob
import json
import os
import re
import subprocess
import sys


def load(path):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def head(path):
    with open(path, encoding="utf-8") as fh:
        return fh.read(400)


def changed_paths(given):
    if given:
        return given
    proc = subprocess.run(
        ["git", "diff", "--name-only"], capture_output=True, text=True, check=True
    )
    return proc.stdout.split()


def rumdl_version():
    try:
        for entry in os.listdir(".rumdl_cache"):
            if re.fullmatch(r"\d+\.\d+\.\d+", entry):
                return entry
    except OSError:
        pass
    return "latest"


def run(cmd):
    proc = subprocess.run(cmd, check=False, capture_output=True, text=True)
    print(("PASS" if proc.returncode == 0 else "FAIL") + " " + " ".join(cmd))
    if proc.returncode:
        print((proc.stdout + proc.stderr)[-1200:])
    return proc.returncode == 0


def compiles(path):
    try:
        with open(path, encoding="utf-8") as fh:
            compile(fh.read(), path, "exec")
    except (OSError, SyntaxError) as err:
        print(f"FAIL compile {path}: {err}")
        return False
    print(f"PASS compile {path}")
    return True


def parses(path):
    try:
        load(path)
    except (OSError, json.JSONDecodeError) as err:
        print(f"FAIL json {path}: {err}")
        return False
    print(f"PASS json {path}")
    return True


def verdict(label, bad):
    print(f"FAIL {label}: {bad}" if bad else f"PASS {label}")
    return not bad


def file_gates(files):
    existing = [f for f in files if os.path.isfile(f)]
    pys = [f for f in existing if f.endswith(".py")]
    mds = [f for f in existing if f.endswith(".md")]
    jsns = [f for f in existing if f.endswith(".json")]
    ok = all([compiles(f) for f in pys] + [parses(f) for f in jsns])
    if pys:
        ok &= run(["uvx", "ruff@latest", "check", *pys])
        ok &= run(["uvx", "ruff@latest", "format", "--check", *pys])
    if mds:
        ok &= run(["uvx", f"rumdl@{rumdl_version()}", "check", *mds])
    return ok


def registry_gates():
    reg = [s for s in load("skills.json")["skills"] if s]
    pkg = load("package.json")["agents"]["skills"]
    skills = glob.glob("skills/*/*/SKILL.md")
    disk = sorted(os.path.basename(os.path.dirname(p)) for p in skills)
    regnames = sorted(s["name"] for s in reg)
    ok = True
    for label, left, right in (
        ("pkg==registry", regnames, sorted(e["name"] for e in pkg)),
        ("registry==disk", regnames, disk),
    ):
        if left == right:
            print(f"PASS {label} ({len(left)})")
        else:
            ok = False
            print(
                f"FAIL {label}: only-left={sorted(set(left) - set(right))} "
                f"only-right={sorted(set(right) - set(left))}"
            )
    ok &= verdict(
        "registry paths -> SKILL.md",
        [
            s["name"]
            for s in reg
            if not os.path.isfile(os.path.join(s["path"], "SKILL.md"))
        ],
    )
    ok &= verdict(
        "frontmatter names",
        [
            p
            for p in skills
            if f"name: {os.path.basename(os.path.dirname(p))}" not in head(p)
        ],
    )
    broken = []
    for path in glob.glob("skills/*/*/evals/evals.json"):
        base = os.path.basename(os.path.dirname(os.path.dirname(path)))
        data = load(path)
        ids = [e.get("id") for e in data.get("evals", [])]
        if data.get("skill_name") != base or len(ids) != len(set(ids)):
            broken.append(base)
    ok &= verdict("evals consistency", broken)
    return ok


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Run the revision gates of this repository over the paths a change"
        " touches."
    )
    parser.add_argument(
        "paths",
        nargs="*",
        help="paths to check. The default is what git diff --name-only lists.",
    )
    args = parser.parse_args(argv)
    ok = file_gates(changed_paths(args.paths))
    ok &= registry_gates()
    print("verdict: " + ("pass" if ok else "fail"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
