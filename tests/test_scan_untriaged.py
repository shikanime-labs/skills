import json
import subprocess

import pytest

SCRIPT = "software-development/sks-triage/scripts/scan-untriaged.py"
ISSUE = {
    "number": 2,
    "body": "Body",
    "type": {"name": "Bug"},
    "labels": [{"name": "bug"}],
    "assignees": [{"login": "a"}],
    "issue_field_values": [],
}


def test_a_gap_is_only_what_the_repo_supports(load_script):
    gaps_for = load_script(SCRIPT).gaps_for
    pr = dict(ISSUE, pull_request={}, type=None, issue_field_values=None)
    assert gaps_for(dict(pr, labels=[], assignees=[]), 1, 1) == ["labels", "assignee"]
    assert gaps_for(ISSUE, 1, 0) == []
    assert gaps_for(dict(ISSUE, issue_field_values=None), 1, 1) == ["fields"]
    for empty in (None, "", " \n "):
        assert gaps_for(dict(ISSUE, body=empty), 1, 0) == ["body"]
    stripped = dict(ISSUE, labels=[], assignees=[], type=None)
    assert gaps_for(stripped, 0, 0) == ["labels", "assignee"]


def test_lists_each_item_with_its_missing_classes(gh, load_script, capsys):
    scan_untriaged = load_script(SCRIPT)
    gh.results = [
        subprocess.CompletedProcess(
            [], 0, stdout='[{"is_enabled": true}, {"is_enabled": false}]'
        ),
        subprocess.CompletedProcess([], 0, stdout="[]"),
        subprocess.CompletedProcess(
            [],
            0,
            stdout=json.dumps(
                [
                    dict(ISSUE, number=11, assignees=[]),
                    dict(ISSUE, number=12, pull_request={}, labels=[]),
                ]
            ),
        ),
    ]
    assert scan_untriaged.main(["o/r"]) == 0
    assert capsys.readouterr().out.splitlines() == [
        "# classes: type=1 fields=0",
        "11\tissue\tassignee",
        "12\tpr\tlabels",
    ]
    assert gh.calls[2] == [
        "gh",
        "api",
        "--paginate",
        "repos/o/r/issues?state=open&per_page=100",
    ]


def test_a_failed_gh_call_exits_one_with_its_stderr(gh, load_script, capsys):
    gh.results = [
        subprocess.CompletedProcess([], 0, stdout="[]"),
        subprocess.CompletedProcess([], 0, stdout="[]"),
        subprocess.CompletedProcess([], 1, stderr="gh: no access"),
    ]
    assert load_script(SCRIPT).main(["o/r"]) == 1
    assert capsys.readouterr().err == "gh: no access\n"


def test_a_call_without_arguments_is_a_usage_error(load_script, capsys):
    with pytest.raises(SystemExit) as exit:
        load_script(SCRIPT).main([])
    assert exit.value.code == 2
    assert "usage:" in capsys.readouterr().err
