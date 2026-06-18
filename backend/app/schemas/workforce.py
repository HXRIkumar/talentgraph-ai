"""Pydantic schemas for the Workforce Intelligence endpoints."""

from __future__ import annotations

from pydantic import BaseModel, Field


class DemoBatchRequest(BaseModel):
    name: str = "Demo workforce batch (synthetic)"
    target_role: str | None = Field(None, description="Optional role to focus mobility analysis on.")


class WorkforceBatchResponse(BaseModel):
    id: str
    name: str
    aggregate: dict
