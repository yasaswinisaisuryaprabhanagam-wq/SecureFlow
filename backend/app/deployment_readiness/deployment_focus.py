"""Deterministic deployment focus computation from parsed diff.

Analyzes which files were changed and suggests deployment focus areas.
Reuses the shared diff_parser from the code_reviews module.
"""

from dataclasses import dataclass, field

from app.code_reviews.diff_parser import ParsedDiff


@dataclass
class DeploymentFocusResult:
    """Heuristic deployment focus areas derived from the parsed diff."""

    changed_files: list[str] = field(default_factory=list)
    backend_focus: list[str] = field(default_factory=list)
    frontend_focus: list[str] = field(default_factory=list)
    database_migration_focus: list[str] = field(default_factory=list)
    configuration_focus: list[str] = field(default_factory=list)
    secrets_focus: list[str] = field(default_factory=list)
    cors_networking_focus: list[str] = field(default_factory=list)
    health_check_focus: list[str] = field(default_factory=list)
    monitoring_focus: list[str] = field(default_factory=list)
    rollback_focus: list[str] = field(default_factory=list)
    operational_risk_focus: list[str] = field(default_factory=list)


def build_deployment_focus(
    parsed_diff: ParsedDiff,
    target_environment: str | None = None,
) -> DeploymentFocusResult:
    """Compute deployment focus areas from a parsed diff.

    This is a heuristic based on file paths. It does not claim
    actual deployment, builds, tests, or scanner results.
    """
    result = DeploymentFocusResult()

    for diff_file in parsed_diff.files:
        path = diff_file.new_path or diff_file.old_path or ""
        if not path:
            continue

        result.changed_files.append(path)
        lower = path.lower()

        # Backend focus
        if "backend" in lower or lower.endswith(".py"):
            result.backend_focus.append(f"Backend file changed: {path}")

        # Frontend focus
        if "frontend" in lower or lower.endswith((".tsx", ".ts", ".jsx", ".js", ".css")):
            result.frontend_focus.append(f"Frontend file changed: {path}")

        # API/Router focus
        if "router" in lower or "route" in lower or "endpoint" in lower:
            result.monitoring_focus.append(f"API endpoint changed: {path}")
            result.health_check_focus.append(f"Endpoint health check needed: {path}")

        # Auth/Security focus
        if "auth" in lower or "security" in lower or "jwt" in lower or "token" in lower:
            result.secrets_focus.append(f"Auth/security file changed: {path}")
            result.rollback_focus.append(f"Auth change requires rollback validation: {path}")
            result.operational_risk_focus.append(f"Auth change — operational risk: {path}")

        # Audit focus
        if "audit" in lower or "log" in lower:
            result.monitoring_focus.append(f"Audit/logging file changed: {path}")

        # Database/Migration focus
        if "migration" in lower or "alembic" in lower or "model" in lower or "database" in lower:
            result.database_migration_focus.append(f"Database/migration file changed: {path}")
            result.rollback_focus.append(f"Data model change requires rollback strategy: {path}")

        # Config/Secrets focus
        if "config" in lower or ".env" in lower or "settings" in lower or "secret" in lower:
            result.configuration_focus.append(f"Config file changed: {path}")
            result.secrets_focus.append(f"Config/secrets file changed: {path}")

        # Dependencies/Build
        if "requirements" in lower or "package.json" in lower or "poetry" in lower or "pipfile" in lower:
            result.configuration_focus.append(f"Dependency file changed: {path}")
            result.operational_risk_focus.append(f"Dependency change: {path}")

        # CORS/Networking
        if "cors" in lower or "middleware" in lower or "network" in lower:
            result.cors_networking_focus.append(f"CORS/networking file changed: {path}")

    # Add environment-specific notes
    if target_environment == "production":
        result.operational_risk_focus.append("Target environment is production — high operational risk")
    elif target_environment == "staging":
        result.operational_risk_focus.append("Target environment is staging — moderate operational risk")

    return result
