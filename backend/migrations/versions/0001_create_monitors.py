"""Create the monitors table.

Revision ID: 0001_create_monitors
Revises:
"""

import sqlalchemy as sa
from alembic import op

revision: str = "0001_create_monitors"
down_revision: str | None = None
branch_labels: str | None = None
depends_on: str | None = None


def upgrade() -> None:
    op.create_table(
        "monitors",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("url", sa.Text(), nullable=False),
        sa.Column("interval_seconds", sa.Integer(), server_default=sa.text("300"), nullable=False),
        sa.Column("timeout_seconds", sa.Integer(), server_default=sa.text("10"), nullable=False),
        sa.Column(
            "expected_status_code", sa.Integer(), server_default=sa.text("200"), nullable=False
        ),
        sa.Column("failure_threshold", sa.Integer(), server_default=sa.text("2"), nullable=False),
        sa.Column("is_active", sa.Boolean(), server_default=sa.text("true"), nullable=False),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.CheckConstraint("interval_seconds BETWEEN 60 AND 86400", name="ck_monitor_interval"),
        sa.CheckConstraint("timeout_seconds BETWEEN 1 AND 30", name="ck_monitor_timeout"),
        sa.CheckConstraint(
            "expected_status_code BETWEEN 100 AND 599", name="ck_monitor_status_code"
        ),
        sa.CheckConstraint(
            "failure_threshold BETWEEN 1 AND 10", name="ck_monitor_failure_threshold"
        ),
    )


def downgrade() -> None:
    op.drop_table("monitors")
