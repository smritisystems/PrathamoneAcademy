# /**
#  * @file        066_branch_digest_snapshots.py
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
#  * @created     2026-12-03
#  * @updated     2026-12-03
#  *
#  * @description Add branch_digest_snapshots aggregate KPI table for multi-branch director cloud rollup.
#  */

"""Add branch_digest_snapshots table for multi-branch rollup

Revision ID: 066_branch_digest_snapshots
Revises: 065_digital_library_unification
Create Date: 2026-12-03
"""

from alembic import op
import sqlalchemy as sa


revision = "066_branch_digest_snapshots"
down_revision = "065_digital_library_unification"
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    if inspector.has_table("branch_digest_snapshots"):
        return

    op.create_table(
        "branch_digest_snapshots",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("institution_id", sa.Integer(), sa.ForeignKey("institutions.id", ondelete="CASCADE"), nullable=False),
        sa.Column("branch_id", sa.Integer(), sa.ForeignKey("institution_branches.id", ondelete="SET NULL"), nullable=True),
        sa.Column("branch_code", sa.String(length=50), nullable=False),
        sa.Column("branch_name", sa.String(length=150), nullable=False),
        sa.Column("city", sa.String(length=100), nullable=True),
        sa.Column("sync_source", sa.String(length=30), nullable=False, server_default="local_compute"),
        sa.Column("as_of_date", sa.String(length=20), nullable=False),
        sa.Column("active_students", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("new_admissions_30d", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("total_fees_collected", sa.Float(), nullable=False, server_default="0"),
        sa.Column("total_fees_pending", sa.Float(), nullable=False, server_default="0"),
        sa.Column("today_attendance_pct", sa.Float(), nullable=False, server_default="0"),
        sa.Column("active_staff", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("last_backup_at", sa.String(length=64), nullable=True),
        sa.Column("synced_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint("institution_id", "branch_code", name="uq_branch_digest_inst_code"),
    )
    op.create_index("ix_branch_digest_inst_id", "branch_digest_snapshots", ["institution_id"])


def downgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    if inspector.has_table("branch_digest_snapshots"):
        op.drop_index("ix_branch_digest_inst_id", table_name="branch_digest_snapshots")
        op.drop_table("branch_digest_snapshots")
