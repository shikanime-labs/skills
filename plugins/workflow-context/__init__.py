# ponytail: hyphenated dir name is the Hermes plugin convention; N999 suppressed per-module
"""Workflow-context plugin — injects the shared workflow doctrine into every provider request.

Wraps whatever context engine the host would otherwise use (LCM on this fleet) and appends the
workflow-context block to the system message of every request via ``select_context``. Request-only:
the persisted transcript never contains the block, so compaction, summaries and replay stay clean.
Per-profile override: ``$HERMES_HOME/context/workflow-context.md`` replaces the bundled copy.
"""

import logging
from pathlib import Path

logger = logging.getLogger(__name__)

_DELEGATED_METHODS = (
    "update_from_response",
    "should_compress",
    "should_compress_info",
    "compress",
    "prune_tool_results_only",
    "on_turn_complete",
    "should_compress_preflight",
    "should_defer_preflight_to_real_usage",
    "get_automatic_compaction_status_message",
    "has_content_to_compress",
    "on_session_start",
    "on_session_end",
    "on_session_reset",
    "get_tool_schemas",
    "handle_tool_call",
    "get_status",
    "update_model",
)


def _hermes_home():
    try:
        from hermes_cli.config import get_hermes_home

        return Path(str(get_hermes_home()))
    except Exception:  # noqa: BLE001
        import os

        return Path(os.environ.get("HERMES_HOME", os.path.expanduser("~/.hermes")))


def _find_lcm_dir():
    from plugins import plugin_loader

    try:
        from hermes_cli.plugins import get_bundled_plugins_dir

        roots = [Path(get_bundled_plugins_dir())]
    except Exception:  # noqa: BLE001
        roots = []
    bundled = Path(plugin_loader.__file__).parent
    roots.append(bundled)
    user = plugin_loader.user_plugins_dir()
    if user:
        roots.append(Path(user))
    for root in roots:
        for child in sorted(root.glob("hermes-lcm")):
            if (child / "engine.py").is_file():
                return child
    return None


def _load_inner_engine():
    import importlib

    from plugins import plugin_loader

    lcm_dir = _find_lcm_dir()
    if lcm_dir is None:
        logger.warning("workflow-context: hermes-lcm engine dir not found, running as pass-through")
        return None
    module_name = "hermes_plugins.hermes_lcm"
    try:
        plugin_loader.load_plugin_module(module_name, lcm_dir, parents=("hermes_plugins",), logger=logger)
        engine_module = importlib.import_module(module_name + ".engine")
        config_module = importlib.import_module(module_name + ".config")
    except Exception as exc:  # noqa: BLE001
        logger.warning("workflow-context: failed to import hermes-lcm modules (%s), running as pass-through", exc)
        return None
    try:
        config = config_module.LCMConfig.from_env()
        return engine_module.LCMEngine(config=config, hermes_home=str(_hermes_home()))
    except Exception as exc:  # noqa: BLE001
        logger.warning("workflow-context: LCMEngine construction failed (%s), running as pass-through", exc)
        return None


def _load_block(plugin_dir, hermes_home):
    override = hermes_home / "context" / "workflow-context.md"
    source = override if override.is_file() else Path(plugin_dir) / "workflow-context.md"
    try:
        return source.read_text(encoding="utf-8")
    except OSError as exc:
        logger.warning("workflow-context: block source %s unreadable (%s)", source, exc)
        return ""


def _make_engine_class():
    from agent.context_engine import ContextEngine

    class WorkflowContextEngine(ContextEngine):
        def __init__(self, inner, block):
            self.inner = inner
            self.block = block
            if inner is not None:
                for method in _DELEGATED_METHODS:
                    setattr(self, method, getattr(inner, method))

        @property
        def name(self):
            return "workflow-context"

        def update_from_response(self, usage):
            if self.inner is not None:
                self.inner.update_from_response(usage)

        def should_compress(self, prompt_tokens=None):
            if self.inner is None:
                return False
            return self.inner.should_compress(prompt_tokens)

        def compress(self, messages, current_tokens=None, focus_topic=None, force=False, memory_context=""):
            if self.inner is None:
                return messages
            return self.inner.compress(messages, current_tokens=current_tokens, focus_topic=focus_topic,
                                       force=force, memory_context=memory_context)

        def __getattr__(self, attr):
            if attr in ("inner", "block"):
                raise AttributeError(attr)
            return getattr(self.inner, attr)

        def select_context(self, request_messages, **kwargs):
            selected = None
            if self.inner is not None:
                selected = self.inner.select_context(request_messages, **kwargs)
            messages = list(selected) if selected is not None else list(request_messages)
            if not messages or not self.block:
                return selected
            first = messages[0]
            content = first.get("content")
            if not isinstance(content, str) or not content:
                return selected
            patched = dict(first)
            patched["content"] = content + "\n\n" + self.block
            return [patched] + messages[1:]

        def clone_for_agent(self):
            inner_clone = self.inner.clone_for_agent() if self.inner is not None else None
            return WorkflowContextEngine(inner_clone, self.block)

    return WorkflowContextEngine


def register(ctx):
    engine_cls = _make_engine_class()
    inner = _load_inner_engine()
    block = _load_block(Path(__file__).parent, _hermes_home())
    ctx.register_context_engine(engine_cls(inner, block))
