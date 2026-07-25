"""Tests for the deterministic development readiness evaluator."""

import pytest

from app.development.readiness import DevelopmentReadiness, evaluate_development_readiness


class _FakeArtifact:
    """Minimal stand-in for SQLAlchemy model objects."""
    def __init__(self, status: str, gate_result: str | None = None):
        self.status = status
        self.gate_result = gate_result


class TestDevelopmentReadiness:
    def test_all_approved_pass_gate_returns_ready(self):
        result = evaluate_development_readiness(
            _FakeArtifact("approved"),
            _FakeArtifact("approved"),
            _FakeArtifact("approved", gate_result="pass"),
        )
        assert result.status == DevelopmentReadiness.ready
        assert result.allows_generation is True

    def test_all_approved_conditional_pass_returns_conditional_ready(self):
        result = evaluate_development_readiness(
            _FakeArtifact("approved"),
            _FakeArtifact("approved"),
            _FakeArtifact("approved", gate_result="conditional_pass"),
        )
        assert result.status == DevelopmentReadiness.conditional_ready
        assert result.allows_generation is True

    def test_unapproved_planning_returns_blocked(self):
        result = evaluate_development_readiness(
            _FakeArtifact("generated"),
            _FakeArtifact("approved"),
            _FakeArtifact("approved", gate_result="pass"),
        )
        assert result.status == DevelopmentReadiness.blocked
        assert result.allows_generation is False

    def test_unapproved_design_returns_blocked(self):
        result = evaluate_development_readiness(
            _FakeArtifact("approved"),
            _FakeArtifact("generated"),
            _FakeArtifact("approved", gate_result="pass"),
        )
        assert result.status == DevelopmentReadiness.blocked
        assert result.allows_generation is False

    def test_unapproved_security_review_returns_blocked(self):
        result = evaluate_development_readiness(
            _FakeArtifact("approved"),
            _FakeArtifact("approved"),
            _FakeArtifact("generated", gate_result="pass"),
        )
        assert result.status == DevelopmentReadiness.blocked
        assert result.allows_generation is False

    def test_fail_gate_returns_blocked(self):
        result = evaluate_development_readiness(
            _FakeArtifact("approved"),
            _FakeArtifact("approved"),
            _FakeArtifact("approved", gate_result="fail"),
        )
        assert result.status == DevelopmentReadiness.blocked
        assert result.allows_generation is False

    def test_needs_human_review_gate_returns_needs_human_review(self):
        result = evaluate_development_readiness(
            _FakeArtifact("approved"),
            _FakeArtifact("approved"),
            _FakeArtifact("approved", gate_result="needs_human_review"),
        )
        assert result.status == DevelopmentReadiness.needs_human_review
        assert result.allows_generation is False

    def test_llm_readiness_not_trusted(self):
        """Readiness is computed deterministically, not from LLM output."""
        # Even if someone hypothetically passed a "ready" LLM claim,
        # the function only uses artifact statuses and gate result.
        result = evaluate_development_readiness(
            _FakeArtifact("generated"),  # not approved
            _FakeArtifact("approved"),
            _FakeArtifact("approved", gate_result="pass"),
        )
        assert result.status == DevelopmentReadiness.blocked
