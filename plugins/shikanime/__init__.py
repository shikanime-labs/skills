"""Skill-load ledger: a GitHub ticket per session whose tick boxes record
the skills the session loaded through skill_view. No local database."""

from __future__ import annotations

import contextlib
import json
import os
import re
import subprocess
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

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
TITLE_PREFIX = "skill ledger:"
TICK_RE = re.compile(r"^- \[([ x])\] `([^`]+)`$", re.MULTILINE)


def gh_api(args: list[str]) -> Any:
    cmd = ["gh", "api"]
    token = os.environ.get("SKILL_LEDGER_TOKEN")
    if token:
        cmd += ["-H", f"Authorization: Bearer {token}"]
    # args are built by this module, never from user input
    proc = subprocess.run(cmd + args, capture_output=True, text=True, timeout=30)  # noqa: S603
    if proc.returncode != 0:
        raise RuntimeError(proc.stderr.strip() or "gh api failed")
    return json.loads(proc.stdout) if proc.stdout.strip() else None


@dataclass
class Ticket:
    number: int
    done: dict[str, bool]
    body: str

    @classmethod
    def parse(cls, number: int, body: str) -> Ticket:
        done = {skill: mark == "x" for mark, skill in TICK_RE.findall(body)}
        return cls(number=number, done=done, body=body)


class Ledger:
    """GitHub issues as the ledger: one ticket per session, body = tick list."""

    def __init__(self, repo: str | None = None, call: GhCall | None = None) -> None:
        self.repo = repo or os.environ.get("SKILL_LEDGER_REPO", "shikanime-labs/skills")
        self._call = call or gh_api

    def _search(self, query: str) -> list[dict[str, Any]]:
        found = self._call(["/search/issues", "-f", f"q={query}"])
        return list((found or {}).get("items") or [])

    def find_session(self, session_id: str) -> Ticket | None:
        items = self._search(
            f'repo:{self.repo} is:issue is:open "{TITLE_PREFIX} {session_id}"'
        )
        if not items:
            return None
        issue = self._call([f"repos/{self.repo}/issues/{items[0]['number']}"]) or {}
        return Ticket.parse(int(items[0]["number"]), str(issue.get("body") or ""))

    def task_tickets(self, task_id: str) -> list[Ticket]:
        items = self._search(f'repo:{self.repo} is:issue is:open "task: {task_id}"')
        return [
            Ticket.parse(int(item["number"]), str(item.get("body") or ""))
            for item in items
        ]

    def open(self, session_id: str, task_id: str) -> Ticket:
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
        return Ticket.parse(int(created["number"]), body)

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

    def close_task(self, task_id: str) -> None:
        for ticket in self.task_tickets(task_id):
            with contextlib.suppress(Exception):  # closing never blocks completion
                self.close(ticket.number)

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
    ledger: Ledger | None = None,
    **_: Any,
) -> None:
    if not session_id:
        return
    tickets = ledger if ledger is not None else Ledger()
    viewed = _skill_name(args) if tool_name == "skill_view" else ""
    try:
        ticket = tickets.find_session(session_id)
        if ticket is None:
            if not task_id and not viewed:
                return
            ticket = tickets.open(session_id, task_id)
        elif task_id and "task: none" in ticket.body:
            tickets.bind_task(ticket.number, task_id)
            ticket.body = ticket.body.replace("task: none", f"task: {task_id}")
        if viewed and not ticket.done.get(viewed, False):
            tickets.tick(ticket.number, viewed)
    except Exception:  # noqa: BLE001 — the ledger fails open when GitHub is down
        return


def close_task_tickets(
    task_id: str = "", ledger: Ledger | None = None, **_: Any
) -> None:
    tickets = ledger if ledger is not None else Ledger()
    try:
        tickets.close_task(task_id)
    except Exception:  # noqa: BLE001 — closing never blocks completion
        return


def register(ctx: Any) -> None:
    """Register the skill-load ledger hook and the task-completion hook."""
    if hasattr(ctx, "register_hook"):
        ctx.register_hook("pre_tool_call", record_skill_load)
        ctx.register_hook("kanban_task_completed", close_task_tickets)
