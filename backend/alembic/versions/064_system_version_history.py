# /**
#  * @file        064_system_version_history.py
#  * @project     PrathamOne Academy Coaching Institute Management System
#  * @module      backend.alembic.versions
#  *
#  * @author      Jawahar R. Mallah
#  * @organization Smritisys & AITDL Networks
#  * @client      Prashant Academy Coaching Institute
#  * @copyright   Copyright (c) 2026 PrathamOne EduOS
#  * @license     Proprietary
#  *
#  * @version     1.0.0
#  * @created     2026-11-29
#  * @updated     2026-11-29
#  *
#  * @description Create dedicated system_version_history audit table for per-installation upgrade, migration, repair, and restore timelines.
#  */

"""Create system_version_history audit table

Revision ID: 064_system_version_history
Revises: 063_default_india_network
Create Date: 2026-11-29
"""

from alembic import op
import sqlalchemy as sa


revision = "064_system_version_history"
down_revision = "063_default_india_network"
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    if inspector.has_table("system_version_history"):
        return

    op.create_table(
        "system_version_history",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("app_version", sa.String(length=50), nullable=False),
        sa.Column("build_number", sa.String(length=120), nullable=False),
        sa.Column("schema_revision", sa.String(length=80), nullable=False),
        sa.Column("vault_engine_version", sa.String(length=80), nullable=True),
        sa.Column("runtime_target", sa.String(length=20), nullable=False, server_default="hosted"),
        sa.Column("event_type", sa.String(length=20), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False, server_default="SUCCESS"),
        sa.Column("actor", sa.String(length=80), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column(
            "recorded_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("NOW()"),
            nullable=False,
        ),
    )
    op.create_index("ix_system_version_history_app_version", "system_version_history", ["app_version"])
    op.create_index("ix_system_version_history_schema_revision", "system_version_history", ["schema_revision"])
    op.create_index("ix_system_version_history_event_type", "system_version_history", ["event_type"])
    op.create_index("ix_system_version_history_recorded_at", "system_version_history", ["recorded_at"])


def downgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    if not inspector.has_table("system_version_history"):
        return

    op.drop_index("ix_system_version_history_recorded_at", table_name="system_version_history")
    op.drop_index("ix_system_version_history_event_type", table_name="system_version_history")
    op.drop_index("ix_system_version_history_schema_revision", table_name="system_version_history")
    op.drop_index("ix_system_version_history_app_version", table_name="system_version_history")
    op.drop_table("system_version_history")
