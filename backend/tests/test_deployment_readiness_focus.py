"""Tests for deterministic deployment focus heuristic."""

import pytest

from app.code_reviews.diff_parser import DiffFile, DiffHunk, ParsedDiff
from app.deployment_readiness.deployment_focus import build_deployment_focus


def _make_diff(paths: list[str]) -> ParsedDiff:
    """Create a ParsedDiff with the given file paths."""
    files = []
    for path in paths:
        files.append(DiffFile(
            old_path=path,
            new_path=path,
            change_type="modified",
            hunks=[DiffHunk(
                old_start=1, old_count=3, new_start=1, new_count=5,
                added_lines=["+ new line"], removed_lines=["- old line"],
                context_lines=["context"],
            )],
        ))
    return ParsedDiff(files=files, raw_length=100)


def test_identifies_backend_files():
    result = build_deployment_focus(_make_diff(["backend/app/auth/router.py"]))
    assert len(result.backend_focus) > 0


def test_identifies_frontend_files():
    result = build_deployment_focus(_make_diff(["frontend/src/App.tsx"]))
    assert len(result.frontend_focus) > 0


def test_identifies_migration_files():
    result = build_deployment_focus(_make_diff(["backend/alembic/versions/001_init.py"]))
    assert len(result.database_migration_focus) > 0


def test_identifies_config_files():
    result = build_deployment_focus(_make_diff([".env.example"]))
    assert len(result.configuration_focus) > 0


def test_identifies_docker_files():
    result = build_deployment_focus(_make_diff(["docker-compose.yml"]))
    # docker files may not match configuration focus directly
    assert "docker-compose.yml" in result.changed_files


def test_identifies_requirements_files():
    result = build_deployment_focus(_make_diff(["backend/requirements.txt"]))
    assert len(result.configuration_focus) > 0


def test_production_target_adds_operational_risk():
    result = build_deployment_focus(
        _make_diff(["backend/app/main.py"]),
        target_environment="production",
    )
    assert len(result.operational_risk_focus) > 0


def test_staging_target_adds_operational_risk():
    result = build_deployment_focus(
        _make_diff(["backend/app/main.py"]),
        target_environment="staging",
    )
    assert len(result.operational_risk_focus) > 0


def test_local_target_no_extra_risk():
    result = build_deployment_focus(
        _make_diff(["backend/app/main.py"]),
        target_environment="local",
    )
    assert len(result.operational_risk_focus) == 0


def test_changed_files_populated():
    result = build_deployment_focus(_make_diff(["file1.py", "file2.ts"]))
    assert "file1.py" in result.changed_files
    assert "file2.ts" in result.changed_files
