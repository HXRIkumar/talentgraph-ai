"""Analysis router — /analysis/* endpoints for AI pipeline execution."""

import uuid

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.dependencies import get_current_active_user
from app.models.user import User
from app.schemas.analysis import (
    AnalysisCreate,
    AnalysisResponse,
    AnalysisSummary,
)
from app.services.analysis_service import AnalysisService

router = APIRouter()


@router.post(
    "/run",
    response_model=AnalysisResponse,
    status_code=status.HTTP_200_OK,
    summary="Run AI analysis on a resume",
    description=(
        "Runs the full multi-agent pipeline on the specified resume and returns "
        "the completed analysis. This is **synchronous**: the request is held "
        "open for the several seconds the pipeline takes, and the response body "
        "is the finished record, not a receipt. Size your client timeout "
        "accordingly.\n\n"
        "It previously answered 202 Accepted and claimed to run as a background "
        "task. It never did — an unused `BackgroundTasks` was injected and the "
        "pipeline was awaited inline — so callers that trusted the 202 and "
        "polled were polling for work that was already done."
    ),
    responses={
        403: {"description": "The resume belongs to another user"},
        404: {"description": "No such resume"},
    },
)
async def run_analysis(
    data: AnalysisCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Run the pipeline on a resume and return the completed analysis.

    Synchronous by choice: making this genuinely asynchronous means a task queue
    (Celery/ARQ) and a job-status endpoint, which is not free. Returning 200 with
    the real result is the honest description of what the code does.
    """
    service = AnalysisService(db)
    return await service.analyze(
        resume_id=data.resume_id,
        job_id=data.job_id,
        user_id=current_user.id,
    )


@router.get(
    "/result/{analysis_id}",
    response_model=AnalysisResponse,
    summary="Get analysis result",
    description=(
        "Fetch the full analysis result by ID. "
        "Only accessible to the user who owns the underlying resume."
    ),
)
async def get_analysis(
    analysis_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Get a specific analysis result by ID."""
    service = AnalysisService(db)
    return await service.get_analysis(
        analysis_id=analysis_id, user_id=current_user.id
    )


@router.get(
    "/my",
    response_model=list[AnalysisSummary],
    summary="List user's analyses",
    description=(
        "Returns a lightweight summary of all analyses for the current user, "
        "newest first. Used for the dashboard history view."
    ),
)
async def list_my_analyses(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """List all analyses for the current user."""
    service = AnalysisService(db)
    return await service.get_user_analyses(user_id=current_user.id)
