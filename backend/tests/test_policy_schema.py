"""Tests for policy Pydantic schemas."""

import pytest
from app.policy_engine.schemas import (
    PolicyEvaluateResponse, PolicyPostureResponse, PolicyDecisionListItem,
    PolicyDecisionDetail, PolicyEvaluateRequest, PolicyBlockerItem, PolicyWarningItem,
)


def test_valid_evaluate_response():
    r = PolicyEvaluateResponse(
        summary="Allowed", project_id="p1", action_name="generate_planning_draft",
        resource_type="planning_draft", effect="allow", decision_code="allowed",
        reason_summary="All checks passed.", policy_version="v1",
    )
    assert r.effect == "allow"


def test_posture_response_defaults():
    p = PolicyPostureResponse(project_id="p1", owner_id="u1", policy_version="v1")
    assert p.total_decisions == 0


def test_blocker_item():
    b = PolicyBlockerItem(code="ownership_denied", message="Not your project", category="ownership")
    assert b.code == "ownership_denied"


def test_warning_item():
    w = PolicyWarningItem(code="gate_needs_review", message="Gate needs review", category="gate_status")
    assert w.category == "gate_status"


def test_evaluate_request_min_length():
    with pytest.raises(Exception):
        PolicyEvaluateRequest(action_name="", resource_type="x")


def test_decision_list_item():
    from datetime import datetime
    d = PolicyDecisionListItem(
        id="d1", project_id="p1", action_name="a", resource_type="r",
        resource_id=None, effect="allow", decision_code="allowed",
        reason_summary="OK", policy_version="v1", created_at=datetime.now(),
    )
    assert d.effect == "allow"


def test_decision_detail():
    from datetime import datetime
    d = PolicyDecisionDetail(
        id="d1", project_id="p1", owner_id="u1", actor_user_id="u1",
        action_name="a", resource_type="r", resource_id=None,
        effect="deny", decision_code="ownership_denied",
        reason_summary="Denied", blockers_json=None, warnings_json=None,
        safe_context_json=None, policy_version="v1",
        created_at=datetime.now(), is_final=True,
    )
    assert d.is_final is True
