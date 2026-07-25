"""Tests for the coverage focus heuristic."""

import pytest

from app.code_reviews.diff_parser import DiffFile, DiffHunk, ParsedDiff
from app.test_plans.coverage_focus import CoverageFocusResult, compute_coverage_focus


def _make_parsed_diff(paths: list[str]) -> ParsedDiff:
    """Create a minimal ParsedDiff with the given file paths."""
    files = []
    for p in paths:
        files.append(
            DiffFile(
                old_path=p,
                new_path=p,
                change_type="modified",
                hunks=[
                    DiffHunk(
                        old_start=1,
                        old_count=1,
                        new_start=1,
                        new_count=2,
                        added_lines=[(2, "+new line")],
                        removed_lines=[],
                        context_lines=[],
                    )
                ],
            )
        )
    return ParsedDiff(files=files, raw_length=100)


def test_backend_router_categorized():
    diff = _make_parsed_diff(["backend/app/auth/router.py"])
    result = compute_coverage_focus(diff)
    assert "backend/app/auth/router.py" in result.changed_files
    assert len(result.api_focus) > 0
    assert len(result.backend_focus) > 0
    assert len(result.security_focus) > 0


def test_backend_service_categorized():
    diff = _make_parsed_diff(["backend/app/projects/service.py"])
    result = compute_coverage_focus(diff)
    assert len(result.backend_focus) > 0


def test_backend_model_categorized():
    diff = _make_parsed_diff(["backend/app/models.py"])
    result = compute_coverage_focus(diff)
    assert len(result.database_focus) > 0
    assert len(result.backend_focus) > 0


def test_frontend_page_categorized():
    diff = _make_parsed_diff(["frontend/src/pages/LoginPage.tsx"])
    result = compute_coverage_focus(diff)
    assert len(result.frontend_focus) > 0


def test_frontend_api_client_categorized():
    diff = _make_parsed_diff(["frontend/src/api/client.ts"])
    result = compute_coverage_focus(diff)
    assert len(result.api_focus) > 0
    assert len(result.frontend_focus) > 0


def test_test_file_categorized():
    diff = _make_parsed_diff(["backend/tests/test_auth.py"])
    result = compute_coverage_focus(diff)
    assert len(result.test_focus) > 0


def test_config_file_categorized():
    diff = _make_parsed_diff(["backend/app/config.py"])
    result = compute_coverage_focus(diff)
    assert len(result.config_focus) > 0


def test_multiple_files_categorized():
    diff = _make_parsed_diff([
        "backend/app/auth/router.py",
        "frontend/src/pages/LoginPage.tsx",
        "backend/tests/test_auth.py",
    ])
    result = compute_coverage_focus(diff)
    assert len(result.changed_files) == 3
    assert len(result.backend_focus) > 0
    assert len(result.frontend_focus) > 0
    assert len(result.test_focus) > 0


def test_empty_diff_returns_empty_focus():
    diff = ParsedDiff(files=[], raw_length=0)
    result = compute_coverage_focus(diff)
    assert result.changed_files == []
    assert result.backend_focus == []
    assert result.frontend_focus == []


def test_security_file_categorized():
    diff = _make_parsed_diff(["backend/app/security/dependencies.py"])
    result = compute_coverage_focus(diff)
    assert len(result.security_focus) > 0
