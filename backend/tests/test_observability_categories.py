"""Tests for observability categories."""

import pytest
from app.observability.categories import classify_failure, FAILURE_CATEGORIES


def test_validation_error_maps():
    assert classify_failure("validation error occurred") == "validation_error"


def test_stale_request_maps():
    assert classify_failure("Request is stale") == "stale_request"


def test_missing_input_maps():
    assert classify_failure("Missing required input: title") == "missing_input"


def test_missing_runtime_diff_maps():
    assert classify_failure("Missing required runtime diff") == "missing_input"


def test_hash_mismatch_maps():
    assert classify_failure("Hash mismatch detected") == "hash_mismatch"


def test_specialist_service_error_maps():
    assert classify_failure("Specialist service returned error") == "specialist_service_error"


def test_timeout_maps():
    assert classify_failure("Request timed out") == "timeout"


def test_unknown_fallback():
    assert classify_failure("something completely unexpected 12345") == "unknown_safe_failure"


def test_none_fallback():
    assert classify_failure(None) == "unknown_safe_failure"


def test_empty_fallback():
    assert classify_failure("") == "unknown_safe_failure"


def test_all_categories_are_strings():
    for cat in FAILURE_CATEGORIES:
        assert isinstance(cat, str)
        assert len(cat) > 0
