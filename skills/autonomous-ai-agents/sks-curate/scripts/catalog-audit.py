"""Audit every tracked skill in a skills catalog repo.

Usage: python catalog-audit.py <repo-root>   (default: current directory)
       python catalog-audit.py --roles <repo-root>

Checks per skills/<category>/<name>/SKILL.md:
  - frontmatter carries name, description, version
  - name matches the directory
  - description carries a Use when/Use for trigger and stays under 200 chars
  - description matches skills.json, package.json and the README row
  - body carries the execution-ledger line
  - body carries When to Use, Pitfalls, Verification and See also (notes)
  - referenced files (references/..., scripts/...) exist in the skill dir
    or resolve in a sibling skill dir (reported as notes, not issues)
  - named sibling skills exist in the catalog (reported as notes)
  - no list was flattened into a paragraph, in the body or a reference
  - no reference tells the reader to load the file they are already in
  - role and depends_on agree with the rest of the catalog
  - only a direct skill is in the slash menu; the others set
    user-invocable: false and load by themselves
  - a step that loads another skill's file declares that skill in depends_on
    (routing sections and the baseline skills are exempt)
  - no skill depends on itself through other skills
  - no org rules file repeats a rule that the common file or another skill has
  - an evals manifest exists and parses
Prints a JSON report to stdout, a one-line summary to stderr.
With --roles, prints the roles and dependencies table instead.
"""

import argparse
import json
import re
import sys
from pathlib import Path

LEADER_PAT = re.compile(
    r"execution[- ]ledger|execution ledger|todo toolset|todo_list", re.I
)
USE_PAT = re.compile(r"Use when|Use for", re.I)
REF_PAT = re.compile(
    r"(?:references|scripts|templates|assets|evals)/[\w\-./]+\.(?:md|py|ya?ml|json)"
)
NAME_PAT = re.compile(r"`((?:sks|cpn)-[a-z][a-z-]*)`")
OWNED_FILE_PAT = re.compile(
    r"\b((?:sks|cpn)-[a-z][a-z-]*)`?(?:'s)?[\s(/]*`?"
    r"((?:references|scripts)/[\w\-./]*\w)"
)
FENCE_PAT = re.compile(r"\s*(?:```|~~~)")
LIST_MARK_PAT = re.compile(r"^\s*(?:[-*]|\d+\.)\s+")
FLAT_PAT = re.compile(r"[.:;)] (?:- |\d{1,2}\. )(?:\*\*|[A-Z`])|\. - \S|[.;)] -$")
SECTIONS = ("When to Use", "Pitfalls", "Verification", "See also")
ROLES = ("direct", "transient", "both")
ROUTING_SECTIONS = ("When to Use", "See also")
BASELINE = ("sks-harness", "sks-task")
ORG_FILES = ("references/shikanime.md", "references/cloud-pi-native.md")
RULE_START_PAT = re.compile(r"\n\s*\n|\n(?=[-*] |\d+\. )")
COPY_MIN_CHARS = 100
ROLES_DOC = "docs/agent-workflow.md"


def split_frontmatter(text):
    if not text.startswith("---"):
        return "", text
    end = text.find("\n---", 3)
    if end < 0:
        return "", text
    return text[4:end], text[end:]


def description_of(fmraw):
    m = re.search(r"^description: *[>|][|+\-]*\n((?:[ \t]+.*\n?)+)", fmraw, re.M)
    if m is None:
        m = re.search(r"^description:\s*\n?\s*\"?(.*?)\"?\s*$", fmraw, re.M | re.S)
    return re.sub(r"\s+", " ", m.group(1)).strip() if m else None


def yaml_list(fmraw, key):
    m = re.search(rf"^ +{key}:\n((?: +- .+\n?)+)", fmraw, re.M)
    return re.findall(r"- (\S+)", m.group(1)) if m else []


def role_of(fmraw):
    m = re.search(r"^  catalog:\n    role: *(\S+)", fmraw, re.M)
    return m.group(1) if m else None


def in_menu(fmraw):
    return not re.search(r"^user-invocable: *false\s*$", fmraw, re.M)


def flattened_lines(text):
    fenced = False
    for number, line in enumerate(text.splitlines(), 1):
        if FENCE_PAT.match(line):
            fenced = not fenced
            continue
        if fenced or line.lstrip().startswith("|"):
            continue
        prose = re.sub(r"`[^`]*`", "`x`", LIST_MARK_PAT.sub("", line))
        if FLAT_PAT.search(prose.rstrip()):
            yield number


def load_manifests(root):
    manifests = {}
    for file, pick in (
        ("skills.json", lambda data: data["skills"]),
        ("package.json", lambda data: data["agents"]["skills"]),
    ):
        path = root / file
        if path.exists():
            entries = pick(json.loads(path.read_text()))
            manifests[file] = {e["name"]: e.get("description") for e in entries}
    readme = root / "README.md"
    if readme.exists():
        rows = re.findall(r"^\| `([\w-]+)` \|.*\| (.+?) \|$", readme.read_text(), re.M)
        if rows:
            manifests["README.md"] = dict(rows)
    return manifests


def load_catalog(root):
    catalog = {}
    for skill_md in sorted(root.glob("skills/*/*/SKILL.md")):
        text = skill_md.read_text()
        fmraw, body = split_frontmatter(text)
        catalog[skill_md.parent.name] = {
            "dir": skill_md.parent,
            "text": text,
            "fm": fmraw,
            "body": body,
            "role": role_of(fmraw),
            "in_menu": in_menu(fmraw),
            "depends_on": yaml_list(fmraw, "depends_on"),
            "related": yaml_list(fmraw, "related_skills"),
        }
    return catalog


def users_of(catalog, name):
    return sorted(other for other, s in catalog.items() if name in s["depends_on"])


def layer_of(catalog, name, path=()):
    """Return 0 for a skill that loads nothing, else one above its highest load."""
    if name in path:
        return 0
    deps = [d for d in catalog[name]["depends_on"] if d in catalog]
    return max((layer_of(catalog, d, (*path, name)) + 1 for d in deps), default=0)


def roles_table(catalog):
    def cell(names):
        return ", ".join(f"`{n}`" for n in names) or "none"

    rows = [
        "| Layer | Skill | Role | Depends on | Used by |",
        "| --- | --- | --- | --- | --- |",
    ]
    layers = {name: layer_of(catalog, name) for name in catalog}
    for name, s in sorted(catalog.items(), key=lambda item: (layers[item[0]], item[0])):
        users = "every skill" if name in BASELINE else cell(users_of(catalog, name))
        rows.append(
            f"| {layers[name]} | `{name}` | {s['role']} "
            f"| {cell(sorted(s['depends_on']))} | {users} |"
        )
    return "\n".join(rows)


def loaded_skills(catalog, name):
    home = catalog[name]["dir"]
    for path in [home / "SKILL.md", *sorted(home.glob("references/**/*.md"))]:
        rel = path.relative_to(home).as_posix()
        for section in re.split(r"^## ", path.read_text(), flags=re.M):
            if section.startswith(ROUTING_SECTIONS):
                continue
            for owner, file in OWNED_FILE_PAT.findall(section):
                if owner in catalog and (catalog[owner]["dir"] / file).exists():
                    yield owner, file, rel


def org_rules(home, file):
    path = home / file
    if not path.exists():
        return []
    blocks = RULE_START_PAT.split(path.read_text())
    rules = [re.sub(r"\s+", " ", block).strip() for block in blocks]
    return [rule for rule in rules if len(rule) >= COPY_MIN_CHARS]


def copied_rules(catalog, name):
    for file in ORG_FILES:
        for rule in org_rules(catalog[name]["dir"], file):
            owners = [
                other
                for other, s in catalog.items()
                if other != name and rule in org_rules(s["dir"], file)
            ]
            if owners:
                yield f"{file} repeats a rule of {', '.join(owners)}: {rule[:60]}"


def loop_through(catalog, name):
    """Return the shortest dependency path from the skill back to itself."""
    paths, seen = [[name]], set()
    while paths:
        path = paths.pop(0)
        for dep in catalog[path[-1]]["depends_on"]:
            if dep == name:
                return [*path, name]
            if dep in catalog and dep not in seen:
                seen.add(dep)
                paths.append([*path, dep])
    return None


def role_issues(catalog, name):
    skill = catalog[name]
    role, depends_on = skill["role"], skill["depends_on"]
    if role is None:
        if any(s["role"] for s in catalog.values()):
            return ["missing metadata.catalog.role"]
        return []
    issues = []
    if role not in ROLES:
        issues.append(f"role '{role}' is not one of {', '.join(ROLES)}")
    elif role == "direct" and not skill["in_menu"]:
        issues.append("role is direct but user-invocable is false")
    elif role != "direct" and skill["in_menu"]:
        issues.append(f"role is {role} but user-invocable: false is missing")
    for dep in depends_on:
        if dep == name:
            issues.append("depends_on names the skill itself")
        elif dep not in catalog:
            issues.append(f"depends_on names an unknown skill: {dep}")
        elif not re.search(rf"\b{dep}\b(?!-)", skill["body"]):
            issues.append(f"depends_on {dep} but the body never names it")
        if dep not in skill["related"]:
            issues.append(f"depends_on {dep} missing from related_skills")
    if name not in BASELINE:
        issues += [
            f"{rel} loads {owner} {file} but depends_on omits {owner}"
            for owner, file, rel in sorted(set(loaded_skills(catalog, name)))
            if owner not in (name, *BASELINE, *depends_on)
        ]
    loop = loop_through(catalog, name)
    if loop and len(loop) > 2:
        issues.append(f"dependency loop: {' -> '.join(loop)}")
    users = users_of(catalog, name)
    if role == "direct" and users:
        issues.append(f"role is direct but {', '.join(users)} depend on it")
    if role in ("transient", "both") and not users and name not in BASELINE:
        issues.append(f"role is {role} but no skill depends on it")
    return issues


def audit_skill(root, name, catalog, manifests, index):
    skill = catalog[name]
    d, body, fmraw = skill["dir"], skill["body"], skill["fm"]
    issues, notes = [], []
    for field in ("name", "description", "version"):
        if not re.search(rf"^{field}:", fmraw, re.M):
            issues.append(f"missing frontmatter field: {field}")
    m = re.search(r"^name:\s*(.+)$", fmraw, re.M)
    if m and m.group(1).strip() != name:
        issues.append(f"name '{m.group(1).strip()}' != dir '{name}'")
    desc = description_of(fmraw)
    if desc is not None:
        if not USE_PAT.search(desc):
            issues.append("description lacks Use when/Use for trigger")
        if len(desc) > 200:
            issues.append(f"description {len(desc)} chars > 200")
        for file, entries in manifests.items():
            if name not in entries:
                issues.append(f"not registered in {file}")
            elif entries[name] is not None and entries[name] != desc:
                issues.append(f"description differs from {file}")
    if not LEADER_PAT.search(body):
        issues.append("no execution-ledger line in body")
    headings = re.findall(r"^## (.+)$", body, re.M)
    notes += [
        f"no '## {s}' section"
        for s in SECTIONS
        if not any(h.startswith(s) for h in headings)
    ]
    issues += [
        f"duplicate section: {h}"
        for h in sorted(set(headings))
        if headings.count(h) > 1
    ]
    for rf in sorted(set(REF_PAT.findall(body))):
        if (d / rf).exists() or (root / "skills" / rf).exists():
            continue
        owners = index.get(rf, [])
        if owners:
            notes.append(f"cross-skill reference {rf} -> {'; '.join(owners)}")
        else:
            issues.append(f"referenced file missing: {rf}")
    for path in [d / "SKILL.md", *sorted(d.glob("references/**/*.md"))]:
        text = path.read_text()
        rel = path.relative_to(d).as_posix()
        issues += [
            f"list flattened into prose: {rel}:{n}" for n in flattened_lines(text)
        ]
        notes += [
            f"unknown skill name in {rel}: {n}"
            for n in sorted(set(NAME_PAT.findall(text)) - catalog.keys())
        ]
        own = re.compile(rf"(?:([\w-]+)`?[\s/`→]*)?`?{re.escape(rel)}`")
        if path.name != "SKILL.md" and any(
            m.group(1) not in catalog for m in own.finditer(text)
        ):
            notes.append(f"reference points at itself: {rel}")
    evals = [p for p in sorted(d.rglob("*.json")) if "evals" in str(p.relative_to(d))]
    if not evals:
        issues.append("no evals manifest")
    for e in evals:
        try:
            json.loads(e.read_text())
        except ValueError as exc:
            issues.append(f"eval manifest unparseable {e.name}: {exc}")
    issues += role_issues(catalog, name)
    issues += copied_rules(catalog, name)
    return {
        "skill": name,
        "dir": str(d.relative_to(root)),
        "lines": skill["text"].count("\n") + 1,
        "issues": issues,
        "notes": notes,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Audit every tracked skill in a skills catalog repo."
    )
    parser.add_argument("root", nargs="?", default=".", help="repo root (default: .)")
    parser.add_argument(
        "--roles", action="store_true", help="print the roles and dependencies table"
    )
    args = parser.parse_args(argv)
    root = Path(args.root)
    catalog = load_catalog(root)
    if args.roles:
        print(roles_table(catalog))
        return 0
    index = {}
    for skill in catalog.values():
        for f in skill["dir"].rglob("*"):
            if f.is_file():
                index.setdefault(str(f.relative_to(skill["dir"])), []).append(
                    str(skill["dir"].relative_to(root))
                )
    manifests = load_manifests(root)
    report = [audit_skill(root, n, catalog, manifests, index) for n in catalog]
    print(json.dumps(report, indent=1))
    bad = [r for r in report if r["issues"]]
    print(
        f"\n{len(report)} skills audited, {len(bad)} with issues, "
        f"{sum(len(r['notes']) for r in report)} notes",
        file=sys.stderr,
    )
    doc = root / ROLES_DOC
    if (
        any(s["role"] for s in catalog.values())
        and doc.exists()
        and roles_table(catalog) not in doc.read_text()
    ):
        print(f"{ROLES_DOC}: roles table is stale, rerun --roles", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
