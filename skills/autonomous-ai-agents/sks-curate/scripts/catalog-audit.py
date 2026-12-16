"""Audit every tracked skill in a skills catalog repo.

Usage: python catalog-audit.py <repo-root>   (default: current directory)

Checks per skills/<category>/<name>/SKILL.md:
  - frontmatter carries name, description, version
  - name matches the directory
  - description carries a Use when/Use for trigger and stays under 200 chars
  - body carries the execution-ledger line
  - referenced files (references/..., scripts/...) exist in the skill dir
    or resolve in a sibling skill dir (reported as notes, not issues)
  - an evals manifest exists and parses
Prints a JSON report to stdout, a one-line summary to stderr.
"""

import argparse
import json
import re
import sys
from pathlib import Path

parser = argparse.ArgumentParser(
    description="Audit every tracked skill in a skills catalog repo."
)
parser.add_argument("root", nargs="?", default=".", help="repo root (default: .)")
ROOT = Path(parser.parse_args().root)
LEADER_PAT = re.compile(
    r"execution[- ]ledger|execution ledger|todo toolset|todo_list", re.I
)
USE_PAT = re.compile(r"Use when|Use for", re.I)
REF_PAT = re.compile(
    r"(?:references|scripts|templates|assets|evals)/[\w\-./]+\.(?:md|py|ya?ml|json)"
)


def frontmatter(text):
    if not text.startswith("---"):
        return {}
    end = text.find("\n---", 3)
    if end < 0:
        return {}
    return {"raw": text[4:end], "len": end}


skill_md_files = sorted(ROOT.glob("skills/*/*/SKILL.md"))

# relpath (e.g. references/x.md) -> owning skill dirs, across the whole tree
index = {}
for skill_md in skill_md_files:
    d = skill_md.parent
    for f in d.rglob("*"):
        if f.is_file():
            index.setdefault(str(f.relative_to(d)), []).append(str(d.relative_to(ROOT)))

report = []
for skill_md in skill_md_files:
    d = skill_md.parent
    name = d.name
    text = skill_md.read_text()
    fm = frontmatter(text)
    body = text[fm["len"] :] if fm else text
    issues, notes = [], []
    fmraw = fm.get("raw", "")
    for field in ("name", "description", "version"):
        if not re.search(rf"^{field}:", fmraw, re.M):
            issues.append(f"missing frontmatter field: {field}")
    m = re.search(r"^name:\s*(.+)$", fmraw, re.M)
    if m and m.group(1).strip() != name:
        issues.append(f"name '{m.group(1).strip()}' != dir '{name}'")
    m = re.search(r"^description:\s*\n?\s*\"?(.*?)\"?\s*$", fmraw, re.M | re.S)
    if m:
        desc = re.sub(r"\s+", " ", m.group(1)).strip()
        if not USE_PAT.search(desc):
            issues.append("description lacks Use when/Use for trigger")
        if len(desc) > 200:
            issues.append(f"description {len(desc)} chars > 200")
    if not LEADER_PAT.search(body):
        issues.append("no execution-ledger line in body")
    for rf in sorted(set(REF_PAT.findall(body))):
        if (d / rf).exists() or (ROOT / "skills" / rf).exists():
            continue
        owners = index.get(rf, [])
        if owners:
            notes.append(f"cross-skill reference {rf} -> {'; '.join(owners)}")
        else:
            # can still be a quoted progressive-disclosure example; classify by hand
            issues.append(f"referenced file missing: {rf}")
    evals = [p for p in sorted(d.rglob("*.json")) if "evals" in str(p.relative_to(d))]
    if not evals:
        issues.append("no evals manifest")
    for e in evals:
        try:
            json.loads(e.read_text())
        except Exception as exc:
            issues.append(f"eval manifest unparseable {e.name}: {exc}")
    report.append(
        {
            "skill": name,
            "dir": str(d.relative_to(ROOT)),
            "lines": text.count("\n") + 1,
            "issues": issues,
            "notes": notes,
        }
    )

print(json.dumps(report, indent=1))
bad = [r for r in report if r["issues"]]
print(
    f"\n{len(report)} skills audited, {len(bad)} with issues, "
    f"{sum(len(r['notes']) for r in report)} cross-skill notes",
    file=sys.stderr,
)
