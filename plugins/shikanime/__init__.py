"""Skill-load ledger: records the skills each session loads through
skill_view, and posts a receipt on the kanban task at completion.

Ledger state is a GitHub ticket ledger: one issue per session whose body
carries a `- [ ]` checklist over the tracked skills. No local database."""

from __future__ import annotations

import contextlib
import json
import os
import re
import subprocess
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

type HookResult = None
type GhCall = Callable[[list[str]], Any]

SKILLS: tuple[str, ...] = (
    "sks-context",
    "sks-design",
    "sks-pr",
    "sks-issue",
    "sks-review",
    "sks-commit",
    "sks-milestone",
)
TITLE_PREFIX = "skill gate:"
LEDGER_RE = re.compile(r"^- \[([ x])\] `([^`]+)`$", re.MULTILINE)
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
    body: str

    @classmethod
    def parse(cls, number: int, body: str) -> Ledger:
        done = {skill: mark == "x" for mark, skill in LEDGER_RE.findall(body)}
        return cls(number=number, done=done, body=body)


class GateTickets:
    """GitHub issues as the ledger: body = skill checklist."""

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
            "## Skills loaded",
        ]
        lines += [f"- [ ] `{skill}`" for skill in SKILLS]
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


def record_skill_load(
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
    viewed = _skill_name(args) if tool_name == "skill_view" else ""
    try:
        ledger = tickets.find_session(session_id)
        if ledger is None:
            if not task_id and not viewed:
                return None
            ledger = tickets.create(session_id, task_id)
        elif task_id and "task: none" in ledger.body:
            tickets.bind_task(ledger.number, task_id)
            ledger.body = ledger.body.replace("task: none", f"task: {task_id}")
        if viewed and not ledger.done.get(viewed, False):
            tickets.tick(ledger.number, viewed)
    except Exception:  # noqa: BLE001 — the ledger fails open when GitHub is down
        return None
    return None


def _compliance_report(state: Ledger) -> str:
    match = SESSION_RE.search(state.body)
    sid = match.group(1) if match else "?"
    loaded = sorted(skill for skill, done in state.done.items() if done)
    if not loaded:
        return ""
    listed = ", ".join(f"`{item}`" for item in loaded)
    return (
        f"**Skill ledger** — session `{sid[:8]}` (issue #{state.number})\n"
        f"- loaded: {listed}"
    )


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
    """Register the skill-load ledger hook and the kanban receipt hook."""
    if hasattr(ctx, "register_hook"):

        def _on_kanban_task_completed(**kwargs: Any) -> None:
            post_completion_receipt(ctx, **kwargs)

        ctx.register_hook("pre_tool_call", record_skill_load)
        ctx.register_hook("kanban_task_completed", _on_kanban_task_completed)
