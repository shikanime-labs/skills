"""Block tool calls until the session has loaded the skill that owns them."""

import os
import re

RULES = (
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
)
MAX_BLOCKS = 2

_loaded: set[tuple[str, str]] = set()
_blocks: dict[tuple[str, int, str], int] = {}


def _skill_name(args: dict | None) -> str:
    name = (args or {}).get("name")
    return str(name).removeprefix("plugin:").rsplit("/", 1)[-1] if name else ""


def pre_tool_call(
    tool_name: str = "", args: dict | None = None, session_id: str = "", **_
):
    viewed = _skill_name(args) if tool_name == "skill_view" else ""
    if viewed:
        _loaded.add((session_id, viewed))
        return None
    for index, (skill, tools, matcher) in enumerate(RULES):
        if (session_id, skill) in _loaded:
            continue
        if tools is None:
            key = (session_id, index, "")
        elif tool_name not in tools:
            continue
        elif isinstance(matcher, tuple):
            path = (args or {}).get("path")
            key = (
                (session_id, index, os.path.abspath(path))
                if isinstance(path, str) and path.endswith(matcher)
                else None
            )
        else:
            command = (args or {}).get("command")
            key = (
                (session_id, index, tool_name)
                if isinstance(command, str) and re.search(matcher, command)
                else None
            )
        if key is None:
            continue
        count = _blocks.get(key, 0) + 1
        if count > MAX_BLOCKS:
            _blocks.pop(key, None)
            return None
        _blocks[key] = count
        return {
            "action": "block",
            "message": (
                f"Blocked: this session has not loaded {skill}. "
                f'Call skill_view with name "{skill}", then retry.'
            ),
        }
    return None


def register(ctx) -> None:
    ctx.register_hook("pre_tool_call", pre_tool_call)
