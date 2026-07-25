"""Tests for unified diff parser."""

import pytest

from app.code_reviews.diff_parser import (
    DiffParseError,
    parse_unified_diff,
    summarize_parsed_diff,
)


SIMPLE_DIFF = """\
diff --git a/backend/app/auth/router.py b/backend/app/auth/router.py
--- a/backend/app/auth/router.py
+++ b/backend/app/auth/router.py
@@ -10,3 +10,5 @@ def login():
     pass
+def new_function():
+    return True
"""

MULTI_FILE_DIFF = """\
diff --git a/file1.py b/file1.py
--- a/file1.py
+++ b/file1.py
@@ -1,3 +1,4 @@
 line1
+added_line
 line3
diff --git a/file2.py b/file2.py
--- a/file2.py
+++ b/file2.py
@@ -5,3 +5,2 @@
 context
-removed_line
"""

NEW_FILE_DIFF = """\
diff --git a/new_file.py b/new_file.py
new file mode 100644
--- /dev/null
+++ b/new_file.py
@@ -0,0 +1,3 @@
+# New file
+def hello():
+    pass
"""

DELETED_FILE_DIFF = """\
diff --git a/old_file.py b/old_file.py
deleted file mode 100644
--- a/old_file.py
+++ /dev/null
@@ -1,2 +0,0 @@
-# Old file
-pass
"""

BINARY_DIFF = """\
diff --git a/image.png b/image.png
Binary files /dev/null and b/image.png differ
"""


def test_parse_simple_diff():
    parsed = parse_unified_diff(SIMPLE_DIFF)
    assert len(parsed.files) == 1
    assert parsed.files[0].new_path == "backend/app/auth/router.py"
    assert parsed.files[0].change_type == "modified"
    assert len(parsed.files[0].hunks) == 1
    assert len(parsed.files[0].hunks[0].added_lines) == 2


def test_extract_changed_files():
    parsed = parse_unified_diff(MULTI_FILE_DIFF)
    summary = summarize_parsed_diff(parsed)
    assert summary.file_count == 2
    assert "file1.py" in summary.files_changed
    assert "file2.py" in summary.files_changed


def test_extract_added_lines():
    parsed = parse_unified_diff(MULTI_FILE_DIFF)
    summary = summarize_parsed_diff(parsed)
    assert summary.added_lines == 1


def test_extract_removed_lines():
    parsed = parse_unified_diff(MULTI_FILE_DIFF)
    summary = summarize_parsed_diff(parsed)
    assert summary.removed_lines == 1


def test_extract_new_line_anchors():
    parsed = parse_unified_diff(SIMPLE_DIFF)
    hunk = parsed.files[0].hunks[0]
    # Added lines should have line numbers
    line_numbers = [ln for ln, _ in hunk.added_lines]
    assert all(n > 0 for n in line_numbers)


def test_reject_empty_diff():
    with pytest.raises(DiffParseError, match="Empty"):
        parse_unified_diff("")


def test_reject_whitespace_only():
    with pytest.raises(DiffParseError, match="Empty"):
        parse_unified_diff("   \n  ")


def test_reject_non_unified_diff():
    with pytest.raises(DiffParseError, match="Not a unified diff"):
        parse_unified_diff("This is not a diff at all.")


def test_handle_binary_diff():
    parsed = parse_unified_diff(BINARY_DIFF)
    assert len(parsed.files) == 1
    assert parsed.files[0].is_binary is True
    assert parsed.files[0].change_type == "binary"


def test_respects_max_diff_size():
    with pytest.raises(DiffParseError, match="exceeds maximum"):
        parse_unified_diff(SIMPLE_DIFF, max_chars=10)


def test_new_file_detection():
    parsed = parse_unified_diff(NEW_FILE_DIFF)
    assert parsed.files[0].change_type == "added"


def test_deleted_file_detection():
    parsed = parse_unified_diff(DELETED_FILE_DIFF)
    assert parsed.files[0].change_type == "deleted"


def test_summarize_simple():
    parsed = parse_unified_diff(SIMPLE_DIFF)
    summary = summarize_parsed_diff(parsed)
    assert summary.file_count == 1
    assert summary.added_lines == 2
    assert summary.removed_lines == 0
