"""Hermes plugin wrapper for the shikanime-labs/skills catalog.

Registers every skill in the two-level ``skills/<category>/<name>/`` tree as a
namespaced plugin skill (``shikanime-skills:<name>``). Each SKILL.md and its
``references/`` / ``evals/`` are served from the plugin tree by ``skill_view``.
One walk over the catalog — no per-skill Python.
"""

from __future__ import annotations

from pathlib import Path

_SKILLS_GLOB = "skills/*/*/SKILL.md"


def _frontmatter(skill_md: Path) -> tuple[str, dict]:
    """Return ``(description, frontmatter)`` parsed from a SKILL.md.

    Never raises: a malformed or unreadable skill yields ``("", {})`` so one
    bad file cannot break registration of the other 65.
    """
    try:
        text = skill_md.read_text(encoding="utf-8-sig").lstrip("\ufeff")
    except OSError:
        return "", {}
    if not text.startswith("---"):
        return "", {}
    end = text.find("\n---", 3)
    if end == -1:
        return "", {}
    try:
        import yaml
    except ImportError:
        return "", {}
    try:
        parsed = yaml.safe_load(text[3:end])
    except yaml.YAMLError:
        return "", {}
    if not isinstance(parsed, dict):
        return "", {}
    description = parsed.get("description", "")
    return (description if isinstance(description, str) else ""), parsed


def register(ctx) -> None:
    root = Path(__file__).resolve().parent
    for skill_md in sorted(root.glob(_SKILLS_GLOB)):
        name = skill_md.parent.name
        description, frontmatter = _frontmatter(skill_md)
        try:
            ctx.register_skill(
                name, skill_md, description=description, frontmatter=frontmatter
            )
        except (
            ValueError,
            FileNotFoundError,
        ) as exc:  # clash or bad name skips one, not the batch
            print(f"[shikanime-skills] skipped {name}: {exc}")
