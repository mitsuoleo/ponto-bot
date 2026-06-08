"""create initial tables

Revision ID: cfc4b64c52ad
Revises: 
Create Date: 2026-06-04 01:19:12.247891

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


# revision identifiers, used by Alembic.
revision: str = 'cfc4b64c52ad'
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

user_role_enum = postgresql.ENUM("ADMIN", "USER", name="userrole", create_type=False)
punch_type_enum = postgresql.ENUM(
    "ENTRADA",
    "SAIDA_INTERVALO",
    "VOLTA_INTERVALO",
    "SAIDA_FINAL",
    name="punchtype",
    create_type=False,
)
punch_source_enum = postgresql.ENUM("DISCORD", "WEB", name="punchsource", create_type=False)


def upgrade() -> None:
    bind = op.get_bind()
    user_role_enum.create(bind, checkfirst=True)
    punch_type_enum.create(bind, checkfirst=True)
    punch_source_enum.create(bind, checkfirst=True)

    op.create_table(
        "users",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("discord_id", sa.String(length=32), nullable=False),
        sa.Column("username", sa.String(length=100), nullable=False),
        sa.Column("email", sa.String(length=255), nullable=True),
        sa.Column("hashed_password", sa.String(length=255), nullable=True),
        sa.Column("role", user_role_enum, nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("discord_id"),
        sa.UniqueConstraint("email"),
    )

    op.create_table(
        "work_days",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("date", sa.Date(), nullable=False),
        sa.Column("entrada", sa.DateTime(timezone=True), nullable=True),
        sa.Column("saida_intervalo", sa.DateTime(timezone=True), nullable=True),
        sa.Column("volta_intervalo", sa.DateTime(timezone=True), nullable=True),
        sa.Column("saida_final", sa.DateTime(timezone=True), nullable=True),
        sa.Column("work_hours", sa.Numeric(precision=4, scale=2), nullable=True),
        sa.Column("break_duration", sa.Numeric(precision=4, scale=2), nullable=True),
        sa.Column("expected_return", sa.DateTime(timezone=True), nullable=True),
        sa.Column("is_complete", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("user_id", "date", name="uq_work_days_user_date"),
    )

    op.create_table(
        "punch_records",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("work_day_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("type", punch_type_enum, nullable=False),
        sa.Column("timestamp", sa.DateTime(timezone=True), nullable=False),
        sa.Column("source", punch_source_enum, nullable=False),
        sa.Column("corrected_by", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("original_timestamp", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["corrected_by"], ["users.id"]),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"]),
        sa.ForeignKeyConstraint(["work_day_id"], ["work_days.id"]),
        sa.PrimaryKeyConstraint("id"),
    )


def downgrade() -> None:
    op.drop_table("punch_records")
    op.drop_table("work_days")
    op.drop_table("users")

    bind = op.get_bind()
    punch_source_enum.drop(bind, checkfirst=True)
    punch_type_enum.drop(bind, checkfirst=True)
    user_role_enum.drop(bind, checkfirst=True)
