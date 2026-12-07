"""Deterministic verification for one sks-edit topic.

Owned by the sks-edit skill topic (the skill-creator toolchain). Checks
what can be checked without a judge: the topic eval file is well-formed
and names the base skill, every entry carries prompt/expected_output/
assertions, assertions are unique, and every own-skill path pointer in
the topic body and its detail files resolves on disk.
"""

import json
import re
import sys
from pathlib import Path

POINTER_RE = re.compile(r"`((?:references|scripts|evals)/[A-Za-z0-9_./-]+)`")
# generic authoring examples that name no real file (skill topic teaches
# the shape with placeholders)
GENERIC_POINTERS = {
    "references/x.md",
    "references/trigger-evals.md",
    "evals/run-eval.sh",
}
ATTRIBUTED_RE = re.compile(r"`sks-[a-z0-9-]+`(?:'s)?\s*$")


def frontmatter_name(skill_md):
    text = skill_md.read_text()
    m = re.search(r"(?m)^name: (.+)$", text)
    return m.group(1).strip().strip('"') if m else None


def main(argv):
    skill_root = Path(argv[1])
    topic = argv[2]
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
    topic_files += sorted((skill_root / "references").glob(f"{topic}-*.md"))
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
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
