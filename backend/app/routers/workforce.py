"""Workforce Intelligence routes: batch upload, synthetic demo, fetch aggregate."""

from __future__ import annotations

import os
import tempfile

from fastapi import (
    APIRouter,
    Depends,
    File,
    Form,
    HTTPException,
    UploadFile,
    status,
)
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.dependencies import get_current_user
from app.models.user import User
from app.schemas.workforce import DemoBatchRequest, WorkforceBatchResponse
from app.services import workforce_service

router = APIRouter()


@router.post(
    "/demo",
    response_model=WorkforceBatchResponse,
    summary="Run the workforce aggregate over the built-in SYNTHETIC résumé set",
)
async def demo_batch(
    req: DemoBatchRequest,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> WorkforceBatchResponse:
    skillsets = workforce_service.load_sample_profiles()
    batch = await workforce_service.process_and_store(
        db, skillsets,
        owner_id=str(getattr(user, "id", "") or ""),
        name=req.name,
        description="Synthetic demo batch (no real personal data).",
        target_role=req.target_role,
    )
    return WorkforceBatchResponse(id=batch.id, name=batch.name, aggregate=batch.aggregate_stats)


@router.post(
    "/batch",
    response_model=WorkforceBatchResponse,
    summary="Upload N résumé PDFs -> org-level talent intelligence aggregate",
)
async def upload_batch(
    files: list[UploadFile] = File(...),
    name: str = Form("Workforce batch"),
    target_role: str | None = Form(None),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> WorkforceBatchResponse:
    if not files:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="no files")
    if len(files) > workforce_service.MAX_BATCH:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"at most {workforce_service.MAX_BATCH} résumés per batch",
        )

    skillsets = []
    for f in files:
        suffix = os.path.splitext(f.filename or "resume.pdf")[1] or ".pdf"
        with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
            tmp.write(await f.read())
            path = tmp.name
        try:
            ss = await workforce_service.extract_skillset_from_pdf(
                path, f.filename or "resume"
            )
            skillsets.append(ss)
        finally:
            os.unlink(path)

    batch = await workforce_service.process_and_store(
        db, skillsets,
        owner_id=str(getattr(user, "id", "") or ""),
        name=name,
        target_role=target_role,
    )
    return WorkforceBatchResponse(id=batch.id, name=batch.name, aggregate=batch.aggregate_stats)


@router.get(
    "/batch/{batch_id}",
    response_model=WorkforceBatchResponse,
    summary="Fetch a stored workforce aggregate",
)
async def get_batch(
    batch_id: str,
    _user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> WorkforceBatchResponse:
    batch = await workforce_service.get_batch(db, batch_id)
    if batch is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="batch not found")
    return WorkforceBatchResponse(id=batch.id, name=batch.name, aggregate=batch.aggregate_stats)
