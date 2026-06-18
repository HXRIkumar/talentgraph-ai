"""Workforce-intelligence ORM model (build.md §3.4 WORKFORCE_BATCHES).

Stores org-level aggregates over many résumés. Portable types (String/JSON) so
it creates on both Postgres and the SQLite test DB.
"""

from __future__ import annotations

from sqlalchemy import JSON, Column, DateTime, String, Text

from app.models.talent import _now, _uuid
from app.database import Base


class WorkforceBatch(Base):
    __tablename__ = "workforce_batches"

    id = Column(String(36), primary_key=True, default=_uuid)
    owner_id = Column(String(36), nullable=True, index=True)
    name = Column(String(255), default="")
    description = Column(Text, default="")
    aggregate_stats = Column(JSON, default=dict)
    created_at = Column(DateTime(timezone=True), default=_now)
