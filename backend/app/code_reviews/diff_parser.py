"""Deterministic unified diff parser.

Parses unified diff text into structured data without executing content,
reading files from disk, or calling git.
"""

from dataclasses import dataclass, field


@dataclass
class DiffHunk:
    """A single hunk from a unified diff."""
    old_start: int
    old_count: int
    new_start: int
    new_count: int
    added_lines: list[tuple[int, str]] = field(default_factory=list)
    removed_lines: list[tuple[int, str]] = field(default_factory=list)
    context_lines: list[tuple[int, str]] = field(default_factory=list)


@dataclass
class DiffFile:
    """A single file entry from a unified diff."""
    old_path: str | None
    new_path: str | None
    change_type: str  # "added", "modified", "deleted", "renamed", "binary"
    hunks: list[DiffHunk] = field(default_factory=list)
    is_binary: bool = False


@dataclass
class ParsedDiff:
    """Complete parsed unified diff."""
    files: list[DiffFile] = field(default_factory=list)
    raw_length: int = 0


@dataclass
class DiffSummary:
    """Summary of a parsed diff."""
    files_changed: list[str] = field(default_factory=list)
    file_count: int = 0
    added_lines: int = 0
    removed_lines: int = 0


class DiffParseError(Exception):
    """Raised when diff input cannot be parsed."""

    def __init__(self, message: str = "Failed to parse diff"):
        self.message = message
        super().__init__(self.message)


def parse_unified_diff(diff_text: str, max_chars: int = 60000) -> ParsedDiff:
    """Parse a unified diff into structured data.

    Rules:
    - Empty diff is rejected.
    - Non-unified diff is rejected.
    - Diff larger than max_chars is rejected.
    - Binary diffs are detected and listed but hunks are not parsed.
    - Does not execute diff content.
    - Does not read files from disk.
    - Does not call git.
    """
    if not diff_text or not diff_text.strip():
        raise DiffParseError("Empty diff")

    if len(diff_text) > max_chars:
        raise DiffParseError(
            f"Diff exceeds maximum size of {max_chars} characters "
            f"({len(diff_text)} provided)"
        )

    lines = diff_text.split("\n")

    # Check for unified diff markers
    has_diff_header = False
    has_hunk_header = False
    for line in lines:
        if line.startswith("diff --git ") or line.startswith("--- "):
            has_diff_header = True
        if line.startswith("@@ "):
            has_hunk_header = True
        if has_diff_header and has_hunk_header:
            break

    if not has_diff_header:
        raise DiffParseError("Not a unified diff: missing diff/file headers")
    if not has_hunk_header:
        # Could be a binary-only diff; check for that
        has_binary = any("Binary files" in line or "GIT binary patch" in line for line in lines)
        if not has_binary:
            raise DiffParseError("Not a unified diff: missing hunk headers (@@)")

    parsed = ParsedDiff(raw_length=len(diff_text))
    current_file: DiffFile | None = None
    current_hunk: DiffHunk | None = None
    old_line = 0
    new_line = 0

    i = 0
    while i < len(lines):
        line = lines[i]

        # New file diff header
        if line.startswith("diff --git "):
            if current_file is not None:
                parsed.files.append(current_file)
            parts = line.split(" b/", 1)
            new_path = parts[1] if len(parts) > 1 else None
            old_path_part = line.split(" a/", 1)
            old_path = old_path_part[1].split(" b/")[0] if len(old_path_part) > 1 else None
            current_file = DiffFile(
                old_path=old_path,
                new_path=new_path,
                change_type="modified",
            )
            current_hunk = None
            i += 1
            continue

        # Binary file detection
        if current_file and ("Binary files" in line or "GIT binary patch" in line):
            current_file.is_binary = True
            current_file.change_type = "binary"
            i += 1
            continue

        # New/deleted file mode
        if current_file and line.startswith("new file mode"):
            current_file.change_type = "added"
            i += 1
            continue
        if current_file and line.startswith("deleted file mode"):
            current_file.change_type = "deleted"
            i += 1
            continue
        if current_file and line.startswith("rename from "):
            current_file.change_type = "renamed"
            i += 1
            continue
        if current_file and line.startswith("rename to "):
            current_file.change_type = "renamed"
            i += 1
            continue

        # --- a/ and +++ b/ headers
        if line.startswith("--- "):
            if current_file and line == "--- /dev/null":
                current_file.change_type = "added"
            elif current_file:
                path = line[4:]
                if path.startswith("a/"):
                    path = path[2:]
                current_file.old_path = path
            i += 1
            continue
        if line.startswith("+++ "):
            if current_file and line == "+++ /dev/null":
                current_file.change_type = "deleted"
            elif current_file:
                path = line[4:]
                if path.startswith("b/"):
                    path = path[2:]
                current_file.new_path = path
            i += 1
            continue

        # Hunk header
        if line.startswith("@@ "):
            # Parse @@ -old_start,old_count +new_start,new_count @@
            try:
                parts = line.split("@@")
                range_part = parts[1].strip()
                old_range, new_range = range_part.split(" ")
                old_parts = old_range[1:].split(",")
                new_parts = new_range[1:].split(",")
                old_start = int(old_parts[0])
                old_count = int(old_parts[1]) if len(old_parts) > 1 else 1
                new_start = int(new_parts[0])
                new_count = int(new_parts[1]) if len(new_parts) > 1 else 1
            except (ValueError, IndexError):
                i += 1
                continue

            current_hunk = DiffHunk(
                old_start=old_start,
                old_count=old_count,
                new_start=new_start,
                new_count=new_count,
            )
            if current_file:
                current_file.hunks.append(current_hunk)
            old_line = old_start
            new_line = new_start
            i += 1
            continue

        # Diff content lines
        if current_hunk is not None:
            if line.startswith("+"):
                current_hunk.added_lines.append((new_line, line[1:]))
                new_line += 1
            elif line.startswith("-"):
                current_hunk.removed_lines.append((old_line, line[1:]))
                old_line += 1
            elif line.startswith(" ") or line == "":
                current_hunk.context_lines.append((new_line, line[1:] if line.startswith(" ") else ""))
                old_line += 1
                new_line += 1
            elif line.startswith("\\"):
                pass  # "\ No newline at end of file"

        i += 1

    if current_file is not None:
        parsed.files.append(current_file)

    return parsed


def summarize_parsed_diff(parsed: ParsedDiff) -> DiffSummary:
    """Produce a summary of a parsed diff."""
    files_changed = []
    total_added = 0
    total_removed = 0

    for f in parsed.files:
        path = f.new_path or f.old_path or "(unknown)"
        files_changed.append(path)
        for hunk in f.hunks:
            total_added += len(hunk.added_lines)
            total_removed += len(hunk.removed_lines)

    return DiffSummary(
        files_changed=files_changed,
        file_count=len(parsed.files),
        added_lines=total_added,
        removed_lines=total_removed,
    )
