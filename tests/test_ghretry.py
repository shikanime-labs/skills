import subprocess
import time

import pytest

SCRIPT = "software-development/sks-triage/scripts/ghretry.py"


@pytest.fixture(autouse=True)
def no_retry_sleep(monkeypatch):
    monkeypatch.setattr(time, "sleep", lambda seconds: None)


def test_stdout_lands_in_the_outfile_once_a_flake_clears(tmp_path, gh, load_script):
    ghretry = load_script(SCRIPT)
    gh.results = [
        subprocess.CompletedProcess([], 1, stderr=b"connect error"),
        subprocess.CompletedProcess([], 0, stdout=b"[]"),
    ]
    out = tmp_path / "out.json"
    assert ghretry.main([str(out), "api", "repos/o/r", "--jq", "."]) == 0
    assert out.read_bytes() == b"[]"
    assert gh.calls == [["gh", "api", "repos/o/r", "--jq", "."]] * 2


def test_exhausted_retries_print_the_last_stderr(tmp_path, gh, load_script, capsys):
    gh.results = [subprocess.CompletedProcess([], 1, stderr=b"connect error")] * 6
    out = tmp_path / "out.json"
    assert load_script(SCRIPT).main([str(out), "api", "x"]) == 1
    assert capsys.readouterr().err == "connect error"
    assert not out.exists()
    assert len(gh.calls) == 6


def test_a_missing_gh_invocation_is_a_usage_error(load_script):
    with pytest.raises(SystemExit) as exit:
        load_script(SCRIPT).main(["out.json"])
    assert exit.value.code == 2
