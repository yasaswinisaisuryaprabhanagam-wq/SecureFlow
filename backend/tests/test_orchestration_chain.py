"""Tests for the deterministic artifact chain builder."""

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import (
    CodeReviewArtifact,
    DeploymentReadinessArtifact,
    DesignArtifact,
    DevelopmentPlanArtifact,
    PlanningDraft,
    Project,
    SecurityReviewArtifact,
    SecurityTestPlanArtifact,
    TestPlanArtifact,
    User,
)
from app.orchestration.chain import build_project_artifact_chain
from tests.conftest import TestSessionLocal

pytestmark = pytest.mark.asyncio


async def _create_user(db: AsyncSession, email: str = "chain@test.com") -> User:
    from app.security.password import hash_password

    user = User(email=email, full_name="Chain User", hashed_password=hash_password("pass123"))
    db.add(user)
    await db.commit()
    await db.refresh(user)
    return user


async def _create_project(db: AsyncSession, user: User) -> Project:
    project = Project(owner_id=user.id, name="Chain Test Project")
    db.add(project)
    await db.commit()
    await db.refresh(project)
    return project


async def test_empty_project_has_planning_needed():
    async with TestSessionLocal() as db:
        user = await _create_user(db)
        project = await _create_project(db, user)
        chain = await build_project_artifact_chain(project.id, user, db)
        assert chain is not None
        assert chain.planning.status == "missing"
        assert chain.design.status == "missing"


async def test_returns_none_for_nonexistent_project():
    async with TestSessionLocal() as db:
        user = await _create_user(db)
        chain = await build_project_artifact_chain("nonexistent-id", user, db)
        assert chain is None


async def test_approved_planning_draft_selected():
    async with TestSessionLocal() as db:
        user = await _create_user(db)
        project = await _create_project(db, user)
        draft = PlanningDraft(
            project_id=project.id, owner_id=user.id,
            title="Plan A", input_text="test", status="approved",
            output_json="{}", llm_provider="mock", llm_model="mock",
        )
        db.add(draft)
        await db.commit()
        chain = await build_project_artifact_chain(project.id, user, db)
        assert chain.planning.status == "approved"
        assert chain.planning.id == draft.id


async def test_generated_planning_draft_selected_when_no_approved():
    async with TestSessionLocal() as db:
        user = await _create_user(db)
        project = await _create_project(db, user)
        draft = PlanningDraft(
            project_id=project.id, owner_id=user.id,
            title="Draft Plan", input_text="test", status="generated",
            output_json="{}", llm_provider="mock", llm_model="mock",
        )
        db.add(draft)
        await db.commit()
        chain = await build_project_artifact_chain(project.id, user, db)
        assert chain.planning.status == "generated"


async def test_approved_design_linked_to_planning_selected():
    async with TestSessionLocal() as db:
        user = await _create_user(db)
        project = await _create_project(db, user)
        draft = PlanningDraft(
            project_id=project.id, owner_id=user.id,
            title="Plan", input_text="test", status="approved",
            output_json="{}", llm_provider="mock", llm_model="mock",
        )
        db.add(draft)
        await db.commit()
        await db.refresh(draft)
        design = DesignArtifact(
            project_id=project.id, owner_id=user.id,
            planning_draft_id=draft.id,
            title="Design A", status="approved",
            output_json="{}", llm_provider="mock", llm_model="mock",
        )
        db.add(design)
        await db.commit()
        chain = await build_project_artifact_chain(project.id, user, db)
        assert chain.design.status == "approved"
        assert chain.design.id == design.id


async def test_ambiguity_detected_for_multiple_generated():
    async with TestSessionLocal() as db:
        user = await _create_user(db)
        project = await _create_project(db, user)
        for i in range(2):
            db.add(PlanningDraft(
                project_id=project.id, owner_id=user.id,
                title=f"Draft {i}", input_text="test", status="generated",
                output_json="{}", llm_provider="mock", llm_model="mock",
            ))
        await db.commit()
        chain = await build_project_artifact_chain(project.id, user, db)
        assert "planning" in chain.ambiguous_stages


async def test_cross_user_artifacts_excluded():
    async with TestSessionLocal() as db:
        user1 = await _create_user(db, "user1@test.com")
        user2 = await _create_user(db, "user2@test.com")
        project1 = await _create_project(db, user1)

        # user1's draft
        db.add(PlanningDraft(
            project_id=project1.id, owner_id=user1.id,
            title="User1 Plan", input_text="test", status="approved",
            output_json="{}", llm_provider="mock", llm_model="mock",
        ))
        await db.commit()

        # user2 cannot see user1's project
        chain = await build_project_artifact_chain(project1.id, user2, db)
        assert chain is None


async def test_rejected_artifact_reported():
    async with TestSessionLocal() as db:
        user = await _create_user(db)
        project = await _create_project(db, user)
        draft = PlanningDraft(
            project_id=project.id, owner_id=user.id,
            title="Bad Plan", input_text="test", status="rejected",
            output_json="{}", llm_provider="mock", llm_model="mock",
        )
        db.add(draft)
        await db.commit()
        chain = await build_project_artifact_chain(project.id, user, db)
        # Rejected is not "approved" and not "generated", so it stays missing
        assert chain.planning.status == "missing"
