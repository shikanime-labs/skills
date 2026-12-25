import json
import subprocess

SCRIPT = "autonomous-ai-agents/sks-selfupdate/scripts/verify-revision.py"
OK = subprocess.CompletedProcess([], 0, stdout="")
FAIL = subprocess.CompletedProcess([], 1, stdout="", stderr="E501 a.py")


def catalog(tmp_path, package_name="alpha"):
    skill = tmp_path / "skills" / "tools" / "alpha"
    (skill / "evals").mkdir(parents=True)
    (skill / "SKILL.md").write_text("---\nname: alpha\n---\n")
    (skill / "evals" / "evals.json").write_text(
        json.dumps({"skill_name": "alpha", "evals": [{"id": 1}]})
    )
    (tmp_path / "skills.json").write_text(
        json.dumps({"skills": [{"name": "alpha", "path": "skills/tools/alpha"}]})
    )
    (tmp_path / "package.json").write_text(
        json.dumps({"agents": {"skills": [{"name": package_name}]}})
    )


def test_takes_the_paths_git_lists_and_skips_a_deleted_one(
    gh, load_script, monkeypatch, tmp_path
):
    verify = load_script(SCRIPT)
    monkeypatch.chdir(tmp_path)
    (tmp_path / "kept.py").write_text("x = 1\n")
    listed = subprocess.CompletedProcess([], 0, stdout="gone.py\nkept.py\n")
    gh.results = [listed, OK, OK]
    assert verify.file_gates(verify.changed_paths([])) is True
    assert gh.calls == [
        ["git", "diff", "--name-only"],
        ["uvx", "ruff@latest", "check", "kept.py"],
        ["uvx", "ruff@latest", "format", "--check", "kept.py"],
    ]


def test_checks_markdown_with_the_rumdl_the_workspace_cache_names(
    gh, load_script, monkeypatch, tmp_path
):
    verify = load_script(SCRIPT)
    monkeypatch.chdir(tmp_path)
    (tmp_path / ".rumdl_cache" / "0.3.10").mkdir(parents=True)
    (tmp_path / "skill.md").write_text("# Skill\n")
    gh.results = [OK]
    assert verify.file_gates(["skill.md"]) is True
    assert gh.calls == [["uvx", "rumdl@0.3.10", "check", "skill.md"]]


def test_a_failing_tool_fails_the_file_gates(
    gh, load_script, monkeypatch, tmp_path, capsys
):
    verify = load_script(SCRIPT)
    monkeypatch.chdir(tmp_path)
    (tmp_path / "a.py").write_text("x = 1\n")
    gh.results = [FAIL, OK]
    assert verify.file_gates(["a.py"]) is False
    assert "E501 a.py" in capsys.readouterr().out
    assert gh.calls[1] == ["uvx", "ruff@latest", "format", "--check", "a.py"]


def test_a_syntax_error_fails_the_python_file(
    gh, load_script, monkeypatch, tmp_path, capsys
):
    verify = load_script(SCRIPT)
    monkeypatch.chdir(tmp_path)
    (tmp_path / "a.py").write_text("def (:\n")
    gh.results = [FAIL, OK]
    assert verify.file_gates(["a.py"]) is False
    assert "FAIL compile a.py" in capsys.readouterr().out


def test_broken_json_fails_without_running_a_tool(
    gh, load_script, monkeypatch, tmp_path, capsys
):
    verify = load_script(SCRIPT)
    monkeypatch.chdir(tmp_path)
    (tmp_path / "b.json").write_text("{")
    assert verify.file_gates(["b.json"]) is False
    assert gh.calls == []
    assert "FAIL json b.json" in capsys.readouterr().out


def test_registry_gates_pass_on_a_consistent_catalog(
    load_script, monkeypatch, tmp_path, capsys
):
    verify = load_script(SCRIPT)
    monkeypatch.chdir(tmp_path)
    catalog(tmp_path)
    assert verify.registry_gates() is True
    assert capsys.readouterr().out.count("PASS") == 5


def test_registry_gates_name_the_sides_that_differ(
    load_script, monkeypatch, tmp_path, capsys
):
    verify = load_script(SCRIPT)
    monkeypatch.chdir(tmp_path)
    catalog(tmp_path, package_name="beta")
    assert verify.registry_gates() is False
    out = capsys.readouterr().out
    assert "FAIL pkg==registry: only-left=['alpha'] only-right=['beta']" in out
    assert "PASS registry==disk" in out


def test_main_exits_one_when_a_gate_fails(load_script, monkeypatch, tmp_path, capsys):
    verify = load_script(SCRIPT)
    monkeypatch.chdir(tmp_path)
    catalog(tmp_path, package_name="beta")
    (tmp_path / "bad.json").write_text("{")
    assert verify.main(["bad.json"]) == 1
    assert "verdict: fail" in capsys.readouterr().out
