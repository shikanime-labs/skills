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
def gate(gh):
    return plugin.GateTickets(repo="o/r", call=gh)


@pytest.fixture
def session():
    """A session id no other test has used, so ledger state never leaks."""
    return uuid.uuid4().hex


def record(tool, args, session, **kwargs):
    return plugin.record_skill_load(tool, args, session, **kwargs)


def load(skill, session, **kwargs):
    assert record("skill_view", {"name": skill}, session, **kwargs) is None


def test_every_tracked_skill_is_in_the_catalog():
    catalog = Path(__file__).resolve().parents[1] / "skills"
    on_disk = {path.parent.name for path in catalog.glob("**/SKILL.md")}
    assert set(SKILLS) <= on_disk


def test_no_tool_call_is_ever_blocked(session, gate):
    for skill, tool, args in [
        ("sks-context", "terminal", {"command": "ls"}),
        ("sks-design", "write_file", {"path": "src/pages/Settings.tsx"}),
        ("sks-pr", "terminal", {"command": "gh pr create --title x"}),
        ("sks-issue", "terminal", {"command": "gh issue create --title x"}),
        ("sks-review", "terminal", {"command": "gh pr review 12 --approve"}),
        ("sks-commit", "terminal", {"command": "git commit -m x"}),
        ("sks-milestone", "kanban_create", {"title": "x"}),
    ]:
        assert record(tool, args, session, gate=gate) is None
        load(skill, session, gate=gate)
        assert record(tool, args, session, gate=gate) is None


def test_a_load_opens_the_ticket_and_ticks_its_line(session, gate, gh):
    load("sks-context", session, gate=gate)
    body = gh.issues[1]["body"]
    assert f"Session: {session}" in body
    assert "task: none" in body
    assert "- [x] `sks-context`" in body
    assert all(f"- [ ] `{skill}`" in body for skill in SKILLS[1:])


def test_a_second_load_of_the_same_skill_is_a_no_op(session, gate, gh):
    load("sks-commit", session, gate=gate)
    before = len(gh.issues)
    load("sks-commit", session, gate=gate)
    assert len(gh.issues) == before
    assert "- [x] `sks-commit`" in gh.issues[1]["body"]


def test_a_load_is_scoped_to_its_session(session, gate, gh):
    load("sks-context", session, gate=gate)
    load("sks-commit", session + "-other", gate=gate)
    assert "- [x] `sks-commit`" not in gh.issues[1]["body"]


@pytest.mark.parametrize(
    "name",
    ["sks-context", "productivity/sks-context", "plugin:productivity/sks-context"],
)
def test_namespaced_skill_view_counts_as_a_load(name, session, gate, gh):
    load(name, session, gate=gate)
    assert "- [x] `sks-context`" in gh.issues[1]["body"]


def test_a_session_without_loads_opens_no_ticket(session, gate, gh):
    record("terminal", {"command": "ls"}, session, gate=gate)
    record("write_file", {"path": "a.tsx"}, session, gate=gate)
    assert gh.issues == {}


def test_a_skill_outside_the_tracked_list_ticks_nothing(session, gate, gh):
    load("sks-untracked", session, gate=gate)
    assert len(gh.issues) == 1
    assert "sks-untracked" not in gh.issues[1]["body"]


def test_register_hooks_pre_tool_call():
    registered = {}
    load_plugin().register(
        SimpleNamespace(register_hook=lambda name, fn: registered.update({name: fn}))
    )
    assert set(registered) == {"pre_tool_call", "kanban_task_completed"}
    assert callable(registered["pre_tool_call"])
    assert callable(registered["kanban_task_completed"])


def test_kanban_worker_opens_its_ticket_on_the_first_call(session, gate, gh):
    record("terminal", {"command": "ls"}, session, task_id="task-1", gate=gate)
    body = gh.issues[1]["body"]
    assert "task: task-1" in body
    assert "- [ ] `sks-context`" in body


def test_late_task_binding_rewrites_the_ticket(session, gate, gh):
    load("sks-context", session, gate=gate)
    assert "task: none" in gh.issues[1]["body"]
    record("terminal", {"command": "ls"}, session, task_id="task-2", gate=gate)
    assert "task: task-2" in gh.issues[1]["body"]


def test_ledger_fails_open_when_github_is_down(session):
    def down(args):
        raise RuntimeError("gh api: connection reset")

    broken = plugin.GateTickets(repo="o/r", call=down)
    load("sks-context", session, gate=broken)


def dispatched_ctx(dispatched):
    return SimpleNamespace(
        dispatch_tool=lambda name, args: dispatched.append((name, args))
    )


def test_task_completion_posts_a_receipt(session, gate):
    dispatched = []
    record("terminal", {"command": "ls"}, session, task_id="task-9", gate=gate)
    load("sks-commit", session, task_id="task-9", gate=gate)
    plugin.post_completion_receipt(
        dispatched_ctx(dispatched), task_id="task-9", board="default", gate=gate
    )
    assert len(dispatched) == 1
    name, args = dispatched[0]
    assert name == "kanban_comment"
    assert args["task_id"] == "task-9"
    assert args["board"] == "default"
    assert "`sks-commit`" in args["body"]
    assert "`sks-context`" not in args["body"]


def test_task_completion_without_loads_is_silent(session, gate):
    dispatched = []
    record("terminal", {"command": "ls"}, session, task_id="task-none", gate=gate)
    plugin.post_completion_receipt(
        dispatched_ctx(dispatched), task_id="task-none", board="default", gate=gate
    )
    assert dispatched == []


def test_task_completion_without_tickets_is_silent(gate):
    dispatched = []
    plugin.post_completion_receipt(
        dispatched_ctx(dispatched), task_id="task-none", board="default", gate=gate
    )
    assert dispatched == []


def test_completion_closes_tickets_so_receipts_do_not_accumulate(session, gate, gh):
    dispatched = []
    ctx = dispatched_ctx(dispatched)
    load("sks-context", session, task_id="task-d", gate=gate)
    plugin.post_completion_receipt(ctx, task_id="task-d", board="default", gate=gate)
    assert len(dispatched) == 1
    plugin.post_completion_receipt(ctx, task_id="task-d", board="default", gate=gate)
    assert len(dispatched) == 1
    assert gh.closed == [1]
    s2 = uuid.uuid4().hex
    load("sks-context", s2, task_id="task-d", gate=gate)
    plugin.post_completion_receipt(ctx, task_id="task-d", board="default", gate=gate)
    assert len(dispatched) == 2
    assert "`sks-context`" in dispatched[1][1]["body"]
    assert session[:8] not in dispatched[1][1]["body"]


def test_task_completion_survives_a_dispatch_failure(session, gate):
    def boom(name, args):
        raise RuntimeError("kanban down")

    ctx = SimpleNamespace(dispatch_tool=boom)
    load("sks-context", session, task_id="task-x", gate=gate)
    plugin.post_completion_receipt(ctx, task_id="task-x", board="default", gate=gate)


def test_ledger_survives_a_new_gate_on_the_same_backend(session, gate, gh):
    load("sks-commit", session, gate=gate)
    fresh = plugin.GateTickets(repo="o/r", call=gh)
    load("sks-pr", session, gate=fresh)
    assert len(gh.issues) == 1
    body = gh.issues[1]["body"]
    assert "- [x] `sks-commit`" in body
    assert "- [x] `sks-pr`" in body
