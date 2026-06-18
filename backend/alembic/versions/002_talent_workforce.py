"""002 — Talent intelligence + workforce tables.

Adds talent_profiles, talent_scores, skills, skill_edges, workforce_batches
(build.md §3.4). Existing tables are untouched so old flows keep working.

Revision ID: 002_talent_workforce
Revises: 001_initial_schema
Create Date: 2026-06-19
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "002_talent_workforce"
down_revision: Union[str, None] = "001_initial_schema"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # ── talent_profiles ──────────────────────────────────────────────────
    op.create_table(
        "talent_profiles",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("owner_id", sa.String(36), nullable=True, index=True),
        sa.Column("resume_id", sa.String(36), nullable=True, index=True),
        sa.Column("skills", sa.JSON(), nullable=True),
        sa.Column("experience", sa.JSON(), nullable=True),
        sa.Column("education", sa.JSON(), nullable=True),
        sa.Column("explainability", sa.JSON(), nullable=True),
        sa.Column("data_provenance", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )

    # ── talent_scores (unified explainability ledger) ────────────────────
    op.create_table(
        "talent_scores",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("profile_id", sa.String(36), nullable=True, index=True),
        sa.Column("kind", sa.String(32), nullable=False),
        sa.Column("label", sa.String(255), nullable=False),
        sa.Column("value", sa.Float(), nullable=True),
        sa.Column("horizon_months", sa.Integer(), nullable=True),
        sa.Column("payload", sa.JSON(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )

    # ── skills (DB mirror of the JSON ontology) ──────────────────────────
    op.create_table(
        "skills",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("name", sa.String(128), nullable=False, unique=True, index=True),
        sa.Column("category", sa.String(64), nullable=True),
        sa.Column("embedding_ref", sa.JSON(), nullable=True),
    )

    # ── skill_edges (DB mirror of the JSON graph) ────────────────────────
    op.create_table(
        "skill_edges",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("src", sa.String(128), nullable=False, index=True),
        sa.Column("dst", sa.String(128), nullable=False, index=True),
        sa.Column("similarity", sa.Float(), nullable=False),
        sa.Column("edge_type", sa.String(32), nullable=True),
    )

    # ── workforce_batches ────────────────────────────────────────────────
    op.create_table(
        "workforce_batches",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("owner_id", sa.String(36), nullable=True, index=True),
        sa.Column("name", sa.String(255), nullable=True),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("aggregate_stats", sa.JSON(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("workforce_batches")
    op.drop_table("skill_edges")
    op.drop_table("skills")
    op.drop_table("talent_scores")
    op.drop_table("talent_profiles")
