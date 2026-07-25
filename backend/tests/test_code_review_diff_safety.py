"""Tests for diff safety precheck."""

import pytest

from app.code_reviews.diff_safety import scan_diff_for_sensitive_patterns


def _make_diff(added_line: str) -> str:
    return f"""\
diff --git a/app/config.py b/app/config.py
--- a/app/config.py
+++ b/app/config.py
@@ -1,2 +1,3 @@
 existing_line
+{added_line}
"""


def test_detect_private_key():
    diff = _make_diff("-----BEGIN RSA PRIVATE KEY-----")
    result = scan_diff_for_sensitive_patterns(diff)
    assert not result.is_safe
    assert any(f.category == "private_key" for f in result.findings)


def test_detect_hardcoded_password():
    diff = _make_diff('password = "SuperSecret123"')
    result = scan_diff_for_sensitive_patterns(diff)
    assert not result.is_safe
    assert any(f.category == "hardcoded_password" for f in result.findings)


def test_detect_api_key():
    diff = _make_diff('api_key = "sk-abc123xyz456def789"')
    result = scan_diff_for_sensitive_patterns(diff)
    assert not result.is_safe
    assert any(f.category == "api_key" for f in result.findings)


def test_detect_database_url_with_creds():
    diff = _make_diff("DATABASE_URL=postgresql://user:pass@host:5432/db")
    result = scan_diff_for_sensitive_patterns(diff)
    assert not result.is_safe
    assert any(f.category == "database_url_with_creds" for f in result.findings)


def test_secret_value_not_in_result():
    secret = 'api_key = "sk-VERY-SECRET-KEY-12345"'
    diff = _make_diff(secret)
    result = scan_diff_for_sensitive_patterns(diff)
    # Check that the actual secret value is NOT in any finding message or category
    for finding in result.findings:
        assert "sk-VERY-SECRET-KEY-12345" not in finding.message
        assert "sk-VERY-SECRET-KEY-12345" not in finding.category


def test_safe_diff_passes():
    diff = _make_diff("x = 42  # normal code")
    result = scan_diff_for_sensitive_patterns(diff)
    assert result.is_safe
    assert len(result.findings) == 0


def test_only_checks_added_lines():
    """Removed lines (starting with -) should not be flagged."""
    diff = """\
diff --git a/app/config.py b/app/config.py
--- a/app/config.py
+++ b/app/config.py
@@ -1,3 +1,2 @@
 existing_line
-password = "OldSecret"
"""
    result = scan_diff_for_sensitive_patterns(diff)
    assert result.is_safe


def test_detect_jwt_token():
    # A JWT-like token
    token = "eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiJ1c2VyIn0.abc123def456ghi789jkl"
    diff = _make_diff(f'token = "{token}"')
    result = scan_diff_for_sensitive_patterns(diff)
    assert not result.is_safe
    assert any(f.category == "jwt_token" for f in result.findings)


def test_detect_aws_key():
    diff = _make_diff("AWS_ACCESS_KEY_ID=AKIAIOSFODNN7EXAMPLE")
    result = scan_diff_for_sensitive_patterns(diff)
    assert not result.is_safe
    assert any(f.category == "cloud_secret" for f in result.findings)


def test_finding_has_file_path():
    diff = _make_diff('password = "secret123"')
    result = scan_diff_for_sensitive_patterns(diff)
    assert result.findings[0].file_path == "app/config.py"
