"""003 — Persist the pipeline's measured wall-clock duration.

Additive only: one nullable column on an existing table. Nothing is dropped and
no existing row is rewritten, so applying this to a live database is safe.

Why it exists: `AgentPipeline.run` already measures the whole run with
perf_counter and then discards the number. The operator console needed a
per-analysis duration, so it reconstructed one by summing the per-agent
`execution_ms` in `agent_pipeline_log` — a sum over the five of ten agents that
record a time at all, divided by the number of runs. On a real run that reads
68 ms against an actual 91.4 ms. Storing the measurement removes the need to
reconstruct it.

Existing rows stay NULL. That is deliberate: those analyses were never timed,
and NULL says so where 0.0 would claim they were instant.

Revision ID: 003_pipeline_duration
Revises: 002_talent_workforce
Create Date: 2026-08-28
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "003_pipeline_duration"
down_revision: Union[str, None] = "002_talent_workforce"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "analysis_results",
        sa.Column(
            "pipeline_ms",
            sa.Float(),
            nullable=True,
            comment=(
                "Wall-clock duration of the whole agent pipeline, in "
                "milliseconds, as measured by perf_counter around the run. "
                "NULL for analyses written before this column existed."
            ),
        ),
    )


def downgrade() -> None:
    op.drop_column("analysis_results", "pipeline_ms")
