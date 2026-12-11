"""Create the checks table.

Revision ID: 0002_create_checks
Revises: 0001_create_monitors
"""

import sqlalchemy as sa
from alembic import op

revision: str = "0002_create_checks"
down_revision: str | None = "0001_create_monitors"
branch_labels: str | None = None
depends_on: str | None = None


def upgrade() -> None:
    op.create_table(
        "checks",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "monitor_id",
            sa.Integer(),
            sa.ForeignKey("monitors.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "checked_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.Column("success", sa.Boolean(), nullable=False),
        sa.Column("status_code", sa.Integer(), nullable=True),
        sa.Column("response_time_ms", sa.Integer(), nullable=True),
        sa.Column("error_message", sa.Text(), nullable=True),
    )
    op.create_index("ix_checks_monitor_id_checked_at", "checks", ["monitor_id", "checked_at"])


def downgrade() -> None:
    op.drop_index("ix_checks_monitor_id_checked_at", table_name="checks")
    op.drop_table("checks")
