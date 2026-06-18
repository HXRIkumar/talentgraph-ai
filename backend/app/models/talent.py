"""Talent-intelligence ORM models (build.md §3.4).

Portable on purpose: UUIDs are String(36) and structured fields are JSON, so the
same models create cleanly on Postgres (prod/docker) AND on SQLite (tests). New
features write here; the existing `analysis_results` table is untouched.

Logical relationships (talent_profiles.resume_id -> resumes.id, owner_id ->
users.id) are intentionally NOT hard DB foreign keys — it keeps these tables
self-contained and independently creatable in the SQLite test DB. Integrity is
enforced in the service layer.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import JSON, Column, DateTime, Float, Integer, String, Text

from app.database import Base


def _uuid() -> str:
    return str(uuid.uuid4())


def _now() -> datetime:
    return datetime.now(timezone.utc)


class TalentProfile(Base):
    """A computed talent profile produced from a résumé (or ad-hoc skill set)."""

    __tablename__ = "talent_profiles"

    id = Column(String(36), primary_key=True, default=_uuid)
    owner_id = Column(String(36), nullable=True, index=True)
    resume_id = Column(String(36), nullable=True, index=True)
    skills = Column(JSON, default=list)
    experience = Column(JSON, default=dict)
    education = Column(JSON, default=dict)
    explainability = Column(JSON, default=dict)
    data_provenance = Column(Text, default="")
    created_at = Column(DateTime(timezone=True), default=_now)


class TalentScore(Base):
    """Unified store of any emitted score's §3.3 explainability payload, so
    `/talent/explain/{score_id}` can fetch the decomposition of ANY stored score.
    `kind` discriminates role_readiness vs adjacency (collapses §3.4's
    ROLE_READINESS + ADJACENT_SKILLS into one auditable score ledger)."""

    __tablename__ = "talent_scores"

    id = Column(String(36), primary_key=True, default=_uuid)
    profile_id = Column(String(36), nullable=True, index=True)
    kind = Column(String(32), nullable=False)          # 'role_readiness' | 'adjacency'
    label = Column(String(255), nullable=False)
    value = Column(Float, default=0.0)
    horizon_months = Column(Integer, nullable=True)
    payload = Column(JSON, default=dict)               # the full Explainability dict
    created_at = Column(DateTime(timezone=True), default=_now)


class Skill(Base):
    """§3.4 SKILLS table (optional DB mirror of the JSON ontology). The runtime
    engines read the materialised JSON graph; this exists for schema fidelity and
    can be populated by the seed step."""

    __tablename__ = "skills"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(128), unique=True, index=True, nullable=False)
    category = Column(String(64), default="")
    embedding_ref = Column(JSON, default=dict)


class SkillEdge(Base):
    """§3.4 SKILL_EDGES table — DB mirror of the JSON similarity graph."""

    __tablename__ = "skill_edges"

    id = Column(Integer, primary_key=True, autoincrement=True)
    src = Column(String(128), index=True, nullable=False)
    dst = Column(String(128), index=True, nullable=False)
    similarity = Column(Float, nullable=False)
    edge_type = Column(String(32), default="similar")
