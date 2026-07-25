"""Deterministic security test focus computation from parsed diff.

Analyzes which files were changed and suggests security focus areas.
Reuses the shared diff_parser from the code_reviews module.
"""

from dataclasses import dataclass, field

from app.code_reviews.diff_parser import ParsedDiff


@dataclass
class SecurityTestFocusResult:
    """Heuristic security focus areas derived from the parsed diff."""

    changed_files: list[str] = field(default_factory=list)
    authentication_focus: list[str] = field(default_factory=list)
    authorization_focus: list[str] = field(default_factory=list)
    input_validation_focus: list[str] = field(default_factory=list)
    data_protection_focus: list[str] = field(default_factory=list)
    audit_logging_focus: list[str] = field(default_factory=list)
    secrets_and_config_focus: list[str] = field(default_factory=list)
    dependency_security_focus: list[str] = field(default_factory=list)
    api_security_focus: list[str] = field(default_factory=list)
    privacy_focus: list[str] = field(default_factory=list)
    deployment_security_focus: list[str] = field(default_factory=list)


def build_security_test_focus(parsed_diff: ParsedDiff) -> SecurityTestFocusResult:
    """Compute security test focus areas from a parsed diff.

    This is a heuristic based on file paths. It does not claim
    actual security testing or scanner results.
    """
    result = SecurityTestFocusResult()

    for diff_file in parsed_diff.files:
        path = diff_file.new_path or diff_file.old_path or ""
        if not path:
            continue

        result.changed_files.append(path)
        lower = path.lower()

        # Authentication focus
        if "auth" in lower or "login" in lower or "signup" in lower or "token" in lower or "jwt" in lower:
            result.authentication_focus.append(f"Auth-related file changed: {path}")

        # Authorization focus
        if "permission" in lower or "role" in lower or "owner" in lower or "project" in lower or "work_item" in lower:
            result.authorization_focus.append(f"Ownership/access file changed: {path}")

        # Router/API focus
        if "router" in lower or "route" in lower or "endpoint" in lower or "/api/" in lower:
            result.api_security_focus.append(f"API endpoint file changed: {path}")

        # Input validation
        if "schema" in lower or "validator" in lower or "model" in lower:
            result.input_validation_focus.append(f"Schema/model file changed: {path}")

        # Audit focus
        if "audit" in lower or "log" in lower:
            result.audit_logging_focus.append(f"Audit/logging file changed: {path}")

        # Security-specific
        if "security" in lower or "crypto" in lower or "hash" in lower:
            result.data_protection_focus.append(f"Security/crypto file changed: {path}")

        # Config/secrets
        if "config" in lower or ".env" in lower or "settings" in lower or "secret" in lower:
            result.secrets_and_config_focus.append(f"Config/secrets file changed: {path}")

        # Dependencies
        if "requirements" in lower or "package.json" in lower or "poetry" in lower or "pipfile" in lower:
            result.dependency_security_focus.append(f"Dependency file changed: {path}")

        # Database/migration
        if "migration" in lower or "alembic" in lower or "database" in lower:
            result.deployment_security_focus.append(f"Database/migration file changed: {path}")

        # Privacy
        if "user" in lower or "personal" in lower or "pii" in lower or "gdpr" in lower:
            result.privacy_focus.append(f"User/privacy-related file changed: {path}")

    return result
