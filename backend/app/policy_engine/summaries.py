"""Safe summary builders for policy decisions."""


def build_policy_summary(effect: str, decision_code: str, reason: str) -> str:
    """Build a one-line safe summary."""
    prefix = {"allow": "Allowed", "deny": "Denied", "needs_human_review": "Needs review"}
    return f"{prefix.get(effect, effect)}: {reason[:300]}"


def build_policy_explanation(context_dict: dict, decision_dict: dict) -> str:
    """Build a safe multi-line explanation from deterministic data."""
    lines = []
    effect = decision_dict.get("effect", "unknown")
    lines.append(f"Policy decision: {effect}")
    lines.append(f"Reason: {decision_dict.get('reason_summary', 'N/A')}")

    blockers = decision_dict.get("blockers", [])
    if blockers:
        lines.append(f"Blockers ({len(blockers)}):")
        for b in blockers[:5]:
            lines.append(f"  - [{b.get('category', '?')}] {b.get('message', '')}")

    warnings = decision_dict.get("warnings", [])
    if warnings:
        lines.append(f"Warnings ({len(warnings)}):")
        for w in warnings[:5]:
            lines.append(f"  - [{w.get('category', '?')}] {w.get('message', '')}")

    return "\n".join(lines)
