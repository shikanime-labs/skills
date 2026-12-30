import stat

import pytest

SCRIPT = "productivity/sks-harness/scripts/profile_env.py"
VALUE = "s3'cr\\et"


@pytest.fixture
def home(tmp_path, monkeypatch):
    monkeypatch.setenv("TOKEN_A", VALUE)
    monkeypatch.delenv("TOKEN_B", raising=False)
    (tmp_path / "config.yaml").write_text(
        "a: Bearer ${env:TOKEN_A}\nb: ${env:TOKEN_B}\n# c: ${env:TOKEN_C}\n"
    )
    (tmp_path / ".env").write_text('TOKEN_B="from-file"\n')
    coder = tmp_path / "profiles" / "coder"
    coder.mkdir(parents=True)
    (coder / ".env").write_text("# mine\nOTHER=1\nexport TOKEN_A=old\nTOKEN_A=older")
    (tmp_path / "profiles" / "new").mkdir()
    (tmp_path / "profiles" / ".deleted").mkdir()
    return tmp_path


def test_check_names_the_problems_and_writes_nothing(home, load_script, capsys):
    before = (home / "profiles/coder/.env").read_text()
    assert load_script(SCRIPT).main(["--home", str(home)]) == 1
    out = capsys.readouterr().out
    assert "coder: TOKEN_A differs" in out
    assert "new: TOKEN_B missing" in out
    assert VALUE not in out and "from-file" not in out and "TOKEN_C" not in out
    assert (home / "profiles/coder/.env").read_text() == before
    assert not (home / "profiles/new/.env").exists()


def test_apply_replaces_only_the_named_keys(home, load_script, capsys):
    script = load_script(SCRIPT)
    assert script.main(["--home", str(home), "--apply"]) == 0
    coder = home / "profiles/coder/.env"
    assert coder.read_text().startswith("# mine\nOTHER=1\n")
    assert coder.read_text().count("TOKEN_A") == 1
    assert script.values(coder)["TOKEN_A"] == VALUE
    assert "TOKEN_B='from-file'\n" in (home / "profiles/new/.env").read_text()
    assert not (home / "profiles/.deleted/.env").exists()
    assert stat.S_IMODE(coder.stat().st_mode) == 0o600
    written = coder.read_bytes()
    capsys.readouterr()
    assert script.main(["--home", str(home), "--apply"]) == 0
    assert "written" not in capsys.readouterr().out
    assert coder.read_bytes() == written


def test_a_profile_home_covers_the_whole_installation(home, load_script, capsys):
    load_script(SCRIPT).main(["--home", str(home / "profiles/coder")])
    out = capsys.readouterr().out
    assert "default: TOKEN_A missing" in out and "new: TOKEN_A missing" in out


def test_reports_a_credential_without_a_source(home, load_script, capsys):
    (home / ".env").unlink()
    assert load_script(SCRIPT).main(["--home", str(home), "--apply"]) == 1
    assert "no value found for TOKEN_B" in capsys.readouterr().err
