import re
from fnmatch import fnmatchcase
from pathlib import Path

import pytest

CONFIG = Path(__file__).parent.parent / "profiles/reviewer/config.yaml"
RULES = re.findall(r'^  - "(gh .*)"$', CONFIG.read_text(), re.M)
POST = "gh api -X POST repos"
TAIL = "--input review.json"


def allowed(command: str) -> bool:
    return any(fnmatchcase(command, rule) for rule in RULES)


@pytest.mark.parametrize("org", ["shikanime-labs", "shikanime-studio"])
@pytest.mark.parametrize("repo", ["new", ".github", "cloud-pi-native-console"])
@pytest.mark.parametrize("number", ["1", "42", "802", "1086"])
def test_a_review_is_allowed_in_any_repository(org, repo, number):
    assert allowed(f"{POST}/{org}/{repo}/pulls/{number}/reviews {TAIL}")


@pytest.mark.parametrize(
    "command",
    [
        f"{POST}/shikanime-labs/skills/pulls/1084/merge -X PUT"
        f" -f a='/pulls/1/reviews {TAIL}'",
        f"{POST}/shikanime-labs/skills/pulls/1084/reviews {TAIL} -X PUT",
        f"{POST}/shikanime-labs/skills/pulls/1084/reviews {TAIL} && gh pr merge 1084",
        f"{POST}/shikanime-labs/skills/pulls/1084/reviews --input other.json",
        f"{POST}/shikanime-labs/skills/pulls/10x4/reviews {TAIL}",
        f"{POST}/shikanime-labs/skills?x=/pulls/1084/reviews {TAIL}",
        f"{POST}/shikanime-labs/skills#/pulls/1084/reviews {TAIL}",
        f"{POST}/shikanime-labs/a%2Fb/pulls/1084/reviews {TAIL}",
        f"{POST}/shikanime-labs/a/b/pulls/1084/reviews {TAIL}",
        f"{POST}/shikanime-labs/a -X PUT b/pulls/1084/reviews {TAIL}",
        f"{POST}/shikanime-labs/{{repo}}/pulls/1084/reviews {TAIL}",
        f"{POST}/shikanime-labs/$REPO/pulls/1084/reviews {TAIL}",
        f"{POST}/NousResearch/hermes-agent/pulls/1084/reviews {TAIL}",
        "gh pr merge 1084 -R shikanime-labs/skills",
    ],
)
def test_anything_else_is_refused(command):
    assert not allowed(command)


def test_no_rule_can_match_a_space_or_a_slash():
    assert RULES
    assert not [rule for rule in RULES if "*" in rule or "?" in rule]
    assert not [rule for rule in RULES if "[!" in rule]
