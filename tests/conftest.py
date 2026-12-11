import runpy
import subprocess
from pathlib import Path
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="session")
def load_script():
    """Load a skill script as a namespace; a hyphenated file name is not importable."""

    def load(relative):
        return SimpleNamespace(**runpy.run_path(str(ROOT / "skills" / relative)))

    return load


@pytest.fixture
def gh(monkeypatch):
    fake = SimpleNamespace(calls=[], results=[])

    def run(cmd, *, check=False, **_):
        fake.calls.append(cmd)
        result = fake.results.pop(0)
        if check and result.returncode:
            raise subprocess.CalledProcessError(
                result.returncode, cmd, result.stdout, result.stderr
            )
        return result

    monkeypatch.setattr(subprocess, "run", run)
    return fake
