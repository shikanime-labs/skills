"""Hermes shikanime plugin entry point."""

from .gating import MAX_BLOCKS as MAX_BLOCKS
from .gating import RULES as RULES
from .gating import pre_tool_call


def register(ctx) -> None:
    """Register the skill-load gate hook."""
    ctx.register_hook("pre_tool_call", pre_tool_call)
