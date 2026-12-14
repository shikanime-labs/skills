import os
import uuid
from pathlib import Path
from types import SimpleNamespace

import pytest
from shikanime import register
from shikanime.gating import MAX_BLOCKS, RULES, pre_tool_call

UI = "src/pages/Settings.tsx"
UI_SUFFIXES = (".css", ".scss", ".tsx", ".jsx", ".vue", ".svelte", ".html")
RULED_COMMANDS = [
    ("sks-pr", "gh pr create --title x"),
    ("sks-pr", "jj git push && gh pr edit 12 --title x"),
    ("sks-issue", "gh issue create --title x"),
    ("sks-review", "gh pr review 12 --approve"),
    ("sks-review", "gh api repos/o/r/pulls/12/reviews -f event=APPROVE"),
    ("sks-commit", "jj describe -m x"),
    ("sks-commit", "jj commit -m x"),
    ("sks-commit", "git commit -m x"),
]
UNRULED_COMMANDS = [
    "gh pr view 12",
    "gh issue list",
    "jj new main@origin",
    "gh pr checks 12",
]


@pytest.fixture
def session():
    """A session id no other test has used, so plugin state never leaks between tests."""
    return uuid.uuid4().hex


def call(tool, args, session):
    return pre_tool_call(tool, args, session)


def blocked(tool, args, session):
    return (call(tool, args, session) or {}).get("action") == "block"


def load(skill, session):
    assert call("skill_view", {"name": skill}, session) is None


def test_every_ruled_skill_is_in_the_catalog():
    catalog = Path(__file__).resolve().parents[1] / "skills"
    on_disk = {path.parent.name for path in catalog.glob("**/SKILL.md")}
    assert {skill for skill, _, _ in RULES} <= on_disk


def test_first_call_is_blocked_until_sks_context(session):
    result = call("terminal", {"command": "ls"}, session)
    assert result["action"] == "block"
    assert "sks-context" in result["message"]
    load("sks-context", session)
    assert call("terminal", {"command": "ls"}, session) is None


def test_a_load_is_scoped_to_its_session(session):
    load("sks-context", session)
    assert blocked("terminal", {"command": "ls"}, session + "-other")


@pytest.mark.parametrize(
    "name",
    ["sks-context", "productivity/sks-context", "plugin:productivity/sks-context"],
)
def test_namespaced_skill_view_counts_as_a_load(name, session):
    load(name, session)
    assert call("terminal", {"command": "ls"}, session) is None


def test_blocks_stop_after_the_ceiling_and_restart(session):
    results = [blocked("terminal", {"command": "ls"}, session) for _ in range(4)]
    assert results == [True] * MAX_BLOCKS + [False, True]


@pytest.mark.parametrize("tool", ["write_file", "patch"])
@pytest.mark.parametrize("suffix", UI_SUFFIXES)
def test_ui_writes_blocked_until_sks_design(suffix, tool, session):
    load("sks-context", session)
    result = call(tool, {"path": f"a/b{suffix}"}, session)
    assert result["action"] == "block"
    assert "sks-design" in result["message"]
    load("sks-design", session)
    assert call(tool, {"path": f"a/b{suffix}"}, session) is None


@pytest.mark.parametrize(
    "tool,args",
    [
        ("write_file", {"path": "README.md"}),
        ("write_file", {"path": "gate.py"}),
        ("terminal", {"command": f"echo > {UI}"}),
        ("terminal", {"command": ["echo", UI]}),
        ("read_file", {"path": UI}),
    ],
)
def test_calls_outside_the_ui_gate_pass(tool, args, session):
    load("sks-context", session)
    assert call(tool, args, session) is None


def test_two_spellings_of_one_path_share_a_counter(session):
    load("sks-context", session)
    assert blocked("write_file", {"path": UI}, session)
    assert blocked("patch", {"path": os.path.abspath(UI)}, session)
    assert call("write_file", {"path": UI}, session) is None


@pytest.mark.parametrize("skill,command", RULED_COMMANDS)
def test_ruled_commands_blocked_until_their_skill(skill, command, session):
    load("sks-context", session)
    result = call("terminal", {"command": command}, session)
    assert result["action"] == "block"
    assert skill in result["message"]
    load(skill, session)
    assert call("terminal", {"command": command}, session) is None


@pytest.mark.parametrize("command", UNRULED_COMMANDS)
def test_commands_no_rule_owns_pass(command, session):
    load("sks-context", session)
    assert call("terminal", {"command": command}, session) is None


def test_register_hooks_pre_tool_call():
    registered = {}
    register(
        SimpleNamespace(register_hook=lambda name, fn: registered.update({name: fn}))
    )
    assert registered == {"pre_tool_call": pre_tool_call}
