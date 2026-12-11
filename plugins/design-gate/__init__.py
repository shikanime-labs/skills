# ruff: noqa: N999
"""Block UI-file writes until the session loads a design skill."""

import os

UI_SUFFIXES = (".css", ".scss", ".tsx", ".jsx", ".vue", ".svelte", ".html")
WRITE_TOOLS = ("write_file", "patch")
DESIGN_SKILLS = frozenset(
    {
        "sks-design",
        "frontend-design",
        "claude-design",
        "popular-web-designs",
        "design-md",
    }
)

_loaded: set[str] = set()
_blocks: dict[tuple[str, str], int] = {}


def pre_tool_call(
    tool_name: str = "", args: dict | None = None, session_id: str = "", **_
):
    if tool_name == "skill_view":
        if (args or {}).get("name") in DESIGN_SKILLS:
            _loaded.add(session_id)
        return None
    if tool_name not in WRITE_TOOLS:
        return None
    path = (args or {}).get("path")
    if (
        not isinstance(path, str)
        or not path.endswith(UI_SUFFIXES)
        or session_id in _loaded
    ):
        return None
    key = (session_id, os.path.abspath(path))
    count = _blocks.get(key, 0) + 1
    if count >= 3:
        _blocks.pop(key, None)
        return None
    _blocks[key] = count
    return {
        "action": "block",
        "message": (
            f"Blocked: {path} is a UI file and this session has not loaded a design skill. "
            'Call skill_view with name "sks-design", then retry this write.'
        ),
    }


def register(ctx) -> None:
    ctx.register_hook("pre_tool_call", pre_tool_call)
