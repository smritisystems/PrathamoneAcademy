# /**
#  * @file        library.py
#  * @project     PrathamOne Academy Coaching Institute Management System
#  * @module      backend.app.models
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
#  * @description SQLAlchemy ORM models extending StudyMaterial into a unified SSOT Digital Library (collections, multi-scopes, progress, bookmarks, annotations, and audit logs).
#  */

from datetime import datetime
from typing import Optional, List
from sqlalchemy import (
    String,
    Boolean,
    DateTime,
    ForeignKey,
    func,
    Integer,
    Float,
    Text,
    Index,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.core.database import Base


class LibraryCollection(Base):
    """Master entity for curated syllabus playlists, chapter packs, and PYQ test bundles."""

    __tablename__ = "library_collections"
    __table_args__ = (
        Index("ix_lib_col_inst_env", "institution_id", "is_demo"),
        Index("ix_lib_col_std_subj", "standard_id", "subject_id"),
    )

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    institution_id: Mapped[int] = mapped_column(
        ForeignKey("institutions.id", ondelete="CASCADE"), nullable=False, default=1
    )
    created_by_user_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )
    academic_year_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("academic_years.id", ondelete="SET NULL"), nullable=True, index=True
    )
    standard_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("standards.id", ondelete="SET NULL"), nullable=True, index=True
    )
    division_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("divisions.id", ondelete="SET NULL"), nullable=True, index=True
    )
    subject_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("subjects.id", ondelete="SET NULL"), nullable=True, index=True
    )
    canonical_subject_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("canonical_subjects.id", ondelete="SET NULL"), nullable=True, index=True
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    # playlist | chapter_pack | pyq_bundle | syllabus_unit
    collection_type: Mapped[str] = mapped_column(
        String(40), default="playlist", server_default="playlist", nullable=False
    )
    exam_track: Mapped[Optional[str]] = mapped_column(String(80), nullable=True, index=True)
    sort_order: Mapped[int] = mapped_column(Integer, default=0, server_default="0", nullable=False)
    is_published: Mapped[bool] = mapped_column(
        Boolean, default=True, server_default="true", nullable=False
    )
    is_demo: Mapped[bool] = mapped_column(
        Boolean, default=False, server_default="false", nullable=False, index=True
    )
    data_environment: Mapped[str] = mapped_column(
        String(20), default="PRODUCTION", server_default="PRODUCTION", nullable=False, index=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )

    items: Mapped[List["LibraryCollectionItem"]] = relationship(
        "LibraryCollectionItem", back_populates="collection", cascade="all, delete-orphan"
    )


class LibraryCollectionItem(Base):
    """Relationship mapping ordered StudyMaterial items into curated LibraryCollections."""

    __tablename__ = "library_collection_items"
    __table_args__ = (
        UniqueConstraint("collection_id", "material_id", name="uq_lib_collection_material"),
    )

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    collection_id: Mapped[int] = mapped_column(
        ForeignKey("library_collections.id", ondelete="CASCADE"), nullable=False, index=True
    )
    material_id: Mapped[int] = mapped_column(
        ForeignKey("study_materials.id", ondelete="CASCADE"), nullable=False, index=True
    )
    sequence_order: Mapped[int] = mapped_column(Integer, default=1, server_default="1", nullable=False)
    is_required: Mapped[bool] = mapped_column(
        Boolean, default=True, server_default="true", nullable=False
    )
    notes: Mapped[Optional[str]] = mapped_column(String(300), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    collection: Mapped["LibraryCollection"] = relationship("LibraryCollection", back_populates="items")
    material: Mapped["StudyMaterial"] = relationship("StudyMaterial")


class LibraryResourceScope(Base):
    """Rule 011 multi-mapping relationship allowing one canonical resource to serve multiple batches/standards/boards."""

    __tablename__ = "library_resource_scopes"
    __table_args__ = (
        Index("ix_lib_scope_lookup", "institution_id", "standard_id", "division_id", "board_id"),
    )

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    institution_id: Mapped[int] = mapped_column(
        ForeignKey("institutions.id", ondelete="CASCADE"), nullable=False, default=1
    )
    material_id: Mapped[int] = mapped_column(
        ForeignKey("study_materials.id", ondelete="CASCADE"), nullable=False, index=True
    )
    academic_year_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("academic_years.id", ondelete="SET NULL"), nullable=True, index=True
    )
    board_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("boards.id", ondelete="SET NULL"), nullable=True, index=True
    )
    standard_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("standards.id", ondelete="CASCADE"), nullable=True, index=True
    )
    division_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("divisions.id", ondelete="CASCADE"), nullable=True, index=True
    )
    subject_mapping_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("subject_mappings.id", ondelete="SET NULL"), nullable=True, index=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    material: Mapped["StudyMaterial"] = relationship("StudyMaterial", back_populates="scopes")


class LibraryReadingProgress(Base):
    """Transaction tracking per-learner resume position, completion percentage, and time spent."""

    __tablename__ = "library_reading_progress"
    __table_args__ = (
        UniqueConstraint("material_id", "user_id", name="uq_lib_progress_material_user"),
        Index("ix_lib_prog_inst_student", "institution_id", "student_id"),
    )

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    institution_id: Mapped[int] = mapped_column(
        ForeignKey("institutions.id", ondelete="CASCADE"), nullable=False, default=1
    )
    material_id: Mapped[int] = mapped_column(
        ForeignKey("study_materials.id", ondelete="CASCADE"), nullable=False, index=True
    )
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    student_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("students.id", ondelete="CASCADE"), nullable=True, index=True
    )
    last_page: Mapped[int] = mapped_column(Integer, default=1, server_default="1", nullable=False)
    last_position_seconds: Mapped[int] = mapped_column(
        Integer, default=0, server_default="0", nullable=False
    )
    completion_pct: Mapped[float] = mapped_column(
        Float, default=0.0, server_default="0", nullable=False
    )
    total_time_seconds: Mapped[int] = mapped_column(
        Integer, default=0, server_default="0", nullable=False
    )
    is_completed: Mapped[bool] = mapped_column(
        Boolean, default=False, server_default="false", nullable=False
    )
    last_opened_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )


class LibraryBookmark(Base):
    """Transaction storing learner page or timestamp bookmarks inside a StudyMaterial."""

    __tablename__ = "library_bookmarks"
    __table_args__ = (
        Index("ix_lib_bm_mat_user", "material_id", "user_id"),
    )

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    institution_id: Mapped[int] = mapped_column(
        ForeignKey("institutions.id", ondelete="CASCADE"), nullable=False, default=1
    )
    material_id: Mapped[int] = mapped_column(
        ForeignKey("study_materials.id", ondelete="CASCADE"), nullable=False, index=True
    )
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    student_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("students.id", ondelete="CASCADE"), nullable=True, index=True
    )
    page_number: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    timestamp_seconds: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    label: Mapped[str] = mapped_column(String(160), default="Bookmark", nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )


class LibraryAnnotation(Base):
    """Transaction storing learner highlights, personal study notes, or teacher-shared class notes."""

    __tablename__ = "library_annotations"
    __table_args__ = (
        Index("ix_lib_ann_mat_user", "material_id", "user_id"),
    )

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    institution_id: Mapped[int] = mapped_column(
        ForeignKey("institutions.id", ondelete="CASCADE"), nullable=False, default=1
    )
    material_id: Mapped[int] = mapped_column(
        ForeignKey("study_materials.id", ondelete="CASCADE"), nullable=False, index=True
    )
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    student_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("students.id", ondelete="CASCADE"), nullable=True, index=True
    )
    page_number: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    timestamp_seconds: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    color: Mapped[str] = mapped_column(String(20), default="amber", server_default="amber", nullable=False)
    note_text: Mapped[str] = mapped_column(Text, nullable=False)
    highlight_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    is_shared_with_class: Mapped[bool] = mapped_column(
        Boolean, default=False, server_default="false", nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )


class LibraryAccessLog(Base):
    """Ledger capturing views, streams, and watermarked downloads for analytics and audit."""

    __tablename__ = "library_access_logs"
    __table_args__ = (
        Index("ix_lib_log_mat_created", "material_id", "created_at"),
    )

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    institution_id: Mapped[int] = mapped_column(
        ForeignKey("institutions.id", ondelete="CASCADE"), nullable=False, default=1
    )
    material_id: Mapped[int] = mapped_column(
        ForeignKey("study_materials.id", ondelete="CASCADE"), nullable=False, index=True
    )
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    student_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("students.id", ondelete="SET NULL"), nullable=True, index=True
    )
    action: Mapped[str] = mapped_column(String(30), default="view", nullable=False)
    watermark_token: Mapped[Optional[str]] = mapped_column(String(80), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
