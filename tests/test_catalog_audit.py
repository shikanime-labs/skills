import json
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = "autonomous-ai-agents/sks-curate/scripts/catalog-audit.py"
SECTIONS = "\n".join(
    f"## {s}\n\nText.\n" for s in ("When to Use", "Pitfalls", "Verification")
)


@pytest.fixture
def audit(load_script, capsys):
    script = load_script(SCRIPT)

    def run(root, *flags):
        assert script.main([*flags, str(root)]) == 0
        return capsys.readouterr()

    return run


def skill(root, name, role="direct", depends_on=(), body="", references=None):
    home = root / "skills" / "tools" / name
    (home / "evals").mkdir(parents=True)
    (home / "evals" / "evals.json").write_text("{}")
    deps = "".join(f"      - {d}\n" for d in depends_on)
    menu = "" if role == "direct" else "user-invocable: false\n"
    (home / "SKILL.md").write_text(
        f"---\nname: {name}\ndescription: >-\n  Use when testing {name}.\n"
        f"{menu}version: 0.1.0\nmetadata:\n  catalog:\n    role: {role}\n"
        f"    depends_on:{chr(10) + deps if deps else ' []' + chr(10)}"
        f"  hermes:\n    related_skills:\n{deps}---\n\n# Title\n\n{SECTIONS}\n"
        f"{body}\n\n## See also\n\nTrack it in the execution ledger.\n"
    )
    for file, text in (references or {}).items():
        (home / "references").mkdir(exist_ok=True)
        (home / "references" / file).write_text(text)


def findings(output, name):
    entry = next(r for r in json.loads(output.out) if r["skill"] == name)
    return entry["issues"], entry["notes"]


def test_a_clean_catalog_has_no_findings(audit, tmp_path):
    skill(tmp_path, "sks-loop", "direct", ["sks-step"], "Run `sks-step`.")
    skill(tmp_path, "sks-step", "transient")
    output = audit(tmp_path)
    assert findings(output, "sks-loop") == ([], [])
    assert findings(output, "sks-step") == ([], [])


def test_a_direct_skill_with_a_dependent_contradicts_its_role(audit, tmp_path):
    skill(tmp_path, "sks-loop", "direct", ["sks-step"], "Run `sks-step`.")
    skill(tmp_path, "sks-step", "direct")
    issues, _ = findings(audit(tmp_path), "sks-step")
    assert issues == ["role is direct but sks-loop depend on it"]


@pytest.mark.parametrize("role", ["transient", "both"])
def test_a_loaded_role_needs_a_dependent(audit, tmp_path, role):
    skill(tmp_path, "sks-step", role)
    issues, _ = findings(audit(tmp_path), "sks-step")
    assert issues == [f"role is {role} but no skill depends on it"]


@pytest.mark.parametrize(
    ("role", "old", "new", "issue"),
    [
        (
            "direct",
            "version:",
            "user-invocable: false\nversion:",
            "role is direct but user-invocable is false",
        ),
        (
            "transient",
            "user-invocable: false\n",
            "",
            "role is transient but user-invocable: false is missing",
        ),
    ],
)
def test_only_a_direct_skill_is_in_the_menu(audit, tmp_path, role, old, new, issue):
    skill(tmp_path, "sks-step", role)
    path = tmp_path / "skills" / "tools" / "sks-step" / "SKILL.md"
    path.write_text(path.read_text().replace(old, new, 1))
    issues, _ = findings(audit(tmp_path), "sks-step")
    assert issue in issues


def test_a_dependency_the_body_never_names_is_an_issue(audit, tmp_path):
    skill(tmp_path, "sks-pr-loop", "direct", ["sks-pr"], "Run `sks-pr-ready`.")
    skill(tmp_path, "sks-pr", "transient")
    issues, _ = findings(audit(tmp_path), "sks-pr-loop")
    assert issues == ["depends_on sks-pr but the body never names it"]


def test_an_unknown_dependency_is_an_issue(audit, tmp_path):
    skill(tmp_path, "sks-loop", "direct", ["sks-gone"], "Run `sks-gone`.")
    issues, notes = findings(audit(tmp_path), "sks-loop")
    assert issues == ["depends_on names an unknown skill: sks-gone"]
    assert notes == ["unknown skill name in SKILL.md: sks-gone"]


def test_a_dependency_loop_is_an_issue_on_every_skill_in_it(audit, tmp_path):
    skill(tmp_path, "sks-start", "direct", ["sks-one"], "Run `sks-one`.")
    skill(tmp_path, "sks-one", "both", ["sks-two"], "Run `sks-two`.")
    skill(tmp_path, "sks-two", "both", ["sks-one"], "Run `sks-one`.")
    output = audit(tmp_path)
    assert findings(output, "sks-start")[0] == []
    assert findings(output, "sks-one")[0] == [
        "dependency loop: sks-one -> sks-two -> sks-one"
    ]
    assert findings(output, "sks-two")[0] == [
        "dependency loop: sks-two -> sks-one -> sks-two"
    ]


@pytest.mark.parametrize(
    "citation",
    [
        "`sks-step` `references/own.md`",
        "`sks-step`'s\n`references/own.md`",
        "`sks-step/references/own.md`",
    ],
)
def test_loading_an_undeclared_skill_is_an_issue(audit, tmp_path, citation):
    skill(tmp_path, "sks-loop", body=f"Follow {citation}.")
    skill(tmp_path, "sks-step", references={"own.md": "# Own\n"})
    issues, _ = findings(audit(tmp_path), "sks-loop")
    assert issues == [
        "SKILL.md loads sks-step references/own.md but depends_on omits sks-step"
    ]


def test_routing_to_another_skills_file_is_not_a_dependency(audit, tmp_path):
    skill(tmp_path, "sks-loop")
    skill(tmp_path, "sks-step", references={"own.md": "# Own\n"})
    path = tmp_path / "skills" / "tools" / "sks-loop" / "SKILL.md"
    path.write_text(path.read_text() + "\n- `sks-step` `references/own.md`\n")
    assert findings(audit(tmp_path), "sks-loop")[0] == []


@pytest.mark.parametrize(
    "line",
    [
        "Read the file. - **Never** skip it.",
        "Judge it. 2. Decide the operation.",
        "Prefer path edits. -",
        "It proves nothing. - sops keys start with a prefix.",
    ],
)
def test_a_flattened_list_is_an_issue(audit, tmp_path, line):
    skill(tmp_path, "sks-loop", references={"topic.md": f"# Topic\n\n{line}\n"})
    issues, _ = findings(audit(tmp_path), "sks-loop")
    assert issues == ["list flattened into prose: references/topic.md:3"]


@pytest.mark.parametrize(
    "text",
    [
        "- Read the file.\n- **Never** skip it.",
        "```text\nDone. - Next\n```",
        "| a. - B | c |",
        "Pass `x. - Y` as it is.",
        "It landed in version 2. Nothing else moved - at all.",
    ],
)
def test_a_real_list_or_a_code_sample_is_not_flattened(audit, tmp_path, text):
    skill(tmp_path, "sks-loop", body=text)
    assert findings(audit(tmp_path), "sks-loop")[0] == []


def test_an_org_rule_copied_between_skills_is_an_issue(audit, tmp_path):
    rule = "- Working doctrine: " + "fix the root cause, never the symptom. " * 3
    wrapped = rule.replace("cause, never", "cause,\n  never")
    skill(tmp_path, "sks-loop", references={"shikanime.md": f"# Org\n\n{rule}\n"})
    skill(tmp_path, "sks-step", references={"shikanime.md": f"# Org\n\n{wrapped}\n"})
    issues, _ = findings(audit(tmp_path), "sks-loop")
    assert len(issues) == 1
    assert issues[0].startswith(
        "references/shikanime.md repeats a rule of sks-step: - Working doctrine"
    )


def test_a_reference_pointing_at_itself_is_a_note(audit, tmp_path):
    skill(
        tmp_path,
        "sks-loop",
        references={
            "own.md": "Detail: `references/own.md`.\n",
            "sibling.md": "See `sks-step` `references/sibling.md`.\n",
        },
    )
    skill(tmp_path, "sks-step")
    _, notes = findings(audit(tmp_path), "sks-loop")
    assert notes == ["reference points at itself: references/own.md"]


def test_a_description_that_differs_from_a_manifest_is_an_issue(audit, tmp_path):
    skill(tmp_path, "sks-loop")
    (tmp_path / "skills.json").write_text(
        json.dumps({"skills": [{"name": "sks-loop", "description": "Old."}]})
    )
    (tmp_path / "README.md").write_text(
        "| `sks-loop` | direct | Use when testing sks-loop. |\n"
    )
    issues, _ = findings(audit(tmp_path), "sks-loop")
    assert issues == ["description differs from skills.json"]


def test_the_shipped_catalog_is_clean_and_its_roles_table_current(audit):
    output = audit(ROOT)
    assert {
        r["skill"]: r["issues"] for r in json.loads(output.out) if r["issues"]
    } == {}
    assert "stale" not in output.err


def test_the_readme_shows_the_declared_roles(load_script):
    script = load_script(SCRIPT)
    readme = (ROOT / "README.md").read_text()
    for name, entry in script.load_catalog(ROOT).items():
        assert f"| `{name}` | {entry['role']} |" in readme


def test_the_readme_lists_the_skills_a_person_starts(load_script):
    catalog = load_script(SCRIPT).load_catalog(ROOT)
    readme = (ROOT / "README.md").read_text()
    section = readme.split("## Skills you start yourself\n")[1].split("\n## ")[0]
    listed = re.findall(r"^\| `([\w-]+)` \|", section, re.M)
    assert sorted(listed) == sorted(
        name for name, entry in catalog.items() if entry["role"] == "direct"
    )


def test_the_roles_table_puts_each_skill_after_what_it_loads(audit, tmp_path):
    skill(tmp_path, "sks-all", "direct", ["sks-base", "sks-mid"])
    skill(tmp_path, "sks-base", "transient")
    skill(tmp_path, "sks-mid", "both", ["sks-base"])
    rows = audit(tmp_path, "--roles").out.splitlines()[2:]
    assert [row.split(" | ")[:2] for row in rows] == [
        ["| 0", "`sks-base`"],
        ["| 1", "`sks-mid`"],
        ["| 2", "`sks-all`"],
    ]
