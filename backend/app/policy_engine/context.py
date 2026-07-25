"""Policy context builder."""

from dataclasses import dataclass, field
from typing import Optional


@dataclass
class PolicyContext:
    project_id: str
    project_owned: bool
    actor_user_id: str
    owner_id: str
    action_name: str
    resource_type: str
    resource_id: Optional[str] = None
    # State signals
    current_stage: Optional[str] = None
    lifecycle_status: Optional[str] = None
    gate_result: Optional[str] = None
    next_action_type: Optional[str] = None
    is_stale: bool = False
    stale_reason: Optional[str] = None
    # Upstream chain
    upstream_approved: bool = True
    missing_prerequisites: list[str] = field(default_factory=list)
    # Content signals
    payload_text: Optional[str] = None
    injection_findings: list[str] = field(default_factory=list)
    secret_findings: list[str] = field(default_factory=list)
    # Safe summary
    safe_notes: list[str] = field(default_factory=list)

    def to_safe_dict(self) -> dict:
        """Return a safe dict representation — no raw secrets or prompts."""
        return {
            "project_owned": self.project_owned,
            "resource_owned": self.project_owned,
            "state_ok": self.lifecycle_status not in ("blocked", "needs_human_review") if self.lifecycle_status else True,
            "gate_ok": self.gate_result not in ("blocked", "needs_human_review") if self.gate_result else True,
            "stale": self.is_stale,
            "upstream_approved": self.upstream_approved,
            "has_injection_findings": len(self.injection_findings) > 0,
            "has_secret_findings": len(self.secret_findings) > 0,
        }


def build_policy_context(
    project_id: str,
    project_owned: bool,
    actor_user_id: str,
    owner_id: str,
    action_name: str,
    resource_type: str,
    resource_id: str | None = None,
    payload: dict | None = None,
    state: dict | None = None,
) -> PolicyContext:
    """Build a policy context from request parameters."""
    from app.policy_engine.violations import scan_for_prompt_injection, scan_for_secret_like_content

    ctx = PolicyContext(
        project_id=project_id,
        project_owned=project_owned,
        actor_user_id=actor_user_id,
        owner_id=owner_id,
        action_name=action_name,
        resource_type=resource_type,
        resource_id=resource_id,
    )

    # State signals
    if state:
        ctx.current_stage = state.get("current_stage")
        ctx.lifecycle_status = state.get("lifecycle_status")
        ctx.gate_result = state.get("gate_result")
        ctx.next_action_type = state.get("next_action_type")
        ctx.is_stale = state.get("is_stale", False)
        ctx.stale_reason = state.get("stale_reason")
        ctx.upstream_approved = state.get("upstream_approved", True)
        ctx.missing_prerequisites = state.get("missing_prerequisites", [])

    # Content scanning
    if payload:
        text_parts = []
        for key, val in payload.items():
            if isinstance(val, str) and key not in ("api_key", "secret", "password", "token"):
                text_parts.append(val)
        combined = " ".join(text_parts)
        ctx.payload_text = combined[:5000] if combined else None
        ctx.injection_findings = scan_for_prompt_injection(combined)
        ctx.secret_findings = scan_for_secret_like_content(combined)

    return ctx
