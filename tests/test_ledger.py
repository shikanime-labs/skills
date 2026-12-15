import importlib.util
import itertools
import json
import re
import uuid
from pathlib import Path
from types import SimpleNamespace

import pytest

PLUGIN_INIT = (
    Path(__file__).resolve().parents[1] / "plugins" / "shikanime" / "__init__.py"
)


def load_plugin():
    spec = importlib.util.spec_from_file_location("shikanime_plugin", PLUGIN_INIT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


plugin = load_plugin()
SKILLS = plugin.SKILLS


class FakeGitHub:
    """In-memory stand-in for `gh api` over the ledger tickets."""

    def __init__(self):
        self.issues = {}
        self.next = 1
        self.closed = []

    def __call__(self, args):
        fields = {
            nxt.split("=", 1)[0]: nxt.split("=", 1)[1]
            for arg, nxt in itertools.pairwise(args)
            if arg == "-f" and "=" in nxt
        }
        if args[0] == "/search/issues":
            query = next(a for a in args if a.startswith("q="))[2:]
            needle = query.split('"')[1]
            items = [
                {"number": number, "body": issue["body"]}
                for number, issue in self.issues.items()
                if issue["state"] == "open"
                and (needle in issue["title"] or needle in issue["body"])
            ]
            return json.loads(json.dumps({"items": items}))
        if args[0].startswith("repos/") and args[0].endswith("/issues"):
            number = self.next
            self.next += 1
            self.issues[number] = {
                "title": fields["title"],
                "body": fields["body"],
                "state": "open",
            }
            return json.loads(json.dumps({"number": number}))
        match = re.match(r"repos/[^/]+/[^/]+/issues/(\d+)", args[0])
        if not match:
            raise AssertionError(f"unexpected gh api call: {args}")
        issue = self.issues[int(match.group(1))]
        if len(args) == 1:
            return json.loads(json.dumps(issue))
        if fields.get("state") == "closed":
            issue["state"] = "closed"
            self.closed.append(int(match.group(1)))
        elif "body" in fields:
            issue["body"] = fields["body"]
        return json.loads(json.dumps(issue))


@pytest.fixture
def gh():
    return FakeGitHub()


@pytest.fixture
def ledger(gh):
    return plugin.Ledger(repo="o/r", call=gh)


@pytest.fixture
def session():
    """A session id no other test has used, so ledger state never leaks."""
    return uuid.uuid4().hex


def record(tool, args, session, **kwargs):
    plugin.record_skill_load(tool, args, session, **kwargs)


def load(skill, session, **kwargs):
    record("skill_view", {"name": skill}, session, **kwargs)


def test_every_tracked_skill_is_in_the_catalog():
    catalog = Path(__file__).resolve().parents[1] / "skills"
    on_disk = {path.parent.name for path in catalog.glob("**/SKILL.md")}
    assert set(SKILLS) <= on_disk


def test_a_load_opens_the_ticket_and_ticks_its_line(session, ledger, gh):
    load("sks-context", session, ledger=ledger)
    body = gh.issues[1]["body"]
    assert f"Session: {session}" in body
    assert "task: none" in body
    assert "- [x] `sks-context`" in body
    assert all(f"- [ ] `{skill}`" in body for skill in SKILLS[1:])


def test_a_second_load_of_the_same_skill_ticks_once(session, ledger, gh):
    load("sks-commit", session, ledger=ledger)
    load("sks-commit", session, ledger=ledger)
    assert len(gh.issues) == 1
    assert "- [x] `sks-commit`" in gh.issues[1]["body"]


def test_a_load_is_scoped_to_its_session(session, ledger, gh):
    load("sks-context", session, ledger=ledger)
    load("sks-commit", session + "-other", ledger=ledger)
    assert "- [x] `sks-commit`" not in gh.issues[1]["body"]


@pytest.mark.parametrize(
    "name",
    ["sks-context", "productivity/sks-context", "plugin:productivity/sks-context"],
)
def test_namespaced_skill_view_counts_as_a_load(name, session, ledger, gh):
    load(name, session, ledger=ledger)
    assert "- [x] `sks-context`" in gh.issues[1]["body"]


def test_a_session_without_loads_opens_no_ticket(session, ledger, gh):
    record("terminal", {"command": "ls"}, session, ledger=ledger)
    record("write_file", {"path": "a.tsx"}, session, ledger=ledger)
    assert gh.issues == {}


def test_a_skill_outside_the_tracked_list_ticks_nothing(session, ledger, gh):
    load("sks-untracked", session, ledger=ledger)
    assert len(gh.issues) == 1
    assert "sks-untracked" not in gh.issues[1]["body"]


def test_a_kanban_worker_opens_its_ticket_on_the_first_call(session, ledger, gh):
    record("terminal", {"command": "ls"}, session, task_id="task-1", ledger=ledger)
    body = gh.issues[1]["body"]
    assert "task: task-1" in body
    assert "- [ ] `sks-context`" in body


def test_a_late_task_binding_rewrites_the_ticket(session, ledger, gh):
    load("sks-context", session, ledger=ledger)
    assert "task: none" in gh.issues[1]["body"]
    record("terminal", {"command": "ls"}, session, task_id="task-2", ledger=ledger)
    assert "task: task-2" in gh.issues[1]["body"]


def test_task_completion_closes_its_tickets(session, ledger, gh):
    load("sks-context", session, task_id="task-a", ledger=ledger)
    load("sks-commit", uuid.uuid4().hex, task_id="task-a", ledger=ledger)
    load("sks-pr", uuid.uuid4().hex, task_id="task-b", ledger=ledger)
    plugin.close_task_tickets(task_id="task-a", ledger=ledger)
    assert sorted(gh.closed) == [1, 2]
    plugin.close_task_tickets(task_id="task-a", ledger=ledger)
    assert sorted(gh.closed) == [1, 2]


def test_register_hooks():
    registered = {}
    load_plugin().register(
        SimpleNamespace(register_hook=lambda name, fn: registered.update({name: fn}))
    )
    assert set(registered) == {"pre_tool_call", "kanban_task_completed"}
    assert all(callable(fn) for fn in registered.values())


def test_the_ledger_fails_open_when_github_is_down(session):
    def down(args):
        raise RuntimeError("gh api: connection reset")

    broken = plugin.Ledger(repo="o/r", call=down)
    load("sks-context", session, ledger=broken)
    plugin.close_task_tickets(task_id="task-a", ledger=broken)


def test_the_ledger_survives_a_new_instance_on_the_same_backend(session, ledger, gh):
    load("sks-commit", session, ledger=ledger)
    load("sks-pr", session, ledger=plugin.Ledger(repo="o/r", call=gh))
    assert len(gh.issues) == 1
    body = gh.issues[1]["body"]
    assert "- [x] `sks-commit`" in body
    assert "- [x] `sks-pr`" in body
