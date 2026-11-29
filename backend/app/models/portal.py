# /**
#  * @file        portal.py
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
#  * @created     2026-11-04
#  * @updated     2026-11-29
#  *
#  * @description SQLAlchemy models defining student portal credentials, announcements, and unified Digital Library / StudyMaterial resource master.
#  */

from sqlalchemy import String, Boolean, DateTime, ForeignKey, func, Integer, Text, Date, Index, text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from datetime import datetime, date
from typing import Optional, List
from app.core.database import Base


class TimetableEntry(Base):
    __tablename__ = "timetable_entries"
    __table_args__ = (
        Index(
            "uq_timetable_division_slot",
            "division_id",
            "day_of_week",
            "start_time",
            unique=True,
            postgresql_where=text("is_active = true"),
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    division_id: Mapped[int] = mapped_column(
        ForeignKey("divisions.id", ondelete="CASCADE"), nullable=False
    )
    subject_id: Mapped[int] = mapped_column(
        ForeignKey("subjects.id", ondelete="CASCADE"), nullable=False
    )
    subject_mapping_id: Mapped[int | None] = mapped_column(
        ForeignKey("subject_mappings.id", ondelete="SET NULL"), nullable=True, index=True
    )
    teacher_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    day_of_week: Mapped[str] = mapped_column(String(15), nullable=False)
    start_time: Mapped[str] = mapped_column(String(10), nullable=False)
    end_time: Mapped[str] = mapped_column(String(10), nullable=False)
    room_number: Mapped[str | None] = mapped_column(String(20), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    division: Mapped["Division"] = relationship("Division")
    subject: Mapped["Subject"] = relationship("Subject")
    subject_mapping: Mapped["SubjectMapping | None"] = relationship("SubjectMapping")
    teacher: Mapped["User | None"] = relationship("User", foreign_keys=[teacher_id])


class StudyMaterial(Base):
    """Canonical SSOT Resource Master for Digital Library & Study Materials."""

    __tablename__ = "study_materials"
    __table_args__ = (
        Index("ix_study_mat_inst_env_status", "institution_id", "is_demo", "status"),
        Index("ix_study_mat_sha256", "sha256_checksum"),
    )

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    institution_id: Mapped[int] = mapped_column(
        ForeignKey("institutions.id", ondelete="CASCADE"), nullable=False
    )
    standard_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("standards.id", ondelete="CASCADE"), nullable=True
    )
    subject_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("subjects.id", ondelete="CASCADE"), nullable=True
    )
    canonical_subject_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("canonical_subjects.id", ondelete="SET NULL"), nullable=True, index=True
    )
    board_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("boards.id", ondelete="SET NULL"), nullable=True, index=True
    )
    academic_year_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("academic_years.id", ondelete="SET NULL"), nullable=True, index=True
    )
    subject_mapping_id: Mapped[int | None] = mapped_column(
        ForeignKey("subject_mappings.id", ondelete="SET NULL"), nullable=True, index=True
    )
    division_id: Mapped[int | None] = mapped_column(
        ForeignKey("divisions.id", ondelete="SET NULL"), nullable=True
    )
    uploaded_by_user_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    file_type: Mapped[str] = mapped_column(String(50), default="PDF")
    # ebook | notes | pyq | video | audio | slides | eduboard_recording | syllabus
    resource_kind: Mapped[str] = mapped_column(
        String(40), default="notes", server_default="notes", nullable=False, index=True
    )
    file_url: Mapped[str] = mapped_column(String(500), nullable=False)
    file_size_bytes: Mapped[int] = mapped_column(Integer, default=0)
    sha256_checksum: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    storage_path: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    mime_type: Mapped[Optional[str]] = mapped_column(String(150), nullable=True)
    original_filename: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    page_count: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    duration_seconds: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    thumbnail_path: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    chapter_tag: Mapped[Optional[str]] = mapped_column(String(120), nullable=True, index=True)
    exam_track: Mapped[Optional[str]] = mapped_column(String(80), nullable=True, index=True)
    tags_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(
        String(20), default="published", server_default="published", nullable=False, index=True
    )
    allow_download: Mapped[bool] = mapped_column(
        Boolean, default=True, server_default="true", nullable=False
    )
    is_demo: Mapped[bool] = mapped_column(
        Boolean, default=False, server_default="false", nullable=False, index=True
    )
    data_environment: Mapped[str] = mapped_column(
        String(20), default="PRODUCTION", server_default="PRODUCTION", nullable=False, index=True
    )
    search_text: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )

    standard: Mapped["Standard | None"] = relationship("Standard")
    subject: Mapped["Subject | None"] = relationship("Subject")
    canonical_subject: Mapped["CanonicalSubject | None"] = relationship("CanonicalSubject")
    board: Mapped["Board | None"] = relationship("Board")
    subject_mapping: Mapped["SubjectMapping | None"] = relationship("SubjectMapping")
    division: Mapped["Division | None"] = relationship("Division")
    scopes: Mapped[List["LibraryResourceScope"]] = relationship(
        "LibraryResourceScope", back_populates="material", cascade="all, delete-orphan"
    )


class Announcement(Base):
    __tablename__ = "announcements"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    institution_id: Mapped[int] = mapped_column(
        ForeignKey("institutions.id", ondelete="CASCADE"), nullable=False
    )
    standard_id: Mapped[int | None] = mapped_column(
        ForeignKey("standards.id", ondelete="SET NULL"), nullable=True
    )
    division_id: Mapped[int | None] = mapped_column(
        ForeignKey("divisions.id", ondelete="SET NULL"), nullable=True
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    category: Mapped[str] = mapped_column(String(50), default="notice")
    is_pinned: Mapped[bool] = mapped_column(Boolean, default=False)
    publish_date: Mapped[date] = mapped_column(Date, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )


class StudentDocument(Base):
    __tablename__ = "student_documents"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    student_id: Mapped[int] = mapped_column(
        ForeignKey("students.id", ondelete="CASCADE"), nullable=False
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    document_type: Mapped[str] = mapped_column(String(50), nullable=False)
    file_url: Mapped[str] = mapped_column(String(500), nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="verified")
    uploaded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    student: Mapped["Student"] = relationship("Student", back_populates="documents")

