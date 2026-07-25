"""Tests for deterministic security test focus heuristic."""

import pytest

from app.code_reviews.diff_parser import DiffFile, DiffHunk, ParsedDiff
from app.security_test_plans.security_focus import build_security_test_focus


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


def test_identifies_auth_files():
    result = build_security_test_focus(_make_diff(["backend/app/auth/router.py"]))
    assert len(result.authentication_focus) > 0


def test_identifies_project_ownership_files():
    result = build_security_test_focus(_make_diff(["backend/app/projects/service.py"]))
    assert len(result.authorization_focus) > 0


def test_identifies_router_files():
    result = build_security_test_focus(_make_diff(["backend/app/test_plans/router.py"]))
    assert len(result.api_security_focus) > 0


def test_identifies_audit_files():
    result = build_security_test_focus(_make_diff(["backend/app/audit/router.py"]))
    assert len(result.audit_logging_focus) > 0


def test_identifies_config_files():
    result = build_security_test_focus(_make_diff(["backend/app/config.py"]))
    assert len(result.secrets_and_config_focus) > 0


def test_identifies_schema_model_files():
    result = build_security_test_focus(_make_diff(["backend/app/models.py"]))
    assert len(result.input_validation_focus) > 0


def test_identifies_security_files():
    result = build_security_test_focus(_make_diff(["backend/app/security/dependencies.py"]))
    assert len(result.data_protection_focus) > 0


def test_identifies_dependency_files():
    result = build_security_test_focus(_make_diff(["requirements.txt"]))
    assert len(result.dependency_security_focus) > 0


def test_identifies_migration_files():
    result = build_security_test_focus(_make_diff(["backend/alembic/versions/001_init.py"]))
    assert len(result.deployment_security_focus) > 0


def test_empty_diff_returns_empty_focus():
    result = build_security_test_focus(ParsedDiff(files=[], raw_length=0))
    assert result.changed_files == []
    assert result.authentication_focus == []


def test_multiple_files_categorized():
    result = build_security_test_focus(_make_diff([
        "backend/app/auth/router.py",
        "backend/app/projects/service.py",
        "backend/app/config.py",
    ]))
    assert len(result.changed_files) == 3
    assert len(result.authentication_focus) > 0
    assert len(result.authorization_focus) > 0
    assert len(result.secrets_and_config_focus) > 0
