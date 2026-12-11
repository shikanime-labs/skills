import importlib.util
import os
import timeit
from pathlib import Path

_spec = importlib.util.spec_from_file_location(
    "design_gate", Path(__file__).with_name("__init__.py")
)
_mod = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_mod)
pre_tool_call = _mod.pre_tool_call

UI = "src/pages/Settings.tsx"
assert pre_tool_call("write_file", {"path": UI}, "s1")["action"] == "block"
assert pre_tool_call("patch", {"path": UI}, "s1")["action"] == "block"
assert pre_tool_call("write_file", {"path": "README.md"}, "s1") is None
assert pre_tool_call("write_file", {"path": "a.py"}, "s1") is None
assert pre_tool_call("terminal", {"command": f"echo > {UI}"}, "s1") is None
assert pre_tool_call("write_file", {"path": UI}, "s2")["action"] == "block", (
    "counters are per session"
)
assert pre_tool_call("write_file", {"path": UI}, "s1") is None, "third attempt passes"
assert pre_tool_call("write_file", {"path": UI}, "s1")["message"].startswith(
    "Blocked:"
), "counter reset after the pass"
assert (
    pre_tool_call("write_file", {"path": os.path.abspath(UI)}, "s4")["action"]
    == "block"
)
assert pre_tool_call("patch", {"path": UI}, "s4")["action"] == "block", (
    "two spellings of one path share a counter"
)
assert pre_tool_call("write_file", {"path": UI}, "s4") is None, (
    "third attempt across both spellings passes"
)
pre_tool_call("skill_view", {"name": "sks-design"}, "s1")
assert pre_tool_call("write_file", {"path": UI}, "s1") is None
assert pre_tool_call("write_file", {"path": UI}, "s3") is not None, (
    "other sessions still blocked"
)
per_call_us = (
    timeit.timeit(
        lambda: pre_tool_call("write_file", {"path": "README.md"}, "x"), number=1000
    )
    * 1e6
    / 1000
)
assert per_call_us < 50_000, per_call_us
print(f"self-check ok; non-matching call {per_call_us:.1f} us")
