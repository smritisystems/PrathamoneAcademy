# /**
#  * @file        065_digital_library_unification.py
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
#  * @description Upgrade study_materials into unified Digital Library SSOT master and create library curation, scope mapping, reading progress, bookmark, annotation, and audit tables.
#  */

"""Digital Library Unification on StudyMaterial SSOT

Revision ID: 065_digital_library_unification
Revises: 064_system_version_history
Create Date: 2026-11-29
"""

from alembic import op
import sqlalchemy as sa

from app.core.permissions_seed import ensure_baseline_role_permissions_sync


revision = "065_digital_library_unification"
down_revision = "064_system_version_history"
branch_labels = None
depends_on = None


def _add_column_if_missing(inspector, table_name: str, column: sa.Column) -> None:
    existing = {col["name"] for col in inspector.get_columns(table_name)}
    if column.name not in existing:
        op.add_column(table_name, column)


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)

    if inspector.has_table("study_materials"):
        op.alter_column("study_materials", "standard_id", existing_type=sa.Integer(), nullable=True)
        op.alter_column("study_materials", "subject_id", existing_type=sa.Integer(), nullable=True)
        op.alter_column(
            "study_materials",
            "file_type",
            existing_type=sa.String(length=20),
            type_=sa.String(length=50),
            existing_nullable=False,
        )

        new_cols = [
            sa.Column(
                "canonical_subject_id",
                sa.Integer(),
                sa.ForeignKey("canonical_subjects.id", ondelete="SET NULL"),
                nullable=True,
            ),
            sa.Column(
                "board_id",
                sa.Integer(),
                sa.ForeignKey("boards.id", ondelete="SET NULL"),
                nullable=True,
            ),
            sa.Column(
                "academic_year_id",
                sa.Integer(),
                sa.ForeignKey("academic_years.id", ondelete="SET NULL"),
                nullable=True,
            ),
            sa.Column(
                "uploaded_by_user_id",
                sa.Integer(),
                sa.ForeignKey("users.id", ondelete="SET NULL"),
                nullable=True,
            ),
            sa.Column(
                "resource_kind",
                sa.String(length=40),
                nullable=False,
                server_default="notes",
            ),
            sa.Column("sha256_checksum", sa.String(length=64), nullable=True),
            sa.Column("storage_path", sa.String(length=500), nullable=True),
            sa.Column("mime_type", sa.String(length=150), nullable=True),
            sa.Column("original_filename", sa.String(length=255), nullable=True),
            sa.Column("page_count", sa.Integer(), nullable=True),
            sa.Column("duration_seconds", sa.Integer(), nullable=True),
            sa.Column("thumbnail_path", sa.String(length=500), nullable=True),
            sa.Column("chapter_tag", sa.String(length=120), nullable=True),
            sa.Column("exam_track", sa.String(length=80), nullable=True),
            sa.Column("tags_json", sa.Text(), nullable=True),
            sa.Column(
                "status",
                sa.String(length=20),
                nullable=False,
                server_default="published",
            ),
            sa.Column(
                "allow_download",
                sa.Boolean(),
                nullable=False,
                server_default=sa.text("true"),
            ),
            sa.Column(
                "is_demo",
                sa.Boolean(),
                nullable=False,
                server_default=sa.text("false"),
            ),
            sa.Column(
                "data_environment",
                sa.String(length=20),
                nullable=False,
                server_default="PRODUCTION",
            ),
            sa.Column("search_text", sa.Text(), nullable=True),
            sa.Column(
                "updated_at",
                sa.DateTime(timezone=True),
                server_default=sa.text("NOW()"),
                nullable=False,
            ),
        ]
        for col in new_cols:
            _add_column_if_missing(inspector, "study_materials", col)

        existing_indexes = {idx["name"] for idx in inspector.get_indexes("study_materials")}
        if "ix_study_mat_inst_env_status" not in existing_indexes:
            op.create_index(
                "ix_study_mat_inst_env_status",
                "study_materials",
                ["institution_id", "is_demo", "status"],
            )
        if "ix_study_mat_sha256" not in existing_indexes:
            op.create_index("ix_study_mat_sha256", "study_materials", ["sha256_checksum"])
        if bind.dialect.name == "postgresql":
            op.execute(
                """
                CREATE INDEX IF NOT EXISTS ix_study_mat_fts
                ON study_materials
                USING gin (
                    to_tsvector('english', coalesce(title, '') || ' ' || coalesce(description, '') || ' ' || coalesce(chapter_tag, '') || ' ' || coalesce(search_text, ''))
                );
                """
            )

    if not inspector.has_table("library_collections"):
        op.create_table(
            "library_collections",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column(
                "institution_id",
                sa.Integer(),
                sa.ForeignKey("institutions.id", ondelete="CASCADE"),
                nullable=False,
                server_default="1",
            ),
            sa.Column(
                "created_by_user_id",
                sa.Integer(),
                sa.ForeignKey("users.id", ondelete="SET NULL"),
                nullable=True,
            ),
            sa.Column(
                "academic_year_id",
                sa.Integer(),
                sa.ForeignKey("academic_years.id", ondelete="SET NULL"),
                nullable=True,
            ),
            sa.Column(
                "standard_id",
                sa.Integer(),
                sa.ForeignKey("standards.id", ondelete="SET NULL"),
                nullable=True,
            ),
            sa.Column(
                "division_id",
                sa.Integer(),
                sa.ForeignKey("divisions.id", ondelete="SET NULL"),
                nullable=True,
            ),
            sa.Column(
                "subject_id",
                sa.Integer(),
                sa.ForeignKey("subjects.id", ondelete="SET NULL"),
                nullable=True,
            ),
            sa.Column(
                "canonical_subject_id",
                sa.Integer(),
                sa.ForeignKey("canonical_subjects.id", ondelete="SET NULL"),
                nullable=True,
            ),
            sa.Column("title", sa.String(length=200), nullable=False),
            sa.Column("description", sa.Text(), nullable=True),
            sa.Column("collection_type", sa.String(length=40), nullable=False, server_default="playlist"),
            sa.Column("exam_track", sa.String(length=80), nullable=True),
            sa.Column("sort_order", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("is_published", sa.Boolean(), nullable=False, server_default=sa.text("true")),
            sa.Column("is_demo", sa.Boolean(), nullable=False, server_default=sa.text("false")),
            sa.Column("data_environment", sa.String(length=20), nullable=False, server_default="PRODUCTION"),
            sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("NOW()"), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("NOW()"), nullable=False),
        )
        op.create_index("ix_lib_col_inst_env", "library_collections", ["institution_id", "is_demo"])
        op.create_index("ix_lib_col_std_subj", "library_collections", ["standard_id", "subject_id"])

    if not inspector.has_table("library_collection_items"):
        op.create_table(
            "library_collection_items",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column(
                "collection_id",
                sa.Integer(),
                sa.ForeignKey("library_collections.id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column(
                "material_id",
                sa.Integer(),
                sa.ForeignKey("study_materials.id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column("sequence_order", sa.Integer(), nullable=False, server_default="1"),
            sa.Column("is_required", sa.Boolean(), nullable=False, server_default=sa.text("true")),
            sa.Column("notes", sa.String(length=300), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("NOW()"), nullable=False),
            sa.UniqueConstraint("collection_id", "material_id", name="uq_lib_collection_material"),
        )
        op.create_index("ix_lib_ci_col", "library_collection_items", ["collection_id"])
        op.create_index("ix_lib_ci_mat", "library_collection_items", ["material_id"])

    if not inspector.has_table("library_resource_scopes"):
        op.create_table(
            "library_resource_scopes",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column(
                "institution_id",
                sa.Integer(),
                sa.ForeignKey("institutions.id", ondelete="CASCADE"),
                nullable=False,
                server_default="1",
            ),
            sa.Column(
                "material_id",
                sa.Integer(),
                sa.ForeignKey("study_materials.id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column(
                "academic_year_id",
                sa.Integer(),
                sa.ForeignKey("academic_years.id", ondelete="SET NULL"),
                nullable=True,
            ),
            sa.Column(
                "board_id",
                sa.Integer(),
                sa.ForeignKey("boards.id", ondelete="SET NULL"),
                nullable=True,
            ),
            sa.Column(
                "standard_id",
                sa.Integer(),
                sa.ForeignKey("standards.id", ondelete="CASCADE"),
                nullable=True,
            ),
            sa.Column(
                "division_id",
                sa.Integer(),
                sa.ForeignKey("divisions.id", ondelete="CASCADE"),
                nullable=True,
            ),
            sa.Column(
                "subject_mapping_id",
                sa.Integer(),
                sa.ForeignKey("subject_mappings.id", ondelete="SET NULL"),
                nullable=True,
            ),
            sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("NOW()"), nullable=False),
        )
        op.create_index("ix_lib_scope_mat", "library_resource_scopes", ["material_id"])
        op.create_index(
            "ix_lib_scope_lookup",
            "library_resource_scopes",
            ["institution_id", "standard_id", "division_id", "board_id"],
        )

    if not inspector.has_table("library_reading_progress"):
        op.create_table(
            "library_reading_progress",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column(
                "institution_id",
                sa.Integer(),
                sa.ForeignKey("institutions.id", ondelete="CASCADE"),
                nullable=False,
                server_default="1",
            ),
            sa.Column(
                "material_id",
                sa.Integer(),
                sa.ForeignKey("study_materials.id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column(
                "user_id",
                sa.Integer(),
                sa.ForeignKey("users.id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column(
                "student_id",
                sa.Integer(),
                sa.ForeignKey("students.id", ondelete="CASCADE"),
                nullable=True,
            ),
            sa.Column("last_page", sa.Integer(), nullable=False, server_default="1"),
            sa.Column("last_position_seconds", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("completion_pct", sa.Float(), nullable=False, server_default="0"),
            sa.Column("total_time_seconds", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("is_completed", sa.Boolean(), nullable=False, server_default=sa.text("false")),
            sa.Column("last_opened_at", sa.DateTime(timezone=True), server_default=sa.text("NOW()"), nullable=False),
            sa.UniqueConstraint("material_id", "user_id", name="uq_lib_progress_material_user"),
        )
        op.create_index("ix_lib_prog_inst_student", "library_reading_progress", ["institution_id", "student_id"])

    if not inspector.has_table("library_bookmarks"):
        op.create_table(
            "library_bookmarks",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column(
                "institution_id",
                sa.Integer(),
                sa.ForeignKey("institutions.id", ondelete="CASCADE"),
                nullable=False,
                server_default="1",
            ),
            sa.Column(
                "material_id",
                sa.Integer(),
                sa.ForeignKey("study_materials.id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column(
                "user_id",
                sa.Integer(),
                sa.ForeignKey("users.id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column(
                "student_id",
                sa.Integer(),
                sa.ForeignKey("students.id", ondelete="CASCADE"),
                nullable=True,
            ),
            sa.Column("page_number", sa.Integer(), nullable=True),
            sa.Column("timestamp_seconds", sa.Integer(), nullable=True),
            sa.Column("label", sa.String(length=160), nullable=False, server_default="Bookmark"),
            sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("NOW()"), nullable=False),
        )
        op.create_index("ix_lib_bm_mat_user", "library_bookmarks", ["material_id", "user_id"])

    if not inspector.has_table("library_annotations"):
        op.create_table(
            "library_annotations",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column(
                "institution_id",
                sa.Integer(),
                sa.ForeignKey("institutions.id", ondelete="CASCADE"),
                nullable=False,
                server_default="1",
            ),
            sa.Column(
                "material_id",
                sa.Integer(),
                sa.ForeignKey("study_materials.id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column(
                "user_id",
                sa.Integer(),
                sa.ForeignKey("users.id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column(
                "student_id",
                sa.Integer(),
                sa.ForeignKey("students.id", ondelete="CASCADE"),
                nullable=True,
            ),
            sa.Column("page_number", sa.Integer(), nullable=True),
            sa.Column("timestamp_seconds", sa.Integer(), nullable=True),
            sa.Column("color", sa.String(length=20), nullable=False, server_default="amber"),
            sa.Column("note_text", sa.Text(), nullable=False),
            sa.Column("highlight_json", sa.Text(), nullable=True),
            sa.Column("is_shared_with_class", sa.Boolean(), nullable=False, server_default=sa.text("false")),
            sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("NOW()"), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("NOW()"), nullable=False),
        )
        op.create_index("ix_lib_ann_mat_user", "library_annotations", ["material_id", "user_id"])

    if not inspector.has_table("library_access_logs"):
        op.create_table(
            "library_access_logs",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column(
                "institution_id",
                sa.Integer(),
                sa.ForeignKey("institutions.id", ondelete="CASCADE"),
                nullable=False,
                server_default="1",
            ),
            sa.Column(
                "material_id",
                sa.Integer(),
                sa.ForeignKey("study_materials.id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column(
                "user_id",
                sa.Integer(),
                sa.ForeignKey("users.id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column(
                "student_id",
                sa.Integer(),
                sa.ForeignKey("students.id", ondelete="SET NULL"),
                nullable=True,
            ),
            sa.Column("action", sa.String(length=30), nullable=False, server_default="view"),
            sa.Column("watermark_token", sa.String(length=80), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("NOW()"), nullable=False),
        )
        op.create_index("ix_lib_log_mat_created", "library_access_logs", ["material_id", "created_at"])

    ensure_baseline_role_permissions_sync(bind)


def downgrade() -> None:
    op.drop_table("library_access_logs")
    op.drop_table("library_annotations")
    op.drop_table("library_bookmarks")
    op.drop_table("library_reading_progress")
    op.drop_table("library_resource_scopes")
    op.drop_table("library_collection_items")
    op.drop_table("library_collections")
