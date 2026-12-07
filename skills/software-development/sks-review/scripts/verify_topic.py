#!/usr/bin/env python3
"""Verification procedure for one knowledge-base skill topic.

Owned by the sks-review skill (the shared testing toolchain); the
default target skill is sks-edit. The CLI runs, in stages: rumdl over
the topic file, then deterministic checks (topic eval file
well-formed and naming the base skill, entries carrying
prompt/expected_output/assertions, pointers resolving on disk).
With --base it also runs the contrastive probe of the topic body at
that revision against the current body.

Usage: verify_topic.py <topic> [--base <rev>] [--skill <path>]
"""

import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import probe as probe_tool
from eval_harness import fail, passed, stage

POINTER_RE = re.compile(r"`((?:references|scripts|evals)/[A-Za-z0-9_./-]+)`")
# generic authoring examples that name no real file (skill topic teaches
# the shape with placeholders)
GENERIC_POINTERS = {
    "references/x.md",
    "references/trigger-evals.md",
}
ATTRIBUTED_RE = re.compile(r"`sks-[a-z0-9-]+`(?:'s)?\s*$")


def frontmatter_name(skill_md):
    text = skill_md.read_text()
    m = re.search(r"(?m)^name: (.+)$", text)
    return m.group(1).strip().strip('"') if m else None


def check_topic(skill_root, topic):
    failures = []

    base_name = frontmatter_name(skill_root / "SKILL.md")
    if base_name != skill_root.name:
        failures.append(f"SKILL.md name '{base_name}' != dir '{skill_root.name}'")

    evals_path = skill_root / "evals" / f"{topic}.json"
    try:
        data = json.loads(evals_path.read_text())
    except (OSError, json.JSONDecodeError) as exc:
        failures.append(f"{evals_path.name}: unreadable evals ({exc})")
        data = {"evals": []}
    if data.get("skill_name") != base_name:
        failures.append(
            f"{evals_path.name}: skill_name '{data.get('skill_name')}' != '{base_name}'"
        )
    seen_ids = set()
    for entry in data.get("evals", []):
        eid = entry.get("id")
        if eid in seen_ids:
            failures.append(f"{evals_path.name}: duplicate eval id {eid!r}")
        seen_ids.add(eid)
        for field in ("id", "prompt", "expected_output"):
            if not str(entry.get(field, "")).strip():
                failures.append(f"{evals_path.name} eval {eid!r}: empty {field}")
        assertions = entry.get("assertions") or []
        if not assertions or any(not str(a).strip() for a in assertions):
            failures.append(f"{evals_path.name} eval {eid!r}: no usable assertions")

    topic_files = [skill_root / "references" / f"{topic}.md"]
    checked = 0
    for path in topic_files:
        for line in path.read_text().splitlines():
            for match in POINTER_RE.finditer(line):
                token = match.group(1)
                if "*" in token or "<" in token or token in GENERIC_POINTERS:
                    continue
                if ATTRIBUTED_RE.search(line[: match.start()]):
                    continue
                checked += 1
                if not (skill_root / token).exists():
                    failures.append(f"{path.name}: dangling pointer `{token}`")

    for failure in failures:
        print(f"    FAIL: {failure}")
    print(
        f"verify_topic: topic={topic} evals={len(data.get('evals', []))} "
        f"pointers_checked={checked} failures={len(failures)}"
    )
    return failures


def stage_rumdl(repo_root, skill_root, topic):
    stage(1, "rumdl over topic files")
    files = [f"references/{topic}.md"]
    rumdl = shutil.which("rumdl")
    cmd = [rumdl, "check", *files] if rumdl else ["uvx", "rumdl", "check", *files]
    result = subprocess.run(
        cmd, check=False, cwd=skill_root, capture_output=True, text=True
    )
    print(result.stdout, end="")
    print(result.stderr, end="", file=sys.stderr)
    if result.returncode != 0:
        fail(f"rumdl failed for topic {topic}")


def stage_contrastive(repo_root, skill_root, topic, base_rev):
    stage(3, f"contrastive probe against {base_rev}")
    rel = (skill_root.relative_to(repo_root) / "references" / f"{topic}.md").as_posix()
    result = subprocess.run(
        ["jj", "file", "show", "-r", base_rev, rel], check=False,
        cwd=repo_root,
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        fail(f"cannot read {topic}.md at {base_rev}: {result.stderr.strip()}")
    data = json.loads((skill_root / "evals" / f"{topic}.json").read_text())
    assertions = [a for e in data["evals"] for a in e["assertions"]]
    new_body = (skill_root / "references" / f"{topic}.md").read_text()
    r = probe_tool.probe(result.stdout, new_body, assertions)
    print(
        f"{r['old_pass']}->{r['new_pass']}/{r['assertions']} "
        f"regressions={r['regressions']} gains={r['gains']} verdict={r['verdict']}"
    )
    if r["regressions"]:
        fail(f"contrastive probe regressions vs {base_rev}")


def main(argv):
    if len(argv) < 2:
        print(__doc__)
        return 2
    topic = ""
    base_rev = ""
    skill_arg = ""
    args = iter(argv[1:])
    for arg in args:
        if arg == "--base":
            base_rev = next(args, "")
        elif arg == "--skill":
            skill_arg = next(args, "")
        elif not topic:
            topic = arg
    if not topic:
        print(__doc__)
        return 2
    repo_root = Path(__file__).resolve().parents[4]
    if skill_arg:
        skill_root = Path(skill_arg)
        if not skill_root.is_absolute():
            skill_root = repo_root / skill_root
        skill_root = skill_root.resolve()
    else:
        skill_root = repo_root / "skills/software-development/sks-edit"
    try:
        skill_root.relative_to(repo_root)
    except ValueError:
        fail(f"skill path outside repo: {skill_root}")

    stage_rumdl(repo_root, skill_root, topic)
    stage(2, "eval schema + pointer checks")
    if check_topic(skill_root, topic):
        fail(f"verification checks failed for topic {topic}")
    if base_rev:
        stage_contrastive(repo_root, skill_root, topic, base_rev)
    passed(f"{topic} verified (rumdl clean, eval schema and pointers ok)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
