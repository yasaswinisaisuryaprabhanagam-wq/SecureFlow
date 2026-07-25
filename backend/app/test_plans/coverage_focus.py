"""Heuristic coverage focus computation from parsed diff.

Analyzes which files were changed and suggests focus areas for the test plan.
Reuses the shared diff_parser from the code_reviews module.
"""

from dataclasses import dataclass, field

from app.code_reviews.diff_parser import ParsedDiff


@dataclass
class CoverageFocusResult:
    """Heuristic coverage focus areas derived from the parsed diff."""
    changed_files: list[str] = field(default_factory=list)
    backend_focus: list[str] = field(default_factory=list)
    frontend_focus: list[str] = field(default_factory=list)
    api_focus: list[str] = field(default_factory=list)
    test_focus: list[str] = field(default_factory=list)
    config_focus: list[str] = field(default_factory=list)
    database_focus: list[str] = field(default_factory=list)
    security_focus: list[str] = field(default_factory=list)


def compute_coverage_focus(parsed_diff: ParsedDiff) -> CoverageFocusResult:
    """Compute heuristic coverage focus areas from a parsed diff.

    Categorizes changed files into focus areas based on path patterns.
    """
    result = CoverageFocusResult()

    for diff_file in parsed_diff.files:
        path = diff_file.new_path or diff_file.old_path or ""
        if not path:
            continue
        result.changed_files.append(path)

        # Backend patterns
        if "backend/" in path and "test" not in path.lower():
            if "router" in path or "api" in path:
                result.api_focus.append(f"API changes in {path}")
                result.backend_focus.append(f"Endpoint logic in {path}")
                if "auth" in path or "security" in path:
                    result.security_focus.append(f"Security-related endpoint in {path}")
            elif "service" in path:
                result.backend_focus.append(f"Service logic in {path}")
            elif "model" in path:
                result.database_focus.append(f"Model changes in {path}")
                result.backend_focus.append(f"Data model in {path}")
            elif "auth" in path or "security" in path:
                result.security_focus.append(f"Security-related change in {path}")
                result.backend_focus.append(f"Auth/security logic in {path}")
            elif "config" in path:
                result.config_focus.append(f"Configuration change in {path}")
            else:
                result.backend_focus.append(f"Backend logic in {path}")

        # Test patterns
        elif "test" in path.lower():
            result.test_focus.append(f"Test file changed: {path}")

        # Frontend patterns
        elif "frontend/" in path or "src/" in path:
            if "api" in path or "client" in path:
                result.api_focus.append(f"API client change in {path}")
                result.frontend_focus.append(f"API integration in {path}")
            elif "page" in path.lower() or "component" in path.lower():
                result.frontend_focus.append(f"UI component in {path}")
            else:
                result.frontend_focus.append(f"Frontend change in {path}")

        # Config patterns
        elif any(cfg in path for cfg in [".env", "config", "docker", "pyproject", "package.json"]):
            result.config_focus.append(f"Configuration change in {path}")

    return result
