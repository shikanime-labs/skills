import json
import subprocess

import pytest

SCRIPT = "productivity/sks-iterate/scripts/board-pull.py"


def page(has_next, total, nodes):
    items = {
        "totalCount": total,
        "pageInfo": {"hasNextPage": has_next, "endCursor": "c1"},
        "nodes": nodes,
    }
    project = {"id": "PVT_1", "title": "Roadmap", "items": items}
    return json.dumps({"data": {"organization": {"projectV2": project}}})


def card(number, status):
    content = {"number": number, "repository": {"nameWithOwner": "o/r"}}
    return {"status": {"name": status}, "content": content}


def test_reads_every_page_then_summarizes(tmp_path, gh, load_script, capsys):
    board_pull = load_script(SCRIPT)
    gh.results = [
        subprocess.CompletedProcess([], 0, stdout=page(True, 2, [card(7, "Todo")])),
        subprocess.CompletedProcess([], 0, stdout=page(False, 2, [card(8, "Done")])),
    ]
    out = tmp_path / "board.json"
    assert board_pull.main(["o", "5", str(out)]) == 0
    assert gh.calls[0][-2:] == ["-F", "num=5"]
    assert "end=c1" in gh.calls[1]
    assert len(json.loads(out.read_text())) == 2
    assert capsys.readouterr().out.splitlines() == [
        "project: PVT_1 Roadmap",
        "cards: 2 / total 2",
    ]


def test_ledger_lines_cover_the_cards_that_are_not_done(
    tmp_path, gh, load_script, capsys, monkeypatch
):
    monkeypatch.setenv("LEDGER", "1")
    gh.results = [
        subprocess.CompletedProcess(
            [], 0, stdout=page(False, 2, [card(7, "Todo"), card(8, "Done")])
        ),
        subprocess.CompletedProcess(
            [], 0, stdout="- [ ] one\n- [x] two\n- [X] three\n"
        ),
        subprocess.CompletedProcess([], 0, stdout=""),
    ]
    out = tmp_path / "board.json"
    assert load_script(SCRIPT).main(["o", "5", str(out)]) == 0
    assert capsys.readouterr().out.splitlines()[2:] == [
        "o/r#7 [Todo/-] boxes=2/3",
        "    last: (no comments)",
    ]


@pytest.mark.parametrize(
    "answer,code,line",
    [
        (
            subprocess.CompletedProcess([], 1, stderr="gh: rate limited"),
            1,
            "QUERY FAILED (first page)",
        ),
        (
            subprocess.CompletedProcess([], 0, stdout="not json"),
            2,
            "PARSE FAILED on a page",
        ),
        (
            subprocess.CompletedProcess(
                [], 0, stdout=page(False, 3, [card(7, "Todo")])
            ),
            3,
            "cards: 1 / total 3",
        ),
    ],
)
def test_exit_codes_name_the_failure(
    tmp_path, gh, load_script, capsys, answer, code, line
):
    gh.results = [answer]
    out = tmp_path / "board.json"
    assert load_script(SCRIPT).main(["o", "5", str(out)]) == code
    assert line in capsys.readouterr().out


def test_a_call_without_arguments_is_a_usage_error(load_script, capsys):
    with pytest.raises(SystemExit) as exit:
        load_script(SCRIPT).main([])
    assert exit.value.code == 2
    assert "usage:" in capsys.readouterr().err
