"""Run setup.sh on a copy of the files it edits, answering its prompts from stdin."""
from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import pytest

_ROOT = Path(__file__).parents[1]


@pytest.fixture
def project(tmp_path):
    for name in ("setup.sh", "pyproject.toml", "README.md", ".env.example"):
        shutil.copy(_ROOT / name, tmp_path)
    return tmp_path


def _run_setup(project, description="", author="", email="", env="n"):
    answers = [description, author, email, "n", env, "n"]  # the "n"s: don't open an editor, don't build the image
    return subprocess.run(
        ["bash", "setup.sh", "my_project"],
        cwd=project, input="\n".join(answers) + "\n", capture_output=True, text=True, check=True,
    )


def test_details_with_special_characters_are_saved(project):
    description = r'CI/CD "helper" for R&D in C:\tools, $5 @home'
    result = _run_setup(project, description, author="Ann / Bob & Co", email="ann@example.com")

    assert result.stderr == ""
    pyproject = (project / "pyproject.toml").read_text()
    assert r'description = "CI/CD \"helper\" for R&D in C:\\tools, $5 @home"' in pyproject
    assert 'authors = [{ name = "Ann / Bob & Co", email = "ann@example.com" }]' in pyproject
    title, blank, body = (project / "README.md").read_text().splitlines()[:3]
    assert title.startswith("# ")
    assert (blank, body) == ("", description)


def test_skipped_details_change_nothing(project):
    before = [line for line in (project / "pyproject.toml").read_text().splitlines() if line.startswith(("desc", "auth"))]
    _run_setup(project)
    after = (project / "pyproject.toml").read_text().splitlines()
    assert len(before) == 2 and set(before) <= set(after)


def test_env_file_is_created_but_never_overwritten(project):
    _run_setup(project, env="y")
    assert (project / ".env").read_text() == (project / ".env.example").read_text()

    (project / ".env").write_text("ANTHROPIC_API_KEY=mine\n")
    _run_setup(project, env="y")
    assert (project / ".env").read_text() == "ANTHROPIC_API_KEY=mine\n"
