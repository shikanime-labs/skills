import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = sorted((ROOT / "skills").glob("*/*/scripts/*.py"))


def test_the_catalog_still_has_scripts():
    assert SCRIPTS


@pytest.mark.parametrize(
    "script", SCRIPTS, ids=lambda path: f"{path.parents[1].name}/{path.name}"
)
def test_every_script_answers_help(script):
    answer = subprocess.run(
        [sys.executable, str(script), "--help"],
        check=False,
        capture_output=True,
        text=True,
    )
    assert answer.returncode == 0, answer.stderr
    assert "usage:" in answer.stdout
