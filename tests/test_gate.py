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
MAX_BLOCKS = plugin.MAX_BLOCKS
RULES = plugin.RULES


class FakeGitHub:
    """In-memory stand-in for `gh api` over the gate ticket ledger."""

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
    """A session id no other test has used, so gate state never leaks."""
    return uuid.uuid4().hex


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


def call(tool, args, session, **kwargs):
    return plugin.check_skill_gate(tool, args, session, **kwargs)


def blocked(tool, args, session, **kwargs):
    return (call(tool, args, session, **kwargs) or {}).get("action") == "block"


def load(skill, session, **kwargs):
    assert call("skill_view", {"name": skill}, session, **kwargs) is None


def test_every_ruled_skill_is_in_the_catalog():
    catalog = Path(__file__).resolve().parents[1] / "skills"
    on_disk = {path.parent.name for path in catalog.glob("**/SKILL.md")}
    assert {skill for skill, _, _ in RULES} <= on_disk


def test_first_call_is_blocked_until_sks_context(session, gate, gh):
    result = call("terminal", {"command": "ls"}, session, gate=gate)
    assert result["action"] == "block"
    assert "sks-context" in result["message"]
    load("sks-context", session, gate=gate)
    assert call("terminal", {"command": "ls"}, session, gate=gate) is None
    body = gh.issues[1]["body"]
    assert f"Session: {session}" in body
    assert "## Verification" in body
    assert all(
        f"- [ ] `{skill}`" in body for skill, _, _ in RULES if skill != "sks-context"
    )
    assert "- [x] `sks-context`" in body


def test_blocked_rule_carries_its_counter_on_the_ledger(session, gate, gh):
    call("terminal", {"command": "ls"}, session, gate=gate)
    assert "- [ ] `sks-context` (1/2)" in gh.issues[1]["body"]
    call("terminal", {"command": "ls"}, session, gate=gate)
    assert "- [ ] `sks-context` (2/2)" in gh.issues[1]["body"]
    call("terminal", {"command": "ls"}, session, gate=gate)
    assert "(1/2)" not in gh.issues[1]["body"]


def test_a_load_is_scoped_to_its_session(session, gate):
    load("sks-context", session, gate=gate)
    assert blocked("terminal", {"command": "ls"}, session + "-other", gate=gate)


@pytest.mark.parametrize(
    "name",
    ["sks-context", "productivity/sks-context", "plugin:productivity/sks-context"],
)
def test_namespaced_skill_view_counts_as_a_load(name, session, gate):
    load(name, session, gate=gate)
    assert call("terminal", {"command": "ls"}, session, gate=gate) is None


def test_blocks_stop_after_the_ceiling_and_restart(session, gate):
    results = [
        blocked("terminal", {"command": "ls"}, session, gate=gate) for _ in range(4)
    ]
    assert results == [True] * MAX_BLOCKS + [False, True]


@pytest.mark.parametrize("tool", ["write_file", "patch"])
@pytest.mark.parametrize("suffix", UI_SUFFIXES)
def test_ui_writes_blocked_until_sks_design(suffix, tool, session, gate):
    load("sks-context", session, gate=gate)
    result = call(tool, {"path": f"a/b{suffix}"}, session, gate=gate)
    assert result["action"] == "block"
    assert "sks-design" in result["message"]
    load("sks-design", session, gate=gate)
    assert call(tool, {"path": f"a/b{suffix}"}, session, gate=gate) is None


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
def test_calls_outside_the_ui_gate_pass(tool, args, session, gate):
    load("sks-context", session, gate=gate)
    assert call(tool, args, session, gate=gate) is None


@pytest.mark.parametrize("skill,command", RULED_COMMANDS)
def test_ruled_commands_blocked_until_their_skill(skill, command, session, gate):
    load("sks-context", session, gate=gate)
    result = call("terminal", {"command": command}, session, gate=gate)
    assert result["action"] == "block"
    assert skill in result["message"]
    load(skill, session, gate=gate)
    assert call("terminal", {"command": command}, session, gate=gate) is None


@pytest.mark.parametrize("command", UNRULED_COMMANDS)
def test_commands_no_rule_owns_pass(command, session, gate):
    load("sks-context", session, gate=gate)
    assert call("terminal", {"command": command}, session, gate=gate) is None


def test_register_hooks_pre_tool_call():
    registered = {}
    load_plugin().register(
        SimpleNamespace(register_hook=lambda name, fn: registered.update({name: fn}))
    )
    assert set(registered) == {"pre_tool_call", "kanban_task_completed"}
    assert callable(registered["pre_tool_call"])
    assert callable(registered["kanban_task_completed"])


def test_kanban_worker_is_seeded_with_sks_context(session, gate, gh):
    result = call("terminal", {"command": "ls"}, session, task_id="task-1", gate=gate)
    assert result is None
    assert "task: task-1" in gh.issues[1]["body"]
    assert "- [x] `sks-context`" in gh.issues[1]["body"]


def test_late_task_binding_rewrites_the_ticket(session, gate, gh):
    load("sks-context", session, gate=gate)
    assert "task: none" in gh.issues[1]["body"]
    call("terminal", {"command": "ls"}, session, task_id="task-2", gate=gate)
    assert "task: task-2" in gh.issues[1]["body"]


def test_kanban_create_blocked_until_sks_milestone(session, gate):
    load("sks-context", session, gate=gate)
    result = call("kanban_create", {"title": "x"}, session, gate=gate)
    assert result["action"] == "block"
    assert "sks-milestone" in result["message"]
    load("sks-milestone", session, gate=gate)
    assert call("kanban_create", {"title": "x"}, session, gate=gate) is None


def test_gate_fails_open_when_github_is_down(session):
    def down(args):
        raise RuntimeError("gh api: connection reset")

    broken = plugin.GateTickets(repo="o/r", call=down)
    assert call("terminal", {"command": "ls"}, session, gate=broken) is None


def dispatched_ctx(dispatched):
    return SimpleNamespace(
        dispatch_tool=lambda name, args: dispatched.append((name, args))
    )


def test_task_completion_posts_a_receipt(session, gate):
    dispatched = []
    call("terminal", {"command": "ls"}, session, task_id="task-9", gate=gate)
    call("skill_view", {"name": "sks-commit"}, session, gate=gate)
    plugin.post_completion_receipt(
        dispatched_ctx(dispatched), task_id="task-9", board="default", gate=gate
    )
    assert len(dispatched) == 1
    name, args = dispatched[0]
    assert name == "kanban_comment"
    assert args["task_id"] == "task-9"
    assert args["board"] == "default"
    assert "`sks-context`" in args["body"]
    assert "`sks-commit`" in args["body"]


def test_task_completion_without_tickets_is_silent(gate):
    dispatched = []
    plugin.post_completion_receipt(
        dispatched_ctx(dispatched), task_id="task-none", board="default", gate=gate
    )
    assert dispatched == []


def test_completion_closes_tickets_so_receipts_do_not_accumulate(session, gate, gh):
    dispatched = []
    ctx = dispatched_ctx(dispatched)
    call("terminal", {"command": "ls"}, session, task_id="task-d", gate=gate)
    plugin.post_completion_receipt(ctx, task_id="task-d", board="default", gate=gate)
    assert len(dispatched) == 1
    plugin.post_completion_receipt(ctx, task_id="task-d", board="default", gate=gate)
    assert len(dispatched) == 1
    assert gh.closed == [1]
    s2 = uuid.uuid4().hex
    call("terminal", {"command": "ls"}, s2, task_id="task-d", gate=gate)
    plugin.post_completion_receipt(ctx, task_id="task-d", board="default", gate=gate)
    assert len(dispatched) == 2
    assert "`sks-context`" in dispatched[1][1]["body"]
    assert session[:8] not in dispatched[1][1]["body"]


def test_task_completion_survives_a_dispatch_failure(session, gate):
    def boom(name, args):
        raise RuntimeError("kanban down")

    ctx = SimpleNamespace(dispatch_tool=boom)
    call("terminal", {"command": "ls"}, session, task_id="task-x", gate=gate)
    plugin.post_completion_receipt(ctx, task_id="task-x", board="default", gate=gate)


def test_ledger_survives_a_new_gate_on_the_same_backend(session, gate, gh):
    load("sks-context", session, gate=gate)
    assert blocked("kanban_create", {"title": "x"}, session, gate=gate)
    load("sks-milestone", session, gate=gate)
    fresh = plugin.GateTickets(repo="o/r", call=gh)
    assert call("kanban_create", {"title": "x"}, session, gate=fresh) is None
