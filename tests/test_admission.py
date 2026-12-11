import json
import subprocess

import pytest

SCRIPT = "software-development/sks-project/scripts/admission.py"


def board(has_next, total, nodes, owner="organization"):
    items = {
        "totalCount": total,
        "pageInfo": {"hasNextPage": has_next, "endCursor": "c1"},
        "nodes": nodes,
    }
    project = {"items": items}
    return json.dumps({"data": {owner: {"projectV2": project}}})


def card(status, number):
    return {
        "status": {"name": status},
        "content": {"number": number, "repository": {"nameWithOwner": "o/r"}},
    }


@pytest.mark.parametrize("limit,code,verdict", [(3, 0, "ADMIT"), (2, 1, "REFUSE")])
def test_the_verdict_counts_only_active_columns(
    gh, load_script, capsys, limit, code, verdict
):
    admission = load_script(SCRIPT)
    gh.results = [
        subprocess.CompletedProcess(
            [],
            0,
            stdout=board(
                False,
                3,
                [card("In progress", 7), card("In review", 8), card("Todo", 9)],
            ),
        )
    ]
    assert admission.main(["o", "5", str(limit)]) == code
    assert capsys.readouterr().out.splitlines() == [
        f"active=2 limit={limit} {verdict}",
        "  In progress  o/r#7",
        "  In review  o/r#8",
    ]
    assert gh.calls[0][-2:] == ["-F", "num=5"]


def test_json_output_follows_every_page_of_a_user_board(gh, load_script, capsys):
    admission = load_script(SCRIPT)
    gh.results = [
        subprocess.CompletedProcess(
            [], 0, stdout=board(True, 2, [card("In progress", 7)], owner="user")
        ),
        subprocess.CompletedProcess(
            [], 0, stdout=board(False, 2, [card("Done", 8)], owner="user")
        ),
    ]
    assert admission.main(["user:o", "5", "2", "--json"]) == 0
    assert json.loads(capsys.readouterr().out) == {
        "active": 1,
        "limit": 2,
        "verdict": "ADMIT",
        "cards": [{"status": "In progress", "repo": "o/r", "number": 7}],
    }
    assert "user(login: $login)" in gh.calls[0][4]
    assert "end=c1" in gh.calls[1]


@pytest.mark.parametrize(
    "answer,line",
    [
        (
            subprocess.CompletedProcess([], 1, stderr="gh: rate limited"),
            "gh: rate limited",
        ),
        (subprocess.CompletedProcess([], 0, stdout="{}"), "unexpected response shape"),
        (
            subprocess.CompletedProcess(
                [], 0, stdout=board(False, 2, [card("Todo", 7)])
            ),
            "partial board read: 1 of 2",
        ),
    ],
)
def test_a_failed_read_prints_no_verdict(gh, load_script, capsys, answer, line):
    gh.results = [answer]
    assert load_script(SCRIPT).main(["o", "5", "1"]) == 2
    captured = capsys.readouterr()
    assert captured.out == ""
    assert line in captured.err


def test_a_call_without_arguments_is_a_usage_error(load_script, capsys):
    with pytest.raises(SystemExit) as exit:
        load_script(SCRIPT).main([])
    assert exit.value.code == 2
    assert "usage:" in capsys.readouterr().err
