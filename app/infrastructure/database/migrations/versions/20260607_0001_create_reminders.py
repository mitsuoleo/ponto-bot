"""create reminders table

Revision ID: 20260607_0001
Revises: cfc4b64c52ad
Create Date: 2026-06-07 00:00:00.000000
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "20260607_0001"
down_revision: Union[str, None] = "cfc4b64c52ad"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

reminder_type_enum = postgresql.ENUM("BREAK_RETURN", "END_OF_DAY", name="remindertype", create_type=False)
reminder_status_enum = postgresql.ENUM("PENDING", "SENT", "CANCELLED", name="reminderstatus", create_type=False)


def upgrade() -> None:
    reminder_type_enum.create(op.get_bind(), checkfirst=True)
    reminder_status_enum.create(op.get_bind(), checkfirst=True)
    op.create_table(
        "reminders",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("discord_id", sa.String(length=32), nullable=False),
        sa.Column("type", reminder_type_enum, nullable=False),
        sa.Column("status", reminder_status_enum, nullable=False),
        sa.Column("due_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("work_day_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("sent_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_reminders_discord_id"), "reminders", ["discord_id"], unique=False)
    op.create_index(op.f("ix_reminders_due_at"), "reminders", ["due_at"], unique=False)
    op.create_index(op.f("ix_reminders_status"), "reminders", ["status"], unique=False)
    op.create_index(op.f("ix_reminders_type"), "reminders", ["type"], unique=False)


def downgrade() -> None:
    op.drop_index(op.f("ix_reminders_type"), table_name="reminders")
    op.drop_index(op.f("ix_reminders_status"), table_name="reminders")
    op.drop_index(op.f("ix_reminders_due_at"), table_name="reminders")
    op.drop_index(op.f("ix_reminders_discord_id"), table_name="reminders")
    op.drop_table("reminders")
    reminder_status_enum.drop(op.get_bind(), checkfirst=True)
    reminder_type_enum.drop(op.get_bind(), checkfirst=True)
