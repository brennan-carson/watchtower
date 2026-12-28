"""Create the incidents table.

Revision ID: 0003_create_incidents
Revises: 0002_create_checks
"""

import sqlalchemy as sa
from alembic import op

revision: str = "0003_create_incidents"
down_revision: str | None = "0002_create_checks"
branch_labels: str | None = None
depends_on: str | None = None


def upgrade() -> None:
    op.create_table(
        "incidents",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "monitor_id",
            sa.Integer(),
            sa.ForeignKey("monitors.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "started_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.Column("resolved_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index("ix_incidents_monitor_id_started_at", "incidents", ["monitor_id", "started_at"])


def downgrade() -> None:
    op.drop_index("ix_incidents_monitor_id_started_at", table_name="incidents")
    op.drop_table("incidents")
