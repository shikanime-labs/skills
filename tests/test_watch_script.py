import importlib.util
import pathlib

spec = importlib.util.spec_from_file_location(
    "watch",
    pathlib.Path(__file__).parent.parent
    / "skills/software-development/sks-converge/scripts/watch.py",
)
assert spec is not None and spec.loader is not None
watch = importlib.util.module_from_spec(spec)
spec.loader.exec_module(watch)


def test_terminal_pr_merged_is_success():
    assert watch.terminal("pr", "MERGED", None) == "success"


def test_terminal_pr_closed_is_failure():
    assert watch.terminal("pr", "CLOSED", None) == "failure"


def test_terminal_run_failed_is_failure():
    assert watch.terminal("run", "FAILED", None) == "failure"


def test_terminal_until_overrides():
    assert watch.terminal("issue", "OPEN", "OPEN") == "success"


def test_terminal_open_is_none():
    assert watch.terminal("pr", "OPEN", None) is None
