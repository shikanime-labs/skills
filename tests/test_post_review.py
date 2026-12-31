import json
from types import SimpleNamespace

import pytest

SCRIPT = "software-development/sks-review/scripts/post_review.py"
REVIEW = {"commit_id": "a" * 40, "event": "COMMENT", "body": "Fine.", "comments": []}


@pytest.fixture
def post(load_script, monkeypatch, tmp_path):
    calls = []

    def run(command, **options):
        calls.append((command, options["input"]))
        return SimpleNamespace(returncode=0)

    monkeypatch.setattr("subprocess.run", run)
    main = load_script(SCRIPT).main

    def call(*arguments, payload=REVIEW):
        path = tmp_path / "review.json"
        path.write_text(json.dumps(payload))
        return main([*arguments, str(path)])

    return SimpleNamespace(call=call, calls=calls)


@pytest.mark.parametrize(
    "repository",
    ["shikanime-labs/skills", "shikanime-labs/brand-new", "shikanime-studio/.github"],
)
def test_it_only_calls_the_reviews_endpoint(post, repository):
    assert post.call(repository, "1086") == 0
    [(command, body)] = post.calls
    endpoint = f"repos/{repository}/pulls/1086/reviews"
    assert command[:5] == ["gh", "api", "--method", "POST", endpoint]
    assert json.loads(body) == REVIEW


@pytest.mark.parametrize(
    "arguments",
    [
        ("NousResearch/hermes-agent", "1"),
        ("shikanime-labs-evil/skills", "1"),
        ("shikanime-labs/..", "1"),
        ("shikanime-labs/skills?x=", "1"),
        ("shikanime-labs/skills#", "1"),
        ("shikanime-labs/a%2Fb", "1"),
        ("shikanime-labs/skills/pulls/1/merge?", "1"),
        ("shikanime-labs/skills\n", "1"),
        ("shikanime-labs/skills", "1/merge?"),
        ("shikanime-labs/skills", "0"),
        ("shikanime-labs/skills", "1\n"),
        ("shikanime-labs/skills", "\u0661"),
        ("shikanime-labs/skills", "1", "-X", "PUT"),
        ("shikanime-labs/skills", "1", "--method=PUT"),
        ("shikanime-labs/skills", "1", "extra"),
    ],
)
def test_other_targets_and_options_are_refused(post, arguments):
    with pytest.raises(SystemExit):
        post.call(*arguments)
    assert not post.calls


@pytest.mark.parametrize(
    "change",
    [
        {"event": "MERGE"},
        {"event": None},
        {"commit_id": "abc123"},
        {"merge_method": "squash"},
    ],
)
def test_other_payloads_are_refused(post, change):
    with pytest.raises(SystemExit):
        post.call("shikanime-labs/skills", "1", payload=REVIEW | change)
    assert not post.calls
