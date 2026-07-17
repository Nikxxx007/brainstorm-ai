"""Add generated mode proposals.

Revision ID: 202605220001
Revises: 202605140001
Create Date: 2026-05-22
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "202605220001"
down_revision: str | None = "202605140001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "mode_proposals",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "project_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("projects.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("input_prompt", sa.Text(), nullable=False),
        sa.Column("status", sa.Text(), server_default="proposed", nullable=False),
        sa.Column("revision", sa.Integer(), server_default="1", nullable=False),
        sa.Column("mode_config", postgresql.JSONB(), nullable=False),
        sa.Column("metadata", postgresql.JSONB()),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("idx_mode_proposals_project_id", "mode_proposals", ["project_id"])
    op.add_column(
        "workflow_runs",
        sa.Column("mode_proposal_id", postgresql.UUID(as_uuid=True), nullable=True),
    )
    op.create_foreign_key(
        "fk_workflow_runs_mode_proposal_id",
        "workflow_runs",
        "mode_proposals",
        ["mode_proposal_id"],
        ["id"],
        ondelete="SET NULL",
    )
    op.create_index(
        "idx_workflow_runs_mode_proposal_id",
        "workflow_runs",
        ["mode_proposal_id"],
    )


def downgrade() -> None:
    op.drop_index("idx_workflow_runs_mode_proposal_id", table_name="workflow_runs")
    op.drop_constraint(
        "fk_workflow_runs_mode_proposal_id",
        "workflow_runs",
        type_="foreignkey",
    )
    op.drop_column("workflow_runs", "mode_proposal_id")
    op.drop_index("idx_mode_proposals_project_id", table_name="mode_proposals")
    op.drop_table("mode_proposals")
