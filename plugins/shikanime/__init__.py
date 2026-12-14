"""Skill-load gate: blocks a tool call until the session has loaded the
skill that owns it, seeds kanban workers, and posts completion receipts.

Gate state is a GitHub ticket ledger: one issue per session whose body
carries a `- [ ]` verification block over the rules. No local database."""

from __future__ import annotations

import contextlib
import json
import os
import re
import subprocess
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

type Rule = tuple[str, tuple[str, ...] | None, str | tuple[str, ...] | None]
type Verdict = dict[str, str]
type HookResult = Verdict | None
type GhCall = Callable[[list[str]], Any]

RULES: tuple[Rule, ...] = (
    ("sks-context", None, None),
    (
        "sks-design",
        ("write_file", "patch"),
        (".css", ".scss", ".tsx", ".jsx", ".vue", ".svelte", ".html"),
    ),
    ("sks-pr", ("terminal",), r"\bgh pr (create|edit)\b"),
    ("sks-issue", ("terminal",), r"\bgh issue create\b"),
    ("sks-review", ("terminal",), r"\bgh pr review\b|\bpulls/\d+/reviews\b"),
    ("sks-commit", ("terminal",), r"\b(jj (describe|commit)|git commit)\b"),
    ("sks-milestone", ("kanban_create",), None),
)
MAX_BLOCKS = 2
TITLE_PREFIX = "skill gate:"
LEDGER_RE = re.compile(r"^- \[([ x])\] `([^`]+)`(?: \((\d+)/\d+\))?$", re.MULTILINE)
SESSION_RE = re.compile(r"^Session: (\S+)$", re.MULTILINE)


def default_repo() -> str:
    return os.environ.get("SKILLGATE_REPO", "shikanime-labs/skills")


def gh_api(args: list[str]) -> Any:
    cmd = ["gh", "api"]
    token = os.environ.get("SKILLGATE_TOKEN")
    if token:
        cmd += ["-H", f"Authorization: Bearer {token}"]
    # args are built by this module, never from user input
    proc = subprocess.run(cmd + args, capture_output=True, text=True, timeout=30)  # noqa: S603
    if proc.returncode != 0:
        raise RuntimeError(proc.stderr.strip() or "gh api failed")
    return json.loads(proc.stdout) if proc.stdout.strip() else None


@dataclass
class Ledger:
    number: int
    done: dict[str, bool]
    blocks: dict[str, int]
    body: str

    @classmethod
    def parse(cls, number: int, body: str) -> Ledger:
        done: dict[str, bool] = {}
        blocks: dict[str, int] = {}
        for mark, skill, count in LEDGER_RE.findall(body):
            done[skill] = mark == "x"
            blocks[skill] = int(count or 0)
        return cls(number=number, done=done, blocks=blocks, body=body)


class GateTickets:
    """GitHub issues as the gate ledger: body = verification tasklist."""

    def __init__(self, repo: str | None = None, call: GhCall | None = None) -> None:
        self.repo = repo or default_repo()
        self._call = call or gh_api

    def _search(self, query: str) -> list[dict[str, Any]]:
        found = self._call(["/search/issues", "-f", f"q={query}"])
        return list((found or {}).get("items") or [])

    def find_session(self, session_id: str) -> Ledger | None:
        items = self._search(
            f'repo:{self.repo} is:issue is:open "{TITLE_PREFIX} {session_id}"'
        )
        if not items:
            return None
        issue = self._call([f"repos/{self.repo}/issues/{items[0]['number']}"]) or {}
        return Ledger.parse(int(items[0]["number"]), str(issue.get("body") or ""))

    def task_tickets(self, task_id: str) -> list[Ledger]:
        items = self._search(f'repo:{self.repo} is:issue is:open "task: {task_id}"')
        out: list[Ledger] = []
        for item in items:
            number = int(item["number"])
            body = str(item.get("body") or "")
            out.append(Ledger.parse(number, body))
        return out

    def create(self, session_id: str, task_id: str) -> Ledger:
        lines = [
            f"Session: {session_id}",
            f"task: {task_id or 'none'}",
            "",
            "## Verification",
        ]
        lines += [f"- [ ] `{skill}`" for skill, _, _ in RULES]
        body = "\n".join(lines) + "\n"
        created = self._call(
            [
                f"repos/{self.repo}/issues",
                "-f",
                f"title={TITLE_PREFIX} {session_id}",
                "-f",
                f"body={body}",
            ]
        )
        return Ledger.parse(int(created["number"]), body)

    def bind_task(self, number: int, task_id: str) -> None:
        self._patch_body(
            number, lambda body: body.replace("task: none", f"task: {task_id}")
        )

    def tick(self, number: int, skill: str) -> None:
        self._patch_body(
            number,
            lambda body: body.replace(f"- [ ] `{skill}`", f"- [x] `{skill}`"),
        )

    def set_blocks(self, number: int, skill: str, count: int) -> None:
        plain = f"- [ ] `{skill}`"
        pattern = re.compile(
            rf"^- \[ \] `{re.escape(skill)}`(?: \(\d+/\d+\))?$", re.MULTILINE
        )

        def edit(body: str) -> str:
            replacement = plain if count <= 0 else f"{plain} ({count}/{MAX_BLOCKS})"
            return pattern.sub(lambda _: replacement, body, count=1)

        self._patch_body(number, edit)

    def close(self, number: int) -> None:
        self._call(
            [
                f"repos/{self.repo}/issues/{number}",
                "-X",
                "PATCH",
                "-f",
                "state=closed",
                "-f",
                "state_reason=completed",
            ]
        )

    def _patch_body(self, number: int, edit: Callable[[str], str]) -> None:
        issue = self._call([f"repos/{self.repo}/issues/{number}"]) or {}
        body = str(issue.get("body") or "")
        new_body = edit(body)
        if new_body != body:
            self._call(
                [
                    f"repos/{self.repo}/issues/{number}",
                    "-X",
                    "PATCH",
                    "-f",
                    f"body={new_body}",
                ]
            )


def _skill_name(args: dict[str, Any] | None) -> str:
    name = (args or {}).get("name")
    return str(name).removeprefix("plugin:").rsplit("/", 1)[-1] if name else ""


def check_skill_gate(
    tool_name: str = "",
    args: dict[str, Any] | None = None,
    session_id: str = "",
    task_id: str = "",
    gate: GateTickets | None = None,
    **_: Any,
) -> HookResult:
    if not session_id:
        return None
    tickets = gate if gate is not None else GateTickets()
    ledger: Ledger | None = None

    def ensure(create: bool = True) -> Ledger | None:
        nonlocal ledger
        if ledger is not None:
            return ledger
        try:
            ledger = tickets.find_session(session_id)
            if ledger is None and create:
                ledger = tickets.create(session_id, task_id)
        except Exception:  # noqa: BLE001 — the gate fails open when GitHub is down
            return None
        return ledger

    if task_id:
        bound = ensure()
        if bound is not None:
            if "task: none" in bound.body:
                tickets.bind_task(bound.number, task_id)
                bound.body = bound.body.replace("task: none", f"task: {task_id}")
            if not bound.done.get("sks-context", False):
                tickets.tick(bound.number, "sks-context")
                bound.done["sks-context"] = True
    viewed = _skill_name(args) if tool_name == "skill_view" else ""
    if viewed:
        current = ensure()
        if current is not None and not current.done.get(viewed, False):
            tickets.tick(current.number, viewed)
            current.done[viewed] = True
        return None

    for skill, tools, matcher in RULES:
        current = ensure()
        if current is None:
            return None
        if current.done.get(skill, False):
            continue
        if tools is None:
            pass
        elif tool_name not in tools:
            continue
        elif matcher is None:
            pass
        elif isinstance(matcher, tuple):
            path = (args or {}).get("path")
            if not (isinstance(path, str) and path.endswith(matcher)):
                continue
        else:
            command = (args or {}).get("command")
            if not (isinstance(command, str) and re.search(matcher, command)):
                continue
        count = current.blocks.get(skill, 0) + 1
        if count > MAX_BLOCKS:
            tickets.set_blocks(current.number, skill, 0)
            current.blocks[skill] = 0
            return None
        tickets.set_blocks(current.number, skill, count)
        current.blocks[skill] = count
        return {
            "action": "block",
            "message": (
                f"Blocked: this session has not loaded {skill}. "
                f'Call skill_view with name "{skill}", then retry. '
                f"Ledger: issue #{current.number}."
            ),
        }
    return None


def _compliance_report(state: Ledger) -> str:
    match = SESSION_RE.search(state.body)
    sid = match.group(1) if match else "?"
    loaded = sorted(skill for skill, done in state.done.items() if done)
    gated = sorted(skill for skill, count in state.blocks.items() if count > 0)
    if not loaded and not gated:
        return ""

    def fmt(items: list[str]) -> str:
        return ", ".join(f"`{item}`" for item in items) or "none"

    lines = [
        f"**Skill gate** — session `{sid[:8]}` (issue #{state.number})",
        f"- loaded: {fmt(loaded)}",
        f"- gated before load: {fmt(gated)}",
    ]
    return "\n".join(lines)


def post_completion_receipt(
    ctx: Any,
    task_id: str = "",
    board: str = "",
    gate: GateTickets | None = None,
    **_: Any,
) -> None:
    tickets = gate if gate is not None else GateTickets()
    try:
        states = tickets.task_tickets(task_id)
    except Exception:  # noqa: BLE001 — a receipt must never break the transition
        return
    reports = [r for r in (_compliance_report(s) for s in states) if r]
    if not reports:
        return
    args = {"task_id": task_id, "body": "\n\n".join(reports)}
    if board:
        args["board"] = board
    try:
        ctx.dispatch_tool("kanban_comment", args)
    except Exception:  # noqa: BLE001 — a receipt must never break the transition
        return
    for state in states:
        with contextlib.suppress(Exception):  # a receipt never breaks the transition
            tickets.close(state.number)


def register(ctx: Any) -> None:
    """Register the skill-load gate hook and the kanban receipt hook."""
    if hasattr(ctx, "register_hook"):

        def _on_kanban_task_completed(**kwargs: Any) -> None:
            post_completion_receipt(ctx, **kwargs)

        ctx.register_hook("pre_tool_call", check_skill_gate)
        ctx.register_hook("kanban_task_completed", _on_kanban_task_completed)
