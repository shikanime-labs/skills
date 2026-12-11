import json
import subprocess

import pytest

SCRIPT = "devops/sks-land/scripts/land.py"
HEAD, SQUASH, PARENT, TREE = "a" * 40, "b" * 40, "c" * 40, "d" * 40
SUBJECT = "Add the landing script"
TRAILER = "Signed-off-by: YoRHa Operator <yorha@example.org>"
BODY = f"One paragraph.\n\n{TRAILER}"
MESSAGE = f"{SUBJECT}\n\n{BODY}\n"
OPEN = {
    "state": "open",
    "draft": False,
    "head": {"sha": HEAD, "ref": "b"},
    "merged": False,
    "mergeable_state": "clean",
}
MERGED = dict(OPEN, state="closed", merged=True, merge_commit_sha=SQUASH)
APPROVED = {
    "data": {
        "repository": {
            "pullRequest": {
                "reviewDecision": "APPROVED",
                "reviewThreads": {"nodes": [{"isResolved": True}]},
            }
        }
    }
}
GREEN = {
    "check_runs": [
        {"name": "ci", "status": "completed", "conclusion": "success"},
        {"name": "pkgs", "status": "completed", "conclusion": "skipped"},
    ]
}
RED = {"check_runs": [{"name": "gate", "status": "completed", "conclusion": "failure"}]}
ARGS = ["--repo", "o/r", "--pr", "7", "--head", HEAD]


def says(text):
    return subprocess.CompletedProcess([], 0, stdout=text)


def js(value):
    return says(json.dumps(value))


OK = subprocess.CompletedProcess([], 0, stdout="", stderr="")


def landing(*, state=OPEN, runs=GREEN, trees=(TREE, TREE), kept=MESSAGE, extra=()):
    return [
        says(MESSAGE),
        js(state),
        js(state),
        js(APPROVED),
        js(runs),
        OK,
        js(MERGED),
        OK,
        says(" ".join(trees) + "\n"),
        *extra,
        js({"commit": {"message": kept}}),
    ]


def merges(gh):
    return [cmd for cmd in gh.calls if cmd[2].endswith("/pulls/7/merge")]


def test_check_names_every_failing_gate(gh, load_script, capsys):
    gh.results = [
        js(
            dict(
                OPEN,
                state="closed",
                draft=True,
                head={"sha": "e" * 40, "ref": "b"},
                mergeable_state="blocked",
            )
        ),
        js(
            {
                "data": {
                    "repository": {
                        "pullRequest": {
                            "reviewDecision": "REVIEW_REQUIRED",
                            "reviewThreads": {"nodes": [{"isResolved": False}]},
                        }
                    }
                }
            }
        ),
        js(
            {
                "check_runs": [
                    {"name": "ci", "status": "in_progress", "conclusion": None},
                    *RED["check_runs"],
                ]
            }
        ),
    ]
    assert load_script(SCRIPT).main(["check", *ARGS]) == 1
    out = capsys.readouterr().out
    for named in (
        "the pull request is closed",
        "is a draft",
        "head is eeeeeeeeeeee, not the signed aaaaaaaaaaaa",
        "merge state is blocked",
        "review decision is REVIEW_REQUIRED",
        "1 review threads are unresolved",
        "checks are not green: ci, gate",
    ):
        assert named in out
    assert gh.calls[1][5:] == ["-F", "owner=o", "-F", "name=r", "-F", "number=7"]


def test_check_passes_a_clean_head(gh, load_script, capsys):
    gh.results = [js(OPEN), js(APPROVED), js(GREEN)]
    assert load_script(SCRIPT).main(["check", *ARGS]) == 0
    assert capsys.readouterr().out == f"#7 is landable at {HEAD[:12]}\n"


def test_land_merges_pinned_to_the_signed_head_and_proves_the_tree(
    gh, load_script, capsys
):
    gh.results = landing()
    assert load_script(SCRIPT).main(["land", *ARGS]) == 0
    merge = merges(gh)[0]
    assert "PUT" in merge
    assert "merge_method=squash" in merge
    assert f"sha={HEAD}" in merge
    assert f"commit_title={SUBJECT} (#7)" in merge
    assert f"commit_message={BODY}" in merge
    out = capsys.readouterr().out
    assert (
        out == f"merged #7 as {SQUASH[:12]}: the landed tree equals the signed tree\n"
    )


def test_land_proves_a_moved_main_by_merging_the_head_onto_it(gh, load_script, capsys):
    gh.results = landing(
        trees=(TREE, "e" * 40), extra=[says(PARENT + "\n"), says(TREE + "\n")]
    )
    assert load_script(SCRIPT).main(["land", *ARGS]) == 0
    assert ["git", "merge-tree", "--write-tree", PARENT, HEAD] in gh.calls
    assert f"merged onto {PARENT[:12]}" in capsys.readouterr().out


def test_land_stops_on_a_tree_that_is_neither(gh, load_script, capsys):
    gh.results = landing(
        trees=(TREE, "e" * 40), extra=[says(PARENT + "\n"), says("f" * 40 + "\n")]
    )
    assert load_script(SCRIPT).main(["land", *ARGS]) == 1
    assert "STOP: landed tree dddddddddddd is neither" in capsys.readouterr().out


def test_land_stops_before_the_merge_on_a_red_gate(gh, load_script, capsys):
    gh.results = landing(runs=RED)
    assert load_script(SCRIPT).main(["land", *ARGS]) == 1
    assert merges(gh) == []
    assert "STOP: checks are not green: gate" in capsys.readouterr().out


def test_land_reports_a_refused_merge_verbatim(gh, load_script, capsys):
    refused = subprocess.CompletedProcess(
        [], 1, stdout="", stderr="gh: HTTP 405: Pull Request is not mergeable\n"
    )
    gh.results = landing()[:5] + [refused]
    assert load_script(SCRIPT).main(["land", *ARGS]) == 1
    assert "HTTP 405: Pull Request is not mergeable" in capsys.readouterr().out


def test_land_discloses_a_trailer_the_landed_message_lost(gh, load_script, capsys):
    gh.results = landing(kept=f"{SUBJECT} (#7)\n\nOne paragraph.\n")
    assert load_script(SCRIPT).main(["land", *ARGS]) == 1
    assert f"DEFECT: the landed message lost {TRAILER}" in capsys.readouterr().out


def test_land_proves_an_already_merged_pull_request_without_merging_again(
    gh, load_script
):
    gh.results = [
        says(MESSAGE),
        js(MERGED),
        OK,
        says(f"{TREE} {TREE}\n"),
        js({"commit": {"message": MESSAGE}}),
    ]
    assert load_script(SCRIPT).main(["land", *ARGS]) == 0
    assert merges(gh) == []


@pytest.mark.parametrize(
    ("state", "code", "said"),
    [
        (MERGED, 0, "deleted b\n"),
        (OPEN, 1, "STOP: #7 is not merged, so b stays\n"),
    ],
)
def test_cleanup_deletes_the_branch_only_once_merged(
    gh, load_script, capsys, state, code, said
):
    gh.results = [
        js(state),
        OK,
        subprocess.CompletedProcess(
            [], 1, stdout="", stderr="gh: Not Found (HTTP 404)\n"
        ),
    ]
    assert load_script(SCRIPT).main(["cleanup", "--repo", "o/r", "--pr", "7"]) == code
    deleted = ["gh", "api", "-X", "DELETE", "repos/o/r/git/refs/heads/b"] in gh.calls
    assert deleted is (code == 0)
    assert capsys.readouterr().out == said


def test_cleanup_stops_when_the_branch_survives(gh, load_script, capsys):
    gh.results = [js(MERGED), OK, OK]
    assert load_script(SCRIPT).main(["cleanup", "--repo", "o/r", "--pr", "7"]) == 1
    assert capsys.readouterr().out == "STOP: b still exists\n"


@pytest.mark.parametrize("head", [None, "abc"])
def test_check_and_land_need_a_full_commit_id(gh, load_script, head):
    args = [
        "land",
        "--repo",
        "o/r",
        "--pr",
        "7",
        *([] if head is None else ["--head", head]),
    ]
    with pytest.raises(SystemExit):
        load_script(SCRIPT).main(args)
    assert gh.calls == []
