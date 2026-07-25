"""SQLAlchemy models for SecureFlow."""

import uuid
from datetime import datetime
from typing import Optional

from sqlalchemy import Boolean, DateTime, ForeignKey, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


def _uuid() -> str:
    return str(uuid.uuid4())


class User(Base):
    """User account model."""

    __tablename__ = "users"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False, index=True)
    full_name: Mapped[str] = mapped_column(String(255), nullable=False)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str] = mapped_column(String(50), nullable=False, default="member")
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now()
    )


class Project(Base):
    """Project workspace model."""

    __tablename__ = "projects"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    owner_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id"), nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(50), nullable=False, default="active")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now()
    )


class WorkItem(Base):
    """Epic, story, or task within a project."""

    __tablename__ = "work_items"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    project_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("projects.id"), nullable=False, index=True
    )
    parent_id: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("work_items.id"), nullable=True, index=True
    )
    created_by_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id"), nullable=False
    )
    assigned_to_id: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("users.id"), nullable=True
    )
    item_type: Mapped[str] = mapped_column(String(50), nullable=False)
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(50), nullable=False, default="planned")
    priority: Mapped[str] = mapped_column(String(50), nullable=False, default="medium")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now()
    )


class AcceptanceCriterion(Base):
    """Acceptance criterion attached to a work item."""

    __tablename__ = "acceptance_criteria"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    work_item_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("work_items.id", ondelete="CASCADE"), nullable=False, index=True
    )
    text: Mapped[str] = mapped_column(Text, nullable=False)
    is_completed: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now()
    )


class SecurityRequirement(Base):
    """Security requirement attached to a work item."""

    __tablename__ = "security_requirements"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    work_item_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("work_items.id", ondelete="CASCADE"), nullable=False, index=True
    )
    category: Mapped[str] = mapped_column(String(50), nullable=False)
    requirement: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(50), nullable=False, default="draft")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now()
    )


class AuditLog(Base):
    """Append-only audit log for project activity."""

    __tablename__ = "audit_logs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    actor_user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id"), nullable=False, index=True
    )
    project_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("projects.id"), nullable=False, index=True
    )
    entity_type: Mapped[str] = mapped_column(String(50), nullable=False)
    entity_id: Mapped[str] = mapped_column(String(36), nullable=False)
    action: Mapped[str] = mapped_column(String(50), nullable=False)
    metadata_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )


class PlanningDraft(Base):
    """AI-generated planning draft for a project."""

    __tablename__ = "planning_drafts"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    project_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("projects.id"), nullable=False, index=True
    )
    owner_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id"), nullable=False, index=True
    )
    title: Mapped[str] = mapped_column(String(300), nullable=False)
    input_text: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(50), nullable=False, default="generated", index=True)
    output_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    llm_provider: Mapped[str] = mapped_column(String(100), nullable=False, default="mock")
    llm_model: Mapped[str] = mapped_column(String(100), nullable=False, default="mock-planning-model")
    prompt_version: Mapped[str] = mapped_column(String(20), nullable=False, default="v1")
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now()
    )
    approved_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    rejected_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )


class DesignArtifact(Base):
    """AI-generated design artifact from an approved planning draft."""

    __tablename__ = "design_artifacts"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    project_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("projects.id"), nullable=False, index=True
    )
    planning_draft_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("planning_drafts.id"), nullable=False, index=True
    )
    owner_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id"), nullable=False, index=True
    )
    title: Mapped[str] = mapped_column(String(300), nullable=False)
    status: Mapped[str] = mapped_column(String(50), nullable=False, default="generated", index=True)
    output_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    llm_provider: Mapped[str] = mapped_column(String(100), nullable=False, default="mock")
    llm_model: Mapped[str] = mapped_column(String(100), nullable=False, default="mock-design-model")
    prompt_version: Mapped[str] = mapped_column(String(20), nullable=False, default="v1")
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now()
    )
    approved_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    rejected_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )


class SecurityReviewArtifact(Base):
    """AI-generated security design review from an approved design artifact."""

    __tablename__ = "security_review_artifacts"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    project_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("projects.id"), nullable=False, index=True
    )
    design_artifact_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("design_artifacts.id"), nullable=False, index=True
    )
    planning_draft_id: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("planning_drafts.id"), nullable=True, index=True
    )
    owner_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id"), nullable=False, index=True
    )
    title: Mapped[str] = mapped_column(String(300), nullable=False)
    status: Mapped[str] = mapped_column(String(50), nullable=False, default="generated", index=True)
    gate_result: Mapped[Optional[str]] = mapped_column(String(50), nullable=True, index=True)
    overall_risk: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    output_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    llm_provider: Mapped[str] = mapped_column(String(100), nullable=False, default="mock")
    llm_model: Mapped[str] = mapped_column(String(100), nullable=False, default="mock-security-review-model")
    prompt_version: Mapped[str] = mapped_column(String(20), nullable=False, default="v1")
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now()
    )
    approved_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    rejected_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )


class DevelopmentPlanArtifact(Base):
    """AI-generated development plan from an approved security review."""

    __tablename__ = "development_plan_artifacts"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    project_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("projects.id"), nullable=False, index=True
    )
    planning_draft_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("planning_drafts.id"), nullable=False, index=True
    )
    design_artifact_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("design_artifacts.id"), nullable=False, index=True
    )
    security_review_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("security_review_artifacts.id"), nullable=False, index=True
    )
    owner_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id"), nullable=False, index=True
    )
    title: Mapped[str] = mapped_column(String(300), nullable=False)
    status: Mapped[str] = mapped_column(String(50), nullable=False, default="generated", index=True)
    readiness_result: Mapped[Optional[str]] = mapped_column(String(50), nullable=True, index=True)
    security_gate_result: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    output_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    llm_provider: Mapped[str] = mapped_column(String(100), nullable=False, default="mock")
    llm_model: Mapped[str] = mapped_column(String(100), nullable=False, default="mock-development-model")
    prompt_version: Mapped[str] = mapped_column(String(20), nullable=False, default="v1")
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now()
    )
    approved_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    rejected_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )


class CodeReviewArtifact(Base):
    """AI-generated code review from an approved development plan and user diff."""

    __tablename__ = "code_review_artifacts"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    project_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("projects.id"), nullable=False, index=True
    )
    development_plan_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("development_plan_artifacts.id"), nullable=False, index=True
    )
    planning_draft_id: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("planning_drafts.id"), nullable=True, index=True
    )
    design_artifact_id: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("design_artifacts.id"), nullable=True, index=True
    )
    security_review_id: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("security_review_artifacts.id"), nullable=True, index=True
    )
    owner_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id"), nullable=False, index=True
    )
    title: Mapped[str] = mapped_column(String(300), nullable=False)
    status: Mapped[str] = mapped_column(String(50), nullable=False, default="generated", index=True)
    gate_result: Mapped[Optional[str]] = mapped_column(String(50), nullable=True, index=True)
    max_severity: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    diff_hash: Mapped[Optional[str]] = mapped_column(String(64), nullable=True, index=True)
    diff_summary_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    diff_text: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    output_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    llm_provider: Mapped[str] = mapped_column(String(100), nullable=False, default="mock")
    llm_model: Mapped[str] = mapped_column(String(100), nullable=False, default="mock-code-review-model")
    prompt_version: Mapped[str] = mapped_column(String(20), nullable=False, default="v1")
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now()
    )
    approved_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    rejected_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )


class TestPlanArtifact(Base):
    """AI-generated test plan from an approved code review and user diff."""

    __tablename__ = "test_plan_artifacts"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    project_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("projects.id"), nullable=False, index=True
    )
    code_review_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("code_review_artifacts.id"), nullable=False, index=True
    )
    development_plan_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("development_plan_artifacts.id"), nullable=False, index=True
    )
    planning_draft_id: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("planning_drafts.id"), nullable=True, index=True
    )
    design_artifact_id: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("design_artifacts.id"), nullable=True, index=True
    )
    security_review_id: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("security_review_artifacts.id"), nullable=True, index=True
    )
    owner_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id"), nullable=False, index=True
    )
    title: Mapped[str] = mapped_column(String(300), nullable=False)
    status: Mapped[str] = mapped_column(String(50), nullable=False, default="generated", index=True)
    readiness_result: Mapped[Optional[str]] = mapped_column(String(50), nullable=True, index=True)
    code_review_gate_result: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    diff_hash: Mapped[Optional[str]] = mapped_column(String(64), nullable=True, index=True)
    diff_summary_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    diff_text: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    output_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    llm_provider: Mapped[str] = mapped_column(String(100), nullable=False, default="mock")
    llm_model: Mapped[str] = mapped_column(String(100), nullable=False, default="mock-test-model")
    prompt_version: Mapped[str] = mapped_column(String(20), nullable=False, default="v1")
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now()
    )
    approved_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    rejected_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )


class SecurityTestPlanArtifact(Base):
    """AI-generated security test plan from an approved test plan and diff."""

    __tablename__ = "security_test_plan_artifacts"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    project_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("projects.id"), nullable=False, index=True
    )
    planning_draft_id: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("planning_drafts.id"), nullable=True, index=True
    )
    design_artifact_id: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("design_artifacts.id"), nullable=True, index=True
    )
    security_review_id: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("security_review_artifacts.id"), nullable=True, index=True
    )
    development_plan_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("development_plan_artifacts.id"), nullable=False, index=True
    )
    code_review_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("code_review_artifacts.id"), nullable=False, index=True
    )
    test_plan_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("test_plan_artifacts.id"), nullable=False, index=True
    )
    owner_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id"), nullable=False, index=True
    )
    title: Mapped[str] = mapped_column(String(300), nullable=False)
    status: Mapped[str] = mapped_column(String(50), nullable=False, default="generated", index=True)
    readiness_result: Mapped[Optional[str]] = mapped_column(String(50), nullable=True, index=True)
    plan_gate_result: Mapped[Optional[str]] = mapped_column(String(50), nullable=True, index=True)
    code_review_gate_result: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    diff_hash: Mapped[Optional[str]] = mapped_column(String(64), nullable=True, index=True)
    diff_summary_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    security_focus_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    output_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    llm_provider: Mapped[str] = mapped_column(String(100), nullable=False, default="mock")
    llm_model: Mapped[str] = mapped_column(String(100), nullable=False, default="mock-security-test-model")
    prompt_version: Mapped[str] = mapped_column(String(20), nullable=False, default="v1")
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now()
    )
    approved_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    rejected_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )


class DeploymentReadinessArtifact(Base):
    """AI-generated deployment readiness artifact from an approved security test plan."""

    __tablename__ = "deployment_readiness_artifacts"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    project_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("projects.id"), nullable=False, index=True
    )
    planning_draft_id: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("planning_drafts.id"), nullable=True, index=True
    )
    design_artifact_id: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("design_artifacts.id"), nullable=True, index=True
    )
    security_review_id: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("security_review_artifacts.id"), nullable=True, index=True
    )
    development_plan_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("development_plan_artifacts.id"), nullable=False, index=True
    )
    code_review_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("code_review_artifacts.id"), nullable=False, index=True
    )
    test_plan_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("test_plan_artifacts.id"), nullable=False, index=True
    )
    security_test_plan_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("security_test_plan_artifacts.id"), nullable=False, index=True
    )
    owner_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id"), nullable=False, index=True
    )
    title: Mapped[str] = mapped_column(String(300), nullable=False)
    target_environment: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    status: Mapped[str] = mapped_column(String(50), nullable=False, default="generated", index=True)
    readiness_result: Mapped[Optional[str]] = mapped_column(String(50), nullable=True, index=True)
    deployment_gate_result: Mapped[Optional[str]] = mapped_column(String(50), nullable=True, index=True)
    code_review_gate_result: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    security_test_plan_gate_result: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    diff_hash: Mapped[Optional[str]] = mapped_column(String(64), nullable=True, index=True)
    diff_summary_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    deployment_focus_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    output_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    llm_provider: Mapped[str] = mapped_column(String(100), nullable=False, default="mock")
    llm_model: Mapped[str] = mapped_column(String(100), nullable=False, default="mock-deployment-readiness-model")
    prompt_version: Mapped[str] = mapped_column(String(20), nullable=False, default="v1")
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now()
    )
    approved_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    rejected_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )


class OrchestrationSnapshot(Base):
    """Orchestration snapshot capturing deterministic SDLC lifecycle state."""

    __tablename__ = "orchestration_snapshots"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    project_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("projects.id"), nullable=False, index=True
    )
    owner_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id"), nullable=False, index=True
    )
    title: Mapped[str] = mapped_column(String(300), nullable=False)
    status: Mapped[str] = mapped_column(
        String(50), nullable=False, default="generated", index=True
    )
    current_stage: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    lifecycle_status: Mapped[str] = mapped_column(String(50), nullable=False)
    gate_result: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    next_action_type: Mapped[Optional[str]] = mapped_column(
        String(100), nullable=True, index=True
    )
    completion_percent: Mapped[int] = mapped_column(default=0)
    state_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    output_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    llm_provider: Mapped[str] = mapped_column(
        String(100), nullable=False, default="mock"
    )
    llm_model: Mapped[str] = mapped_column(
        String(100), nullable=False, default="mock-orchestrator-model"
    )
    prompt_version: Mapped[str] = mapped_column(
        String(20), nullable=False, default="v1"
    )
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now()
    )
    acknowledged_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    archived_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )


class AgentExecutionRequest(Base):
    """Human-in-the-loop agent execution request."""

    __tablename__ = "agent_execution_requests"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    project_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("projects.id"), nullable=False, index=True
    )
    owner_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id"), nullable=False, index=True
    )
    source_snapshot_id: Mapped[Optional[str]] = mapped_column(
        String(36), nullable=True
    )
    action_type: Mapped[str] = mapped_column(
        String(100), nullable=False, index=True
    )
    specialist_agent: Mapped[str] = mapped_column(
        String(100), nullable=False, index=True
    )
    target_stage: Mapped[str] = mapped_column(String(100), nullable=False)
    title: Mapped[str] = mapped_column(String(300), nullable=False)
    status: Mapped[str] = mapped_column(
        String(50), nullable=False, default="proposed", index=True
    )
    required_inputs_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    provided_inputs_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    sensitive_input_policy_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    prerequisite_summary_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    deterministic_state_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    stale_reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    result_artifact_type: Mapped[Optional[str]] = mapped_column(
        String(100), nullable=True, index=True
    )
    result_artifact_id: Mapped[Optional[str]] = mapped_column(
        String(36), nullable=True, index=True
    )
    result_summary_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    failure_reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    approved_by_user_id: Mapped[Optional[str]] = mapped_column(String(36), nullable=True)
    rejected_by_user_id: Mapped[Optional[str]] = mapped_column(String(36), nullable=True)
    executed_by_user_id: Mapped[Optional[str]] = mapped_column(String(36), nullable=True)
    cancelled_by_user_id: Mapped[Optional[str]] = mapped_column(String(36), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now()
    )
    inputs_updated_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    approved_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    rejected_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    executing_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    executed_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    failed_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    cancelled_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    stale_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )


class ExecutionEvent(Base):
    """Append-only observability event for agent execution requests."""

    __tablename__ = "execution_events"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    project_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("projects.id"), nullable=False, index=True
    )
    owner_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id"), nullable=False, index=True
    )
    agent_execution_request_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("agent_execution_requests.id"), nullable=False, index=True
    )
    event_type: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    event_category: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    event_status: Mapped[str] = mapped_column(String(50), nullable=False)
    action_type: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    specialist_agent: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    target_stage: Mapped[str] = mapped_column(String(100), nullable=False)
    message: Mapped[str] = mapped_column(String(500), nullable=False)
    safe_details_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), index=True
    )
    created_by_user_id: Mapped[str] = mapped_column(String(36), nullable=False)
    duration_ms: Mapped[Optional[int]] = mapped_column(nullable=True)
    attempt_number: Mapped[int] = mapped_column(default=1)
    is_retriable: Mapped[bool] = mapped_column(Boolean, default=False)


class PolicyDecision(Base):
    """Deterministic policy decision record."""

    __tablename__ = "policy_decisions"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    project_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("projects.id"), nullable=False, index=True
    )
    owner_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id"), nullable=False, index=True
    )
    actor_user_id: Mapped[str] = mapped_column(
        String(36), nullable=False, index=True
    )
    resource_type: Mapped[str] = mapped_column(
        String(100), nullable=False, index=True
    )
    resource_id: Mapped[Optional[str]] = mapped_column(
        String(36), nullable=True, index=True
    )
    action_name: Mapped[str] = mapped_column(
        String(100), nullable=False, index=True
    )
    effect: Mapped[str] = mapped_column(
        String(50), nullable=False, index=True
    )
    decision_code: Mapped[str] = mapped_column(
        String(100), nullable=False, index=True
    )
    reason_summary: Mapped[str] = mapped_column(String(500), nullable=False)
    blockers_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    warnings_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    safe_context_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    policy_version: Mapped[str] = mapped_column(String(20), nullable=False, default="v1")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), index=True
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now()
    )
    created_by_user_id: Mapped[str] = mapped_column(String(36), nullable=False)
    is_final: Mapped[bool] = mapped_column(Boolean, default=True)


class ReleaseProposal(Base):
    """Release governance proposal record."""

    __tablename__ = "release_proposals"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    project_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("projects.id"), nullable=False, index=True
    )
    owner_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id"), nullable=False, index=True
    )
    title: Mapped[str] = mapped_column(String(300), nullable=False)
    status: Mapped[str] = mapped_column(
        String(50), nullable=False, default="proposed", index=True
    )
    release_version: Mapped[str] = mapped_column(String(100), nullable=False)
    target_environment: Mapped[str] = mapped_column(
        String(50), nullable=False, index=True
    )
    eligibility_status: Mapped[str] = mapped_column(
        String(50), nullable=False, default="ineligible"
    )
    eligibility_reasons_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    blockers_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    warnings_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    safe_context_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    release_notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    approved_by_user_id: Mapped[Optional[str]] = mapped_column(String(36), nullable=True)
    rejected_by_user_id: Mapped[Optional[str]] = mapped_column(String(36), nullable=True)
    rejection_reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now()
    )
    approved_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    rejected_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    acknowledged_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)


class ReleaseDecisionHistory(Base):
    """Immutable release decision history record."""

    __tablename__ = "release_decision_history"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    project_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("projects.id"), nullable=False, index=True
    )
    release_proposal_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("release_proposals.id"), nullable=False, index=True
    )
    event_type: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    actor_user_id: Mapped[str] = mapped_column(String(36), nullable=False)
    message: Mapped[str] = mapped_column(String(500), nullable=False)
    safe_details_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), index=True
    )


class DeploymentExecutionProposal(Base):
    """Deployment execution governance proposal."""

    __tablename__ = "deployment_execution_proposals"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    project_id: Mapped[str] = mapped_column(String(36), ForeignKey("projects.id"), nullable=False, index=True)
    owner_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(300), nullable=False)
    status: Mapped[str] = mapped_column(String(50), nullable=False, default="proposed", index=True)
    release_version: Mapped[str] = mapped_column(String(100), nullable=False)
    target_environment: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    execution_mode: Mapped[str] = mapped_column(String(50), nullable=False, default="manual")
    eligibility_status: Mapped[str] = mapped_column(String(50), nullable=False, default="ineligible")
    eligibility_reasons_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    blockers_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    warnings_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    safe_context_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    release_notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    approved_by_user_id: Mapped[Optional[str]] = mapped_column(String(36), nullable=True)
    rejected_by_user_id: Mapped[Optional[str]] = mapped_column(String(36), nullable=True)
    rejection_reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    failure_reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now())
    approved_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    rejected_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    queued_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    executing_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    failed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    cancelled_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)


class DeploymentExecutionHistory(Base):
    """Immutable deployment execution history."""

    __tablename__ = "deployment_execution_history"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    project_id: Mapped[str] = mapped_column(String(36), ForeignKey("projects.id"), nullable=False, index=True)
    deployment_proposal_id: Mapped[str] = mapped_column(String(36), ForeignKey("deployment_execution_proposals.id"), nullable=False, index=True)
    event_type: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    actor_user_id: Mapped[str] = mapped_column(String(36), nullable=False)
    message: Mapped[str] = mapped_column(String(500), nullable=False)
    safe_details_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now(), index=True)


class OperationsDashboardSnapshot(Base):
    """Operations dashboard report snapshot."""

    __tablename__ = "operations_dashboard_snapshots"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    project_id: Mapped[str] = mapped_column(String(36), ForeignKey("projects.id"), nullable=False, index=True)
    owner_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(300), nullable=False)
    status: Mapped[str] = mapped_column(String(50), nullable=False, default="generated", index=True)
    report_version: Mapped[str] = mapped_column(String(20), nullable=False, default="v1")
    summary_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    metrics_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    compliance_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    health_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    blocked_items_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now())
    archived_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)


class HardeningSnapshot(Base):
    """Final hardening report snapshot."""

    __tablename__ = "hardening_snapshots"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    project_id: Mapped[str] = mapped_column(String(36), ForeignKey("projects.id"), nullable=False, index=True)
    owner_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(300), nullable=False)
    status: Mapped[str] = mapped_column(String(50), nullable=False, default="generated", index=True)
    version: Mapped[str] = mapped_column(String(20), nullable=False, default="v1")
    check_results_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    regression_results_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    doc_results_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    security_results_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    summary_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now())
    archived_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
