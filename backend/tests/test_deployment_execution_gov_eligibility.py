"""Tests for deployment execution eligibility."""

import pytest
from app.orchestration.chain import ArtifactInfo, ProjectArtifactChain
from app.deployment_execution.eligibility import build_deployment_execution_eligibility


def _chain(**kwargs):
    c = ProjectArtifactChain(project_id="p1", project_name="T", project_description=None)
    for k, v in kwargs.items():
        setattr(c, k, v)
    return c

def _approved(gate=None):
    return ArtifactInfo(id="a1", title="T", status="approved", gate_result=gate)


def test_full_chain_with_release_eligible():
    chain = _chain(planning=_approved(), design=_approved(), security_review=_approved(gate="pass"),
                    development_plan=_approved(), code_review=_approved(gate="pass"),
                    test_plan=_approved(), security_test_plan=_approved(gate="ready"),
                    deployment_readiness=_approved(gate="ready"))
    elig = build_deployment_execution_eligibility(chain, has_approved_release=True)
    assert elig.status == "eligible"


def test_no_release_ineligible():
    chain = _chain(planning=_approved(), design=_approved(), security_review=_approved(gate="pass"),
                    development_plan=_approved(), code_review=_approved(gate="pass"),
                    test_plan=_approved(), security_test_plan=_approved(gate="ready"),
                    deployment_readiness=_approved(gate="ready"))
    elig = build_deployment_execution_eligibility(chain, has_approved_release=False)
    assert elig.status == "ineligible"
    assert any("release_not_approved" in b["code"] for b in elig.blockers)


def test_missing_artifacts_ineligible():
    chain = _chain()
    elig = build_deployment_execution_eligibility(chain, has_approved_release=True)
    assert elig.status == "ineligible"


def test_deployment_gate_not_ready():
    chain = _chain(planning=_approved(), design=_approved(), security_review=_approved(gate="pass"),
                    development_plan=_approved(), code_review=_approved(gate="pass"),
                    test_plan=_approved(), security_test_plan=_approved(gate="ready"),
                    deployment_readiness=_approved(gate="not_ready"))
    elig = build_deployment_execution_eligibility(chain, has_approved_release=True)
    assert elig.status == "ineligible"


def test_none_chain():
    elig = build_deployment_execution_eligibility(None, has_approved_release=False)
    assert elig.status == "ineligible"


def test_deterministic():
    chain = _chain(planning=_approved(), design=_approved(), security_review=_approved(gate="pass"),
                    development_plan=_approved(), code_review=_approved(gate="pass"),
                    test_plan=_approved(), security_test_plan=_approved(gate="ready"),
                    deployment_readiness=_approved(gate="ready"))
    r1 = build_deployment_execution_eligibility(chain, True)
    r2 = build_deployment_execution_eligibility(chain, True)
    assert r1.status == r2.status
