"""Deterministic diff safety precheck.

Scans diff text for likely sensitive patterns (private keys, API keys,
hardcoded passwords, etc.) before sending to LLM.

Does NOT log or return secret values. Reports only pattern category,
approximate file/line, and a safe message.
"""

import re
from dataclasses import dataclass, field

# Patterns that indicate likely secrets. Each tuple: (category, regex, safe_message)
_SENSITIVE_PATTERNS: list[tuple[str, re.Pattern[str], str]] = [
    (
        "private_key",
        re.compile(
            r"-----BEGIN\s+(RSA |EC |DSA |OPENSSH )?PRIVATE KEY-----",
            re.IGNORECASE,
        ),
        "Private key block detected",
    ),
    (
        "hardcoded_password",
        re.compile(
            r"""(?:password|passwd|pwd)\s*[:=]\s*['"][^'"]{4,}['"]""",
            re.IGNORECASE,
        ),
        "Hardcoded password-like assignment detected",
    ),
    (
        "api_key",
        re.compile(
            r"""(?:api[_-]?key|apikey|secret[_-]?key|access[_-]?key)\s*[:=]\s*['"][A-Za-z0-9_\-/.+]{8,}['"]""",
            re.IGNORECASE,
        ),
        "API key-like value detected",
    ),
    (
        "jwt_token",
        re.compile(
            r"eyJ[A-Za-z0-9_-]{10,}\.eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}",
        ),
        "JWT-like token detected",
    ),
    (
        "database_url_with_creds",
        re.compile(
            r"(?:postgres|mysql|mongodb|redis)(?:ql)?://[^:]+:[^@]+@",
            re.IGNORECASE,
        ),
        "Database URL with credentials detected",
    ),
    (
        "env_file_content",
        re.compile(
            r"""(?:AWS_SECRET|GITHUB_TOKEN|SLACK_TOKEN|STRIPE_SECRET)\s*=\s*\S{8,}""",
            re.IGNORECASE,
        ),
        "Environment variable secret detected",
    ),
    (
        "cloud_secret",
        re.compile(
            r"AKIA[0-9A-Z]{16}",
        ),
        "AWS access key ID detected",
    ),
]


@dataclass
class DiffSafetyFinding:
    """A single safety finding — never contains the secret value."""
    category: str
    file_path: str | None
    approximate_line: int | None
    message: str


@dataclass
class DiffSafetyResult:
    """Result of a diff safety precheck."""
    is_safe: bool
    findings: list[DiffSafetyFinding] = field(default_factory=list)


def scan_diff_for_sensitive_patterns(diff_text: str) -> DiffSafetyResult:
    """Scan diff text for likely sensitive patterns.

    Returns a DiffSafetyResult. If any findings exist, is_safe=False.
    Secret values are NEVER included in findings, logs, or returned data.
    """
    findings: list[DiffSafetyFinding] = []

    # Track current file for context
    current_file: str | None = None
    current_new_line: int | None = None

    for raw_line in diff_text.split("\n"):
        # Track file context
        if raw_line.startswith("diff --git "):
            parts = raw_line.split(" b/", 1)
            current_file = parts[1] if len(parts) > 1 else None
            current_new_line = None
            continue
        if raw_line.startswith("+++ "):
            path = raw_line[4:]
            if path.startswith("b/"):
                path = path[2:]
            if path != "/dev/null":
                current_file = path
            continue
        if raw_line.startswith("@@ "):
            try:
                parts = raw_line.split("@@")
                range_part = parts[1].strip()
                new_range = range_part.split(" ")[1]
                new_parts = new_range[1:].split(",")
                current_new_line = int(new_parts[0])
            except (ValueError, IndexError):
                current_new_line = None
            continue

        # Only check added lines (lines starting with +)
        if raw_line.startswith("+"):
            content = raw_line[1:]
            for category, pattern, message in _SENSITIVE_PATTERNS:
                if pattern.search(content):
                    findings.append(DiffSafetyFinding(
                        category=category,
                        file_path=current_file,
                        approximate_line=current_new_line,
                        message=message,
                    ))
                    break  # One finding per line is enough

        # Track line numbers in added content
        if raw_line.startswith("+") or raw_line.startswith(" "):
            if current_new_line is not None:
                current_new_line += 1
        # removed lines don't advance new line counter

    return DiffSafetyResult(
        is_safe=len(findings) == 0,
        findings=findings,
    )
