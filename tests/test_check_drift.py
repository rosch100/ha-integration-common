"""Tests of scripts/check-drift.sh: a consumer repository must match the shared templates."""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent
SCRIPT = REPO / "scripts" / "check-drift.sh"
DOMAIN = "example"

# The identical copies of a consumer: target path -> source in this repository.
IDENTICAL: dict[str, str] = {
    "pytest.ini": "templates/pytest.ini",
    ".pre-commit-config.yaml": "templates/.pre-commit-config.yaml",
    ".coderabbit.yaml": "templates/coderabbit.yaml",
    ".github/dependabot.yml": "templates/github/dependabot.yml",
    ".github/workflows/actionlint.yml": "templates/github/workflows/actionlint.yml",
    ".github/workflows/auto-merge.yml": "templates/github/workflows/auto-merge.yml",
    "scripts/requirements-test.txt": "templates/requirements-test.txt",
    f"custom_components/{DOMAIN}/shutdown_calibration.py": "modules/shutdown_calibration.py",
    f"custom_components/{DOMAIN}/os_shutdown_measurement.py": (
        "modules/os_shutdown_measurement.py"
    ),
    f"custom_components/{DOMAIN}/os_shutdown_measure.py": "modules/os_shutdown_measure.py",
    f"custom_components/{DOMAIN}/controls.py": "modules/controls.py",
}


def _consumer(root: Path) -> Path:
    """Create a consumer repository that matches the shared templates exactly."""
    for target, source in IDENTICAL.items():
        destination = root / target
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(REPO / source, destination)
    ruff_section = (REPO / "templates/pyproject-ruff.toml").read_text(encoding="utf-8")
    (root / "pyproject.toml").write_text(
        '[project]\nname = "example"\n\n' + ruff_section, encoding="utf-8"
    )
    (root / ".gitignore").write_text(
        (REPO / "templates/gitignore-base").read_text(encoding="utf-8"),
        encoding="utf-8",
    )
    manifest = root / f"custom_components/{DOMAIN}/manifest.json"
    manifest.write_text('{"domain": "example"}\n', encoding="utf-8")
    return root


@pytest.fixture
def consumer(tmp_path: Path) -> Path:
    return _consumer(tmp_path / "consumer")


def _run(consumer: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["bash", str(SCRIPT), *args],
        cwd=consumer,
        capture_output=True,
        text=True,
        check=False,
    )


def _check(consumer: Path) -> subprocess.CompletedProcess[str]:
    return _run(consumer, str(REPO), DOMAIN)


def test_matching_consumer_passes(consumer: Path) -> None:
    result = _check(consumer)

    assert result.returncode == 0, result.stdout + result.stderr
    assert "stimmt mit den Vorlagen überein" in result.stdout


def test_changed_module_copy_fails(consumer: Path) -> None:
    copy = consumer / f"custom_components/{DOMAIN}/shutdown_calibration.py"
    copy.write_text(
        copy.read_text(encoding="utf-8") + "\n# local change\n", encoding="utf-8"
    )

    result = _check(consumer)

    assert result.returncode == 1
    assert "shutdown_calibration.py weicht von der gemeinsamen Vorlage" in result.stdout


def test_missing_identical_file_fails(consumer: Path) -> None:
    (consumer / "pytest.ini").unlink()

    result = _check(consumer)

    assert result.returncode == 1
    assert "pytest.ini fehlt" in result.stdout


def test_changed_template_copy_fails(consumer: Path) -> None:
    (consumer / "scripts").mkdir(exist_ok=True)
    (consumer / "scripts/requirements-test.txt").write_text(
        "pytest\n", encoding="utf-8"
    )

    result = _check(consumer)

    assert result.returncode == 1
    assert "scripts/requirements-test.txt weicht" in result.stdout


def test_changed_ruff_section_fails(consumer: Path) -> None:
    pyproject = consumer / "pyproject.toml"
    pyproject.write_text(
        pyproject.read_text(encoding="utf-8").replace(
            "line-length = 88", "line-length = 100"
        ),
        encoding="utf-8",
    )

    result = _check(consumer)

    assert result.returncode == 1
    assert "[tool.ruff] in pyproject.toml weicht" in result.stdout


def test_missing_pyproject_fails(consumer: Path) -> None:
    (consumer / "pyproject.toml").unlink()

    result = _check(consumer)

    assert result.returncode == 1
    assert "pyproject.toml fehlt" in result.stdout


def test_missing_gitignore_line_fails(consumer: Path) -> None:
    gitignore = consumer / ".gitignore"
    gitignore.write_text(
        gitignore.read_text(encoding="utf-8").replace("__pycache__/\n", ""),
        encoding="utf-8",
    )

    result = _check(consumer)

    assert result.returncode == 1
    assert "fehlt die gemeinsame Zeile: __pycache__/" in result.stdout


def test_missing_gitignore_fails(consumer: Path) -> None:
    (consumer / ".gitignore").unlink()

    result = _check(consumer)

    assert result.returncode == 1
    assert ".gitignore fehlt" in result.stdout


def test_missing_manifest_fails(consumer: Path) -> None:
    (consumer / f"custom_components/{DOMAIN}/manifest.json").unlink()

    result = _check(consumer)

    assert result.returncode == 1
    assert f"manifest.json fehlt (domain: {DOMAIN})" in result.stdout


def test_domain_argument_is_required(consumer: Path) -> None:
    result = _run(consumer, str(REPO))

    assert result.returncode != 0
    assert "usage: check-drift.sh" in result.stderr
