import subprocess

import pytest

SCRIPT = "productivity/sks-context/scripts/push.py"
OK = subprocess.CompletedProcess([], 0, stdout="")
ARGS = ["--repo", "o/r", "--branch", "b", "--push-as", "yorha-operator"]
OPEN = ["--title", "T", "--body-file", "body.md", "--label", "enhancement"]


def says(text):
    return subprocess.CompletedProcess([], 0, stdout=text)


def answers(pull=None):
    out = [
        says("shikanime\n"),
        says("abc\n"),
        says("abc"),
        OK,
        says("yorha-operator\n"),
        OK,
        OK,
        OK,
        says("abc\n"),
    ]
    if pull:
        out.insert(7, says(pull + "\n"))
    return out


@pytest.mark.parametrize(
    ("extra", "draft"), [(OPEN, True), (OPEN + ["--ready"], False)]
)
def test_pushes_and_opens_the_pull_request_as_the_named_account(
    gh, load_script, extra, draft
):
    gh.results = answers("https://github.com/o/r/pull/7")
    assert load_script(SCRIPT).main(ARGS + extra) == 0
    switches = [cmd[-1] for cmd in gh.calls if cmd[:3] == ["gh", "auth", "switch"]]
    assert switches == ["yorha-operator", "shikanime"]
    assert gh.calls[6] == ["jj", "git", "push", "-b", "b"]
    created = gh.calls[7]
    assert created[:3] == ["gh", "pr", "create"]
    assert gh.calls[8][-1] == "shikanime"
    assert gh.calls[9] == [
        "gh",
        "api",
        "repos/o/r/git/ref/heads/b",
        "--jq",
        ".object.sha",
    ]
    assert ("--draft" in created) is draft
    assert created[-2:] == ["--label", "enhancement"]


def test_restores_the_starting_identity_without_a_push_failure(gh, load_script, capsys):
    gh.results = answers()
    assert load_script(SCRIPT).main(ARGS) == 0
    assert "pull:" not in capsys.readouterr().out
    assert gh.calls[7] == [
        "gh",
        "auth",
        "switch",
        "--hostname",
        "github.com",
        "--user",
        "shikanime",
    ]


def test_stops_when_the_remote_head_is_not_the_local_commit(gh, load_script, capsys):
    gh.results = answers()
    gh.results[8] = says("zzz\n")
    assert load_script(SCRIPT).main(ARGS) == 1
    assert "remote head zzz is not the local commit abc" in capsys.readouterr().out
    assert gh.calls[7][-1] == "shikanime"


def test_stops_before_the_push_when_more_than_one_commit_is_above_the_base(
    gh, load_script
):
    gh.results = answers()
    gh.results[1] = says("abc\ndef\n")
    assert load_script(SCRIPT).main(ARGS) == 1
    assert [cmd for cmd in gh.calls if "push" in cmd] == []


def test_a_failed_push_still_restores_the_starting_identity(gh, load_script, capsys):
    gh.results = answers()
    gh.results[6] = subprocess.CompletedProcess(
        [], 1, stdout="", stderr="non-fast-forward"
    )
    assert load_script(SCRIPT).main(ARGS) == 1
    assert gh.calls[7][-1] == "shikanime"
    assert "non-fast-forward" in capsys.readouterr().out
