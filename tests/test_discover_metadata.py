import subprocess

import pytest

SCRIPT = "software-development/sks-triage/scripts/discover-metadata.py"


def test_prints_each_class_and_names_an_absent_one(gh, load_script, capsys):
    discover_metadata = load_script(SCRIPT)
    gh.results = [
        subprocess.CompletedProcess(
            [], 0, stdout='[{"name": "bug", "description": "Broken"}]'
        ),
        subprocess.CompletedProcess(
            [], 0, stdout='{"projects": [{"number": 5, "title": "Board"}]}'
        ),
        subprocess.CompletedProcess([], 0, stdout="alice\n"),
        subprocess.CompletedProcess(
            [],
            0,
            stdout='[{"name": "Bug", "is_enabled": true}, {"name": "Task", "is_enabled": false}]',
        ),
        subprocess.CompletedProcess([], 1, stderr="HTTP 404: Not Found"),
    ]
    assert discover_metadata.main(["o/r"]) == 0
    assert capsys.readouterr().out.splitlines() == [
        "== labels ==",
        "bug\tBroken",
        "== milestones ==",
        "not a triage class — assigned by sks-plan / sks-milestone",
        "== projects (owner) ==",
        "5\tBoard",
        "== assignees ==",
        "== issue types (enabled) ==",
        "Bug",
        "== org issue fields ==",
        "no org issue fields",
    ]
    assert gh.calls[0] == [
        "gh",
        "label",
        "list",
        "--repo",
        "o/r",
        "--limit",
        "200",
        "--json",
        "name,description",
    ]
    assert gh.calls[2] == [
        "gh",
        "api",
        "--paginate",
        "repos/o/r/assignees",
        "--jq",
        ".[].login",
    ]


@pytest.mark.parametrize("argv", [[], [""]])
def test_a_missing_or_empty_repo_is_a_usage_error(load_script, argv):
    with pytest.raises(SystemExit) as exit:
        load_script(SCRIPT).main(argv)
    assert exit.value.code == 2
