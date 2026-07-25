"""Tests for release governance eligibility builder."""

import pytest
from app.orchestration.chain import ArtifactInfo, ProjectArtifactChain
from app.release_governance.eligibility import build_release_eligibility


def _chain(**kwargs):
    c = ProjectArtifactChain(project_id="p1", project_name="T", project_description=None)
    for k, v in kwargs.items():
        setattr(c, k, v)
    return c


def _approved(gate=None):
    return ArtifactInfo(id="a1", title="T", status="approved", gate_result=gate)


def test_full_chain_eligible():
    chain = _chain(
        planning=_approved(), design=_approved(),
        security_review=_approved(gate="pass"),
        development_plan=_approved(),
        code_review=_approved(gate="pass"),
        test_plan=_approved(),
        security_test_plan=_approved(gate="ready"),
        deployment_readiness=_approved(gate="ready"),
    )
    elig = build_release_eligibility(chain)
    assert elig.status == "eligible"
    assert len(elig.blockers) == 0


def test_missing_planning_ineligible():
    chain = _chain()
    elig = build_release_eligibility(chain)
    assert elig.status == "ineligible"
    assert any("planning" in b["code"] for b in elig.blockers)


def test_security_gate_fail_ineligible():
    chain = _chain(
        planning=_approved(), design=_approved(),
        security_review=_approved(gate="fail"),
    )
    elig = build_release_eligibility(chain)
    assert elig.status == "ineligible"
    assert any("security_gate" in b["code"] for b in elig.blockers)


def test_code_review_gate_not_pass_ineligible():
    chain = _chain(
        planning=_approved(), design=_approved(),
        security_review=_approved(gate="pass"),
        development_plan=_approved(),
        code_review=_approved(gate="needs_revision"),
    )
    elig = build_release_eligibility(chain)
    assert elig.status == "ineligible"


def test_deployment_not_ready_ineligible():
    chain = _chain(
        planning=_approved(), design=_approved(),
        security_review=_approved(gate="pass"),
        development_plan=_approved(),
        code_review=_approved(gate="pass"),
        test_plan=_approved(),
        security_test_plan=_approved(gate="ready"),
        deployment_readiness=_approved(gate="not_ready"),
    )
    elig = build_release_eligibility(chain)
    assert elig.status == "ineligible"


def test_none_chain_ineligible():
    elig = build_release_eligibility(None)
    assert elig.status == "ineligible"


def test_deterministic():
    chain = _chain(planning=_approved(), design=_approved(),
                    security_review=_approved(gate="pass"),
                    development_plan=_approved(),
                    code_review=_approved(gate="pass"),
                    test_plan=_approved(),
                    security_test_plan=_approved(gate="ready"),
                    deployment_readiness=_approved(gate="ready"))
    r1 = build_release_eligibility(chain)
    r2 = build_release_eligibility(chain)
    assert r1.status == r2.status
