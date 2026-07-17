"""Initial schema

Revision ID: 001
Revises:
Create Date: 2026-07-17

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = "001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "agents",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("hostname", sa.String(255), unique=True, nullable=False),
        sa.Column("ip_address", postgresql.INET, nullable=True),
        sa.Column("version", sa.String(50), nullable=True),
        sa.Column("last_seen", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("collect_requested", sa.Boolean, default=False),
    )
    op.create_table(
        "printers",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("agent_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("agents.id"), nullable=True),
        sa.Column("printer_name", sa.String(255), nullable=False),
        sa.Column("model", sa.String(255), nullable=True),
        sa.Column("driver", sa.String(255), nullable=True),
        sa.Column("port", sa.String(255), nullable=True),
        sa.Column("hostname", sa.String(255), nullable=True),
        sa.Column("username", sa.String(255), nullable=True),
        sa.Column("status", sa.String(50), default="Unknown"),
        sa.Column("toner_level", sa.Integer, nullable=True),
        sa.Column("total_pages", sa.BigInteger, nullable=True),
        sa.Column("last_job_time", sa.DateTime(timezone=True), nullable=True),
        sa.Column("discovered_via", sa.String(20), default="agent"),
        sa.Column("ip_address", postgresql.INET, nullable=True),
        sa.Column("error_message", sa.Text, nullable=True),
        sa.Column("discovered_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_table(
        "printer_history",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("printer_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("printers.id", ondelete="CASCADE"), nullable=False),
        sa.Column("total_pages", sa.BigInteger, nullable=True),
        sa.Column("toner_level", sa.Integer, nullable=True),
        sa.Column("recorded_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("ix_printer_history_recorded_at", "printer_history", ["recorded_at"])
    op.create_table(
        "scan_jobs",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("started_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("finished_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("status", sa.String(50), default="running"),
        sa.Column("printers_found", sa.Integer, default=0),
        sa.Column("agents_responded", sa.Integer, default=0),
        sa.Column("initiated_by", sa.String(255), nullable=True),
        sa.Column("progress", sa.Integer, default=0),
        sa.Column("message", sa.Text, nullable=True),
    )
    op.create_table(
        "reports",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("filename", sa.String(255), nullable=False),
        sa.Column("format", sa.String(10), nullable=False),
        sa.Column("generated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("period_start", sa.Date, nullable=True),
        sa.Column("period_end", sa.Date, nullable=True),
        sa.Column("filters", postgresql.JSONB, nullable=True),
    )
    op.create_table(
        "settings",
        sa.Column("key", sa.String(100), primary_key=True),
        sa.Column("value", sa.Text, nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )


def downgrade() -> None:
    op.drop_table("settings")
    op.drop_table("reports")
    op.drop_table("scan_jobs")
    op.drop_index("ix_printer_history_recorded_at")
    op.drop_table("printer_history")
    op.drop_table("printers")
    op.drop_table("agents")
