"""Tests for bump_ci_dependency.py (run with: uv run --no-project --with pytest pytest scripts)."""

from __future__ import annotations

from pathlib import Path

import pytest

from bump_ci_dependency import main, update_manifest

CI = "git+https://github.com/acoular/ci.git"


def bump(tmp_path: Path, text: str, package: str, tag: str) -> tuple[bool, str]:
    manifest = tmp_path / "pyproject.toml"
    manifest.write_text(text)
    changed = update_manifest(manifest, package, tag)
    return changed, manifest.read_text()


def test_old_root_layout_pin_gets_subdirectory(tmp_path):
    # acoular's lint group still points at ruff-v1.0, from when the package was the repository root
    changed, text = bump(tmp_path, f'lint = ["acoular-ruff @ {CI}@ruff-v1.0"]\n', "acoular-ruff", "ruff-v1.1")
    assert changed
    assert text == f'lint = ["acoular-ruff @ {CI}@ruff-v1.1#subdirectory=packages/acoular-ruff"]\n'


def test_existing_subdirectory_is_kept(tmp_path):
    before = f'docs = ["acoular-sphinx @ {CI}@sphinx-v1.5#subdirectory=packages/acoular-sphinx"]\n'
    changed, text = bump(tmp_path, before, "acoular-sphinx", "sphinx-v1.7")
    assert changed
    assert text == before.replace("sphinx-v1.5", "sphinx-v1.7")


def test_dependency_list_entry_with_trailing_comma(tmp_path):
    before = f'dependencies = [\n    "acoular-brand @ {CI}@brand-v1.1#subdirectory=packages/acoular-brand",\n    "graphviz>=0.21",\n]\n'
    changed, text = bump(tmp_path, before, "acoular-brand", "brand-v1.2")
    assert changed
    assert text == before.replace("brand-v1.1", "brand-v1.2")


def test_other_packages_are_untouched(tmp_path):
    before = (
        f'lint = ["acoular-ruff @ {CI}@ruff-v1.0"]\n'
        f'docs = ["acoular-sphinx @ {CI}@sphinx-v1.5#subdirectory=packages/acoular-sphinx"]\n'
    )
    changed, text = bump(tmp_path, before, "acoular-sphinx", "sphinx-v1.7")
    assert changed
    assert 'acoular-ruff @ git+https://github.com/acoular/ci.git@ruff-v1.0"' in text
    assert "sphinx-v1.7#subdirectory=packages/acoular-sphinx" in text


def test_uv_source_table_without_subdirectory(tmp_path):
    before = '[tool.uv.sources]\nacoular-ruff = { git = "https://github.com/acoular/ci.git", tag = "ruff-v1.0" }\n'
    changed, text = bump(tmp_path, before, "acoular-ruff", "ruff-v1.1")
    assert changed
    assert 'tag = "ruff-v1.1"' in text
    assert 'subdirectory = "packages/acoular-ruff"' in text


def test_uv_source_table_with_subdirectory(tmp_path):
    before = (
        "[tool.uv.sources]\n"
        'acoular-sphinx = { git = "https://github.com/acoular/ci.git", tag = "sphinx-v1.5", '
        'subdirectory = "packages/acoular-sphinx" }\n'
    )
    changed, text = bump(tmp_path, before, "acoular-sphinx", "sphinx-v1.7")
    assert changed
    assert text == before.replace("sphinx-v1.5", "sphinx-v1.7")


def test_uv_source_on_a_branch_is_untouched(tmp_path):
    before = '[tool.uv.sources]\nacoular-ruff = { git = "https://github.com/acoular/ci.git", branch = "main" }\n'
    assert bump(tmp_path, before, "acoular-ruff", "ruff-v1.1") == (False, before)


def test_manifest_without_package_is_unchanged(tmp_path):
    before = 'dependencies = ["numpy"]\n'
    assert bump(tmp_path, before, "acoular-ruff", "ruff-v1.1") == (False, before)


def test_bumping_twice_is_stable(tmp_path):
    _, once = bump(tmp_path, f'lint = ["acoular-ruff @ {CI}@ruff-v1.0"]\n', "acoular-ruff", "ruff-v1.1")
    changed, twice = bump(tmp_path, once, "acoular-ruff", "ruff-v1.1")
    assert not changed
    assert twice == once


def test_main_rejects_tag_without_version(tmp_path, monkeypatch):
    monkeypatch.setattr("sys.argv", ["bump", "--root", str(tmp_path), "--package", "acoular-ruff", "--tag", "ruff"])
    with pytest.raises(SystemExit):
        main()
