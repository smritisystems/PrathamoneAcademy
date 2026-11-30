# /**
#  * @file        library.py
#  * @project     PrathamOne Academy Coaching Institute Management System
#  * @module      backend.app.api.v1.endpoints
#  *
#  * @author      Jawahar R. Mallah
#  * @organization Smritisys & AITDL Networks
#  * @client      Prashant Academy Coaching Institute
#  * @copyright   Copyright (c) 2026 PrathamOne EduOS
#  * @license     Proprietary
#  *
#  * @version     1.0.0
#  * @created     2026-11-29
#  * @updated     2026-11-30
#  *
#  * @description Unified Digital Library REST API (upload, deduplicated PRATHAM_DATA_ROOT storage, HTTP 206 streaming, PyMuPDF thumbnails & watermarking, curated collections, multi-scopes, progress, bookmarks, annotations, cohort analytics, and Homework/EduBoard bridges).
#  */

import json
import uuid
from datetime import date, datetime, timedelta, timezone
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, File, Form, Header, HTTPException, Query, Response, UploadFile, status
from fastapi.responses import FileResponse, StreamingResponse
from pydantic import BaseModel, Field
from sqlalchemy import and_, desc, func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.database import get_db
from app.core.deps import (
    enforce_institution_access,
    get_current_active_user,
    get_data_environment,
    has_permission,
    require_permission,
    resolve_institution_academic_year_id,
)
from app.models.board import Board
from app.models.division import Division
from app.models.eduboard import EduBoard, EduBoardAttachment
from app.models.enrollment import StudentEnrollment
from app.models.homework import HomeworkAssignment, StudentHomeworkRecord
from app.models.library import (
    LibraryAccessLog,
    LibraryAnnotation,
    LibraryBookmark,
    LibraryCollection,
    LibraryCollectionItem,
    LibraryReadingProgress,
    LibraryResourceScope,
)
from app.models.portal import StudyMaterial
from app.models.standard import Standard
from app.models.student import Student
from app.models.subject import CanonicalSubject, Subject
from app.models.user import User
from app.services.homework_service import HomeworkService
from app.services.library_service import (
    build_student_accessible_materials_query,
    build_subject_filter_condition,
    cleanup_orphan_blob_if_unused,
    file_chunk_iterator,
    get_library_policies,
    infer_resource_kind,
    parse_byte_range,
    render_watermarked_pdf_bytes,
    resolve_library_upload_root,
    resolve_subject_lineage,
    save_uploaded_binary,
    sync_resource_scopes,
    update_library_policies,
    validate_library_foreign_keys,
    validate_teacher_library_scope,
    _safe_resolve_under_root,
)

router = APIRouter()

STAFF_MANAGE_ROLES = {"superadmin", "super_admin", "admin", "sysadmin", "principal", "coordinator", "teacher", "staff"}
ADMIN_CURATE_ROLES = {"superadmin", "super_admin", "admin", "sysadmin", "principal", "coordinator"}


class ScopeEntry(BaseModel):
    academic_year_id: Optional[int] = None
    board_id: Optional[int] = None
    standard_id: Optional[int] = None
    division_id: Optional[int] = None
    subject_mapping_id: Optional[int] = None


class LibraryItemCreate(BaseModel):
    standard_id: Optional[int] = None
    subject_id: Optional[int] = None
    canonical_subject_id: Optional[int] = None
    board_id: Optional[int] = None
    academic_year_id: Optional[int] = None
    division_id: Optional[int] = None
    title: str = Field(..., min_length=2, max_length=200)
    description: Optional[str] = None
    file_type: str = Field(default="Link", max_length=50)
    resource_kind: str = Field(default="notes", max_length=40)
    file_url: str = Field(..., min_length=1, max_length=500)
    file_size_bytes: int = Field(default=0, ge=0)
    chapter_tag: Optional[str] = Field(default=None, max_length=120)
    exam_track: Optional[str] = Field(default=None, max_length=80)
    tags: Optional[List[str]] = None
    status: str = Field(default="published", max_length=20)
    allow_download: bool = True
    scopes: Optional[List[ScopeEntry]] = None


class LibraryItemUpdate(BaseModel):
    standard_id: Optional[int] = None
    subject_id: Optional[int] = None
    canonical_subject_id: Optional[int] = None
    board_id: Optional[int] = None
    academic_year_id: Optional[int] = None
    division_id: Optional[int] = None
    title: Optional[str] = Field(None, min_length=2, max_length=200)
    description: Optional[str] = None
    file_type: Optional[str] = Field(None, max_length=50)
    resource_kind: Optional[str] = Field(None, max_length=40)
    file_url: Optional[str] = Field(None, max_length=500)
    chapter_tag: Optional[str] = Field(None, max_length=120)
    exam_track: Optional[str] = Field(None, max_length=80)
    tags: Optional[List[str]] = None
    status: Optional[str] = Field(None, max_length=20)
    allow_download: Optional[bool] = None
    scopes: Optional[List[ScopeEntry]] = None


class CollectionCreate(BaseModel):
    title: str = Field(..., min_length=2, max_length=200)
    description: Optional[str] = None
    collection_type: str = Field(default="playlist", max_length=40)
    academic_year_id: Optional[int] = None
    standard_id: Optional[int] = None
    division_id: Optional[int] = None
    subject_id: Optional[int] = None
    canonical_subject_id: Optional[int] = None
    exam_track: Optional[str] = Field(default=None, max_length=80)
    sort_order: int = 0
    is_published: bool = True


class CollectionUpdate(BaseModel):
    title: Optional[str] = Field(None, min_length=2, max_length=200)
    description: Optional[str] = None
    collection_type: Optional[str] = Field(None, max_length=40)
    standard_id: Optional[int] = None
    division_id: Optional[int] = None
    subject_id: Optional[int] = None
    canonical_subject_id: Optional[int] = None
    exam_track: Optional[str] = None
    sort_order: Optional[int] = None
    is_published: Optional[bool] = None


class CollectionItemAssign(BaseModel):
    material_id: int
    sequence_order: int = 1
    is_required: bool = True
    notes: Optional[str] = Field(default=None, max_length=300)


class ProgressUpsert(BaseModel):
    last_page: int = Field(default=1, ge=1)
    last_position_seconds: int = Field(default=0, ge=0)
    completion_pct: float = Field(default=0.0, ge=0.0, le=100.0)
    delta_time_seconds: int = Field(default=0, ge=0, le=3600)
    is_completed: Optional[bool] = None


class BookmarkCreate(BaseModel):
    page_number: Optional[int] = Field(default=None, ge=1)
    timestamp_seconds: Optional[int] = Field(default=None, ge=0)
    label: str = Field(default="Bookmark", min_length=1, max_length=160)


class AnnotationCreate(BaseModel):
    page_number: Optional[int] = Field(default=None, ge=1)
    timestamp_seconds: Optional[int] = Field(default=None, ge=0)
    color: str = Field(default="amber", max_length=20)
    note_text: str = Field(..., min_length=1, max_length=4000)
    highlight_json: Optional[str] = None
    is_shared_with_class: bool = False


class PolicyUpdatePayload(BaseModel):
    max_upload_mb: Optional[int] = Field(None, ge=1, le=500)
    allow_offline_download: Optional[bool] = None
    enable_pdf_watermark: Optional[bool] = None
    enable_student_annotations: Optional[bool] = None
    allowed_mime_types: Optional[str] = None


class AssignReadingHomeworkPayload(BaseModel):
    standard_id: int
    subject_id: Optional[int] = None
    division_id: Optional[int] = None
    title: Optional[str] = None
    instructions: Optional[str] = None
    due_date: Optional[date] = None
    estimated_duration_minutes: int = Field(default=30, ge=5, le=480)


def _serialize_item(
    sm: StudyMaterial,
    std_name: Optional[str] = None,
    subj_name: Optional[str] = None,
    canon_name: Optional[str] = None,
    div_name: Optional[str] = None,
    uploader_name: Optional[str] = None,
    progress: Optional[LibraryReadingProgress] = None,
) -> Dict[str, Any]:
    tags: List[str] = []
    if sm.tags_json:
        try:
            parsed = json.loads(sm.tags_json)
            if isinstance(parsed, list):
                tags = [str(t) for t in parsed]
        except Exception:
            tags = []

    has_binary = bool(sm.storage_path)
    stream_url = f"/api/v1/library/items/{sm.id}/stream" if has_binary else sm.file_url
    thumbnail_url = f"/api/v1/library/items/{sm.id}/thumbnail" if sm.thumbnail_path else None

    return {
        "id": sm.id,
        "institution_id": sm.institution_id,
        "standard_id": sm.standard_id,
        "standard_name": std_name,
        "subject_id": sm.subject_id,
        "subject_name": subj_name or canon_name,
        "canonical_subject_id": sm.canonical_subject_id,
        "canonical_subject_name": canon_name,
        "board_id": sm.board_id,
        "academic_year_id": sm.academic_year_id,
        "subject_mapping_id": sm.subject_mapping_id,
        "division_id": sm.division_id,
        "division_name": div_name,
        "uploaded_by_user_id": sm.uploaded_by_user_id,
        "uploader_name": uploader_name,
        "title": sm.title,
        "description": sm.description or "",
        "file_type": sm.file_type,
        "resource_kind": sm.resource_kind,
        "file_url": stream_url,
        "stream_url": stream_url,
        "thumbnail_url": thumbnail_url,
        "has_binary": has_binary,
        "mime_type": sm.mime_type,
        "original_filename": sm.original_filename,
        "file_size_bytes": sm.file_size_bytes,
        "sha256_checksum": sm.sha256_checksum,
        "page_count": sm.page_count,
        "duration_seconds": sm.duration_seconds,
        "chapter_tag": sm.chapter_tag,
        "exam_track": sm.exam_track,
        "tags": tags,
        "status": sm.status,
        "allow_download": sm.allow_download,
        "is_demo": sm.is_demo,
        "scopes": [
            {
                "id": sc.id,
                "academic_year_id": sc.academic_year_id,
                "board_id": sc.board_id,
                "standard_id": sc.standard_id,
                "division_id": sc.division_id,
                "subject_mapping_id": sc.subject_mapping_id,
            }
            for sc in (sm.scopes or [])
        ],
        "progress": (
            {
                "last_page": progress.last_page,
                "last_position_seconds": progress.last_position_seconds,
                "completion_pct": round(progress.completion_pct, 1),
                "total_time_seconds": progress.total_time_seconds,
                "is_completed": progress.is_completed,
                "last_opened_at": progress.last_opened_at.isoformat() if progress.last_opened_at else None,
            }
            if progress
            else None
        ),
        "created_at": sm.created_at.isoformat() if sm.created_at else None,
        "updated_at": sm.updated_at.isoformat() if getattr(sm, "updated_at", None) else None,
    }


async def _ensure_item_accessible(
    db: AsyncSession,
    material_id: int,
    current_user: User,
    institution_id: int,
    data_env: str,
) -> StudyMaterial:
    stmt = (
        select(StudyMaterial)
        .options(selectinload(StudyMaterial.scopes))
        .where(StudyMaterial.id == material_id)
    )
    sm = (await db.execute(stmt)).scalar_one_or_none()
    if not sm:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Library item not found.")

    if sm.institution_id != institution_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access forbidden outside your institution.")

    role = (getattr(current_user, "role", "") or "").strip().lower()
    if role == "student":
        if sm.status != "published":
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="This resource is not published.")
        if not current_user.student_id:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="No student profile linked.")
        student = (await db.execute(select(Student).where(Student.id == current_user.student_id))).scalar_one_or_none()
        if not student or student.institution_id != sm.institution_id or bool(student.is_demo) != bool(sm.is_demo):
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Resource not available in your student scope.")
        # Verify student enrollment matches direct or multi-scope access
        allowed_stmt = await build_student_accessible_materials_query(db, student)
        allowed_ids = set((await db.execute(allowed_stmt.with_only_columns(StudyMaterial.id))).scalars().all())
        if sm.id not in allowed_ids:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Resource is not assigned to your class or batch.")
    elif data_env in ("PRODUCTION", "TRAINING"):
        expected_demo = data_env == "TRAINING"
        if bool(sm.is_demo) != expected_demo:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Library item not found in active environment.")
    return sm


async def _load_item_map_context(db: AsyncSession, items: List[StudyMaterial], user_id: int):
    std_ids = {m.standard_id for m in items if m.standard_id}
    subj_ids = {m.subject_id for m in items if m.subject_id}
    canon_ids = {m.canonical_subject_id for m in items if m.canonical_subject_id}
    div_ids = {m.division_id for m in items if m.division_id}
    user_ids = {m.uploaded_by_user_id for m in items if m.uploaded_by_user_id}
    mat_ids = [m.id for m in items]

    std_map = (
        {s.id: s.name for s in (await db.execute(select(Standard).where(Standard.id.in_(std_ids)))).scalars().all()}
        if std_ids else {}
    )
    subj_map = (
        {s.id: s.name for s in (await db.execute(select(Subject).where(Subject.id.in_(subj_ids)))).scalars().all()}
        if subj_ids else {}
    )
    canon_map = (
        {c.id: c.name for c in (await db.execute(select(CanonicalSubject).where(CanonicalSubject.id.in_(canon_ids)))).scalars().all()}
        if canon_ids else {}
    )
    div_map = (
        {d.id: d.name for d in (await db.execute(select(Division).where(Division.id.in_(div_ids)))).scalars().all()}
        if div_ids else {}
    )
    usr_map = (
        {u.id: u.full_name for u in (await db.execute(select(User).where(User.id.in_(user_ids)))).scalars().all()}
        if user_ids else {}
    )
    prog_map = (
        {
            p.material_id: p
            for p in (
                await db.execute(
                    select(LibraryReadingProgress).where(
                        LibraryReadingProgress.material_id.in_(mat_ids),
                        LibraryReadingProgress.user_id == user_id,
                    )
                )
            ).scalars().all()
        }
        if mat_ids else {}
    )
    return std_map, subj_map, canon_map, div_map, usr_map, prog_map


@router.get("/items", response_model=Dict[str, Any])
async def list_library_items(
    standard_id: Optional[int] = Query(None),
    subject_id: Optional[int] = Query(None),
    canonical_subject_id: Optional[int] = Query(None),
    division_id: Optional[int] = Query(None),
    resource_kind: Optional[str] = Query(None),
    exam_track: Optional[str] = Query(None),
    chapter_tag: Optional[str] = Query(None),
    status_filter: Optional[str] = Query(None, alias="status"),
    search: Optional[str] = Query(None),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission("library", "view")),
    institution_id: int = Depends(enforce_institution_access),
    data_env: str = Depends(get_data_environment),
):
    """List Digital Library resources cleanly scoped to active tenant/environment and role."""
    role = (getattr(current_user, "role", "") or "").strip().lower()

    if role == "student":
        if not current_user.student_id:
            return {"items": [], "total": 0, "skip": skip, "limit": limit}
        student = (await db.execute(select(Student).where(Student.id == current_user.student_id))).scalar_one_or_none()
        if not student:
            return {"items": [], "total": 0, "skip": skip, "limit": limit}
        base_stmt = await build_student_accessible_materials_query(
            db,
            student,
            subject_id=subject_id,
            canonical_subject_id=canonical_subject_id,
            resource_kind=resource_kind,
            search=search,
        )
    else:
        base_stmt = select(StudyMaterial).where(StudyMaterial.institution_id == institution_id)
        if data_env in ("PRODUCTION", "TRAINING"):
            base_stmt = base_stmt.where(StudyMaterial.is_demo == (data_env == "TRAINING"))
        if standard_id:
            scope_std = select(LibraryResourceScope.id).where(
                LibraryResourceScope.material_id == StudyMaterial.id,
                LibraryResourceScope.standard_id == standard_id,
            )
            base_stmt = base_stmt.where(or_(StudyMaterial.standard_id == standard_id, scope_std.exists()))
        if division_id:
            scope_div = select(LibraryResourceScope.id).where(
                LibraryResourceScope.material_id == StudyMaterial.id,
                LibraryResourceScope.division_id == division_id,
            )
            base_stmt = base_stmt.where(or_(StudyMaterial.division_id == division_id, scope_div.exists()))
        subj_cond = await build_subject_filter_condition(db, StudyMaterial, subject_id, canonical_subject_id)
        if subj_cond is not None:
            base_stmt = base_stmt.where(subj_cond)
        if resource_kind and resource_kind.lower() != "all":
            base_stmt = base_stmt.where(StudyMaterial.resource_kind == resource_kind.strip().lower())
        if exam_track:
            base_stmt = base_stmt.where(StudyMaterial.exam_track.ilike(f"%{exam_track.strip()}%"))
        if chapter_tag:
            base_stmt = base_stmt.where(StudyMaterial.chapter_tag.ilike(f"%{chapter_tag.strip()}%"))
        if status_filter and status_filter.lower() != "all":
            base_stmt = base_stmt.where(StudyMaterial.status == status_filter.strip().lower())
        else:
            base_stmt = base_stmt.where(StudyMaterial.status != "archived")
        if search and search.strip():
            pat = f"%{search.strip()}%"
            base_stmt = base_stmt.where(
                or_(
                    StudyMaterial.title.ilike(pat),
                    StudyMaterial.description.ilike(pat),
                    StudyMaterial.chapter_tag.ilike(pat),
                    StudyMaterial.exam_track.ilike(pat),
                    StudyMaterial.search_text.ilike(pat),
                )
            )
        base_stmt = base_stmt.order_by(desc(StudyMaterial.created_at))

    total_count = (await db.execute(select(func.count()).select_from(base_stmt.subquery()))).scalar() or 0
    rows = (
        await db.execute(base_stmt.options(selectinload(StudyMaterial.scopes)).offset(skip).limit(limit))
    ).scalars().all()

    std_map, subj_map, canon_map, div_map, usr_map, prog_map = await _load_item_map_context(
        db, rows, current_user.id
    )
    return {
        "items": [
            _serialize_item(
                m,
                std_name=std_map.get(m.standard_id),
                subj_name=subj_map.get(m.subject_id),
                canon_name=canon_map.get(m.canonical_subject_id),
                div_name=div_map.get(m.division_id),
                uploader_name=usr_map.get(m.uploaded_by_user_id),
                progress=prog_map.get(m.id),
            )
            for m in rows
        ],
        "total": total_count,
        "skip": skip,
        "limit": limit,
    }


@router.post("/items/upload", status_code=status.HTTP_201_CREATED, response_model=Dict[str, Any])
async def upload_library_item(
    file: UploadFile = File(...),
    title: str = Form(...),
    description: Optional[str] = Form(None),
    standard_id: Optional[int] = Form(None),
    subject_id: Optional[int] = Form(None),
    canonical_subject_id: Optional[int] = Form(None),
    board_id: Optional[int] = Form(None),
    academic_year_id: Optional[int] = Form(None),
    division_id: Optional[int] = Form(None),
    resource_kind: Optional[str] = Form(None),
    file_type: str = Form("Notes"),
    chapter_tag: Optional[str] = Form(None),
    exam_track: Optional[str] = Form(None),
    tags_json: Optional[str] = Form(None),
    scopes_json: Optional[str] = Form(None),
    allow_download: bool = Form(True),
    status_value: str = Form("published", alias="status"),
    duration_seconds: Optional[int] = Form(None),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission("library", "upload")),
    institution_id: int = Depends(enforce_institution_access),
    data_env: str = Depends(get_data_environment),
):
    """Upload a physical document, audio, or video lecture to PRATHAM_DATA_ROOT with SHA-256 deduplication and PyMuPDF indexing."""
    parsed_scopes: List[Dict[str, Any]] = []
    if scopes_json:
        try:
            raw_sc = json.loads(scopes_json)
            if isinstance(raw_sc, list):
                parsed_scopes = [x for x in raw_sc if isinstance(x, dict)]
        except Exception:
            raise HTTPException(status_code=400, detail="Invalid scopes_json payload.")

    await validate_library_foreign_keys(
        db,
        institution_id,
        standard_id=standard_id,
        division_id=division_id,
        board_id=board_id,
        academic_year_id=academic_year_id,
        scopes=parsed_scopes,
    )
    subj_id, canon_id, sm_id = await resolve_subject_lineage(
        db,
        subject_id,
        canonical_subject_id,
        None,
        standard_id=standard_id,
        board_id=board_id,
    )
    await validate_teacher_library_scope(
        db,
        current_user,
        institution_id,
        standard_id=standard_id,
        division_id=division_id,
        subject_id=subj_id,
        extra_scopes=parsed_scopes,
    )

    policies = await get_library_policies(db, institution_id)
    meta = await save_uploaded_binary(file, max_upload_mb=int(policies.get("max_upload_mb", 50)))

    ext = f".{meta['original_filename'].rsplit('.', 1)[-1].lower()}" if "." in meta["original_filename"] else ""
    norm_kind = infer_resource_kind(meta["mime_type"], ext, resource_kind, file_type)

    resolved_ay = academic_year_id or await resolve_institution_academic_year_id(db, institution_id)
    is_demo_flag = data_env == "TRAINING"

    material = StudyMaterial(
        institution_id=institution_id,
        standard_id=standard_id,
        subject_id=subj_id,
        canonical_subject_id=canon_id,
        board_id=board_id,
        academic_year_id=resolved_ay,
        subject_mapping_id=sm_id,
        division_id=division_id,
        uploaded_by_user_id=current_user.id,
        title=title.strip(),
        description=description.strip() if description else None,
        file_type=file_type.strip() or norm_kind.upper(),
        resource_kind=norm_kind,
        file_url="",
        file_size_bytes=meta["file_size_bytes"],
        sha256_checksum=meta["sha256_checksum"],
        storage_path=meta["storage_path"],
        mime_type=meta["mime_type"],
        original_filename=meta["original_filename"],
        page_count=meta["page_count"],
        duration_seconds=duration_seconds,
        thumbnail_path=meta["thumbnail_path"],
        chapter_tag=chapter_tag.strip() if chapter_tag else None,
        exam_track=exam_track.strip() if exam_track else None,
        tags_json=tags_json,
        status=status_value.strip().lower() if status_value in {"draft", "published", "archived"} else "published",
        allow_download=bool(allow_download),
        is_demo=is_demo_flag,
        data_environment="TRAINING" if is_demo_flag else "PRODUCTION",
        search_text=meta["search_text"],
    )
    try:
        db.add(material)
        await db.flush()
        material.file_url = f"/api/v1/library/items/{material.id}/stream"

        if parsed_scopes:
            await sync_resource_scopes(db, institution_id, material.id, parsed_scopes)

        await db.commit()
    except IntegrityError:
        await db.rollback()
        await cleanup_orphan_blob_if_unused(
            db,
            meta.get("sha256_checksum"),
            meta.get("storage_path"),
            meta.get("thumbnail_path"),
        )
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unable to save study material due to an invalid academic reference or duplicate constraint.",
        )
    await db.refresh(material)
    loaded = (
        await db.execute(
            select(StudyMaterial).options(selectinload(StudyMaterial.scopes)).where(StudyMaterial.id == material.id)
        )
    ).scalar_one()
    std_map, subj_map, canon_map, div_map, usr_map, _ = await _load_item_map_context(db, [loaded], current_user.id)
    return {
        "success": True,
        "item": _serialize_item(
            loaded,
            std_name=std_map.get(loaded.standard_id),
            subj_name=subj_map.get(loaded.subject_id),
            canon_name=canon_map.get(loaded.canonical_subject_id),
            div_name=div_map.get(loaded.division_id),
            uploader_name=usr_map.get(loaded.uploaded_by_user_id),
        ),
    }


@router.post("/items", status_code=status.HTTP_201_CREATED, response_model=Dict[str, Any])
async def create_library_link_item(
    payload: LibraryItemCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission("library", "upload")),
    institution_id: int = Depends(enforce_institution_access),
    data_env: str = Depends(get_data_environment),
):
    """Create a Digital Library entry referencing an external URL or linked media."""
    scopes_dicts = [sc.model_dump() for sc in payload.scopes] if payload.scopes else []
    await validate_library_foreign_keys(
        db,
        institution_id,
        standard_id=payload.standard_id,
        division_id=payload.division_id,
        board_id=payload.board_id,
        academic_year_id=payload.academic_year_id,
        scopes=scopes_dicts,
    )
    subj_id, canon_id, sm_id = await resolve_subject_lineage(
        db,
        payload.subject_id,
        payload.canonical_subject_id,
        None,
        standard_id=payload.standard_id,
        board_id=payload.board_id,
    )
    await validate_teacher_library_scope(
        db,
        current_user,
        institution_id,
        standard_id=payload.standard_id,
        division_id=payload.division_id,
        subject_id=subj_id,
        extra_scopes=scopes_dicts,
    )
    resolved_ay = payload.academic_year_id or await resolve_institution_academic_year_id(db, institution_id)
    is_demo_flag = data_env == "TRAINING"
    norm_kind = infer_resource_kind("", "", payload.resource_kind, payload.file_type)

    material = StudyMaterial(
        institution_id=institution_id,
        standard_id=payload.standard_id,
        subject_id=subj_id,
        canonical_subject_id=canon_id,
        board_id=payload.board_id,
        academic_year_id=resolved_ay,
        subject_mapping_id=sm_id,
        division_id=payload.division_id,
        uploaded_by_user_id=current_user.id,
        title=payload.title.strip(),
        description=payload.description.strip() if payload.description else None,
        file_type=payload.file_type.strip(),
        resource_kind=norm_kind,
        file_url=payload.file_url.strip(),
        file_size_bytes=payload.file_size_bytes,
        chapter_tag=payload.chapter_tag.strip() if payload.chapter_tag else None,
        exam_track=payload.exam_track.strip() if payload.exam_track else None,
        tags_json=json.dumps(payload.tags) if payload.tags else None,
        status=payload.status if payload.status in {"draft", "published", "archived"} else "published",
        allow_download=payload.allow_download,
        is_demo=is_demo_flag,
        data_environment="TRAINING" if is_demo_flag else "PRODUCTION",
    )
    try:
        db.add(material)
        await db.flush()
        if scopes_dicts:
            await sync_resource_scopes(db, institution_id, material.id, scopes_dicts)
        await db.commit()
    except IntegrityError:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unable to save study material due to an invalid academic reference or duplicate constraint.",
        )

    loaded = (
        await db.execute(
            select(StudyMaterial).options(selectinload(StudyMaterial.scopes)).where(StudyMaterial.id == material.id)
        )
    ).scalar_one()
    std_map, subj_map, canon_map, div_map, usr_map, _ = await _load_item_map_context(db, [loaded], current_user.id)
    return {
        "success": True,
        "item": _serialize_item(
            loaded,
            std_name=std_map.get(loaded.standard_id),
            subj_name=subj_map.get(loaded.subject_id),
            canon_name=canon_map.get(loaded.canonical_subject_id),
            div_name=div_map.get(loaded.division_id),
            uploader_name=usr_map.get(loaded.uploaded_by_user_id),
        ),
    }


@router.get("/items/{item_id}", response_model=Dict[str, Any])
async def get_library_item_detail(
    item_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission("library", "view")),
    institution_id: int = Depends(enforce_institution_access),
    data_env: str = Depends(get_data_environment),
):
    """Fetch single Digital Library resource detail with scopes, user progress, bookmarks, and notes."""
    sm = await _ensure_item_accessible(db, item_id, current_user, institution_id, data_env)
    std_map, subj_map, canon_map, div_map, usr_map, prog_map = await _load_item_map_context(db, [sm], current_user.id)

    bookmarks = (
        await db.execute(
            select(LibraryBookmark)
            .where(LibraryBookmark.material_id == sm.id, LibraryBookmark.user_id == current_user.id)
            .order_by(LibraryBookmark.page_number.asc().nulls_last(), LibraryBookmark.created_at.desc())
        )
    ).scalars().all()

    annotations = (
        await db.execute(
            select(LibraryAnnotation)
            .where(
                LibraryAnnotation.material_id == sm.id,
                or_(
                    LibraryAnnotation.user_id == current_user.id,
                    LibraryAnnotation.is_shared_with_class == True,
                ),
            )
            .order_by(LibraryAnnotation.page_number.asc().nulls_last(), LibraryAnnotation.created_at.desc())
        )
    ).scalars().all()

    return {
        "item": _serialize_item(
            sm,
            std_name=std_map.get(sm.standard_id),
            subj_name=subj_map.get(sm.subject_id),
            canon_name=canon_map.get(sm.canonical_subject_id),
            div_name=div_map.get(sm.division_id),
            uploader_name=usr_map.get(sm.uploaded_by_user_id),
            progress=prog_map.get(sm.id),
        ),
        "bookmarks": [
            {
                "id": b.id,
                "page_number": b.page_number,
                "timestamp_seconds": b.timestamp_seconds,
                "label": b.label,
                "created_at": b.created_at.isoformat(),
            }
            for b in bookmarks
        ],
        "annotations": [
            {
                "id": a.id,
                "user_id": a.user_id,
                "is_mine": a.user_id == current_user.id,
                "page_number": a.page_number,
                "timestamp_seconds": a.timestamp_seconds,
                "color": a.color,
                "note_text": a.note_text,
                "highlight_json": a.highlight_json,
                "is_shared_with_class": a.is_shared_with_class,
                "created_at": a.created_at.isoformat(),
            }
            for a in annotations
        ],
    }


@router.put("/items/{item_id}", response_model=Dict[str, Any])
async def update_library_item(
    item_id: int,
    payload: LibraryItemUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission("library", "curate")),
    institution_id: int = Depends(enforce_institution_access),
    data_env: str = Depends(get_data_environment),
):
    """Update metadata, status, or batch scope mappings on a Digital Library item."""
    sm = await _ensure_item_accessible(db, item_id, current_user, institution_id, data_env)
    scopes_dicts = [sc.model_dump() for sc in payload.scopes] if payload.scopes is not None else None
    await validate_library_foreign_keys(
        db,
        institution_id,
        standard_id=payload.standard_id,
        division_id=payload.division_id,
        board_id=payload.board_id,
        academic_year_id=payload.academic_year_id,
        scopes=scopes_dicts,
    )

    if payload.standard_id is not None:
        sm.standard_id = payload.standard_id
    if payload.division_id is not None:
        sm.division_id = payload.division_id
    if payload.board_id is not None:
        sm.board_id = payload.board_id
    if payload.academic_year_id is not None:
        sm.academic_year_id = payload.academic_year_id
    if payload.subject_id is not None or payload.canonical_subject_id is not None:
        subj_id, canon_id, sm_id = await resolve_subject_lineage(
            db,
            payload.subject_id,
            payload.canonical_subject_id,
            None,
            standard_id=sm.standard_id,
            board_id=sm.board_id,
        )
        sm.subject_id = subj_id
        sm.canonical_subject_id = canon_id
        sm.subject_mapping_id = sm_id

    await validate_teacher_library_scope(
        db,
        current_user,
        institution_id,
        standard_id=sm.standard_id,
        division_id=sm.division_id,
        subject_id=sm.subject_id,
        extra_scopes=scopes_dicts,
    )
    if payload.title is not None:
        sm.title = payload.title.strip()
    if payload.description is not None:
        sm.description = payload.description.strip() if payload.description else None
    if payload.file_type is not None:
        sm.file_type = payload.file_type.strip()
    if payload.resource_kind is not None:
        sm.resource_kind = infer_resource_kind(sm.mime_type or "", "", payload.resource_kind, sm.file_type)
    if payload.file_url is not None and not sm.storage_path:
        sm.file_url = payload.file_url.strip()
    if payload.chapter_tag is not None:
        sm.chapter_tag = payload.chapter_tag.strip() or None
    if payload.exam_track is not None:
        sm.exam_track = payload.exam_track.strip() or None
    if payload.tags is not None:
        sm.tags_json = json.dumps(payload.tags)
    if payload.status in {"draft", "published", "archived"}:
        sm.status = payload.status
    if payload.allow_download is not None:
        sm.allow_download = payload.allow_download
    if scopes_dicts is not None:
        await sync_resource_scopes(db, institution_id, sm.id, scopes_dicts)

    await db.commit()
    loaded = (
        await db.execute(
            select(StudyMaterial).options(selectinload(StudyMaterial.scopes)).where(StudyMaterial.id == sm.id)
        )
    ).scalar_one()
    std_map, subj_map, canon_map, div_map, usr_map, prog_map = await _load_item_map_context(db, [loaded], current_user.id)
    return {
        "success": True,
        "item": _serialize_item(
            loaded,
            std_name=std_map.get(loaded.standard_id),
            subj_name=subj_map.get(loaded.subject_id),
            canon_name=canon_map.get(loaded.canonical_subject_id),
            div_name=div_map.get(loaded.division_id),
            uploader_name=usr_map.get(loaded.uploaded_by_user_id),
            progress=prog_map.get(loaded.id),
        ),
    }


@router.put("/items/{item_id}/scopes", response_model=Dict[str, Any])
async def update_item_scopes(
    item_id: int,
    scopes: List[ScopeEntry],
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission("library", "manage_scopes")),
    institution_id: int = Depends(enforce_institution_access),
    data_env: str = Depends(get_data_environment),
):
    """Rule 011 multi-batch scope synchronization without duplicating files."""
    sm = await _ensure_item_accessible(db, item_id, current_user, institution_id, data_env)
    scopes_dicts = [sc.model_dump() for sc in scopes]
    await validate_library_foreign_keys(db, institution_id, scopes=scopes_dicts)
    await validate_teacher_library_scope(db, current_user, institution_id, extra_scopes=scopes_dicts)
    await sync_resource_scopes(db, institution_id, sm.id, scopes_dicts)
    await db.commit()
    return {"success": True, "material_id": sm.id, "scope_count": len(scopes_dicts)}


@router.delete("/items/{item_id}", response_model=Dict[str, Any])
async def delete_library_item(
    item_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission("library", "delete")),
    institution_id: int = Depends(enforce_institution_access),
    data_env: str = Depends(get_data_environment),
):
    """Delete library record and clean orphaned binary/thumbnail if no deduplicated reference remains."""
    sm = await _ensure_item_accessible(db, item_id, current_user, institution_id, data_env)
    sha = sm.sha256_checksum
    sp = sm.storage_path
    tp = sm.thumbnail_path
    title = sm.title
    await db.delete(sm)
    await db.commit()
    await cleanup_orphan_blob_if_unused(db, sha, sp, tp)
    return {"success": True, "id": item_id, "message": f"Deleted '{title}' cleanly."}


@router.get("/items/{item_id}/thumbnail")
async def get_library_item_thumbnail(
    item_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission("library", "view")),
    institution_id: int = Depends(enforce_institution_access),
    data_env: str = Depends(get_data_environment),
):
    """Serve generated WebP cover thumbnail for a library item."""
    sm = await _ensure_item_accessible(db, item_id, current_user, institution_id, data_env)
    if not sm.thumbnail_path:
        raise HTTPException(status_code=404, detail="Thumbnail not available.")
    abs_thumb = _safe_resolve_under_root(resolve_library_upload_root(), sm.thumbnail_path)
    if not abs_thumb or not abs_thumb.is_file():
        raise HTTPException(status_code=404, detail="Thumbnail file missing on disk.")
    return FileResponse(str(abs_thumb), media_type="image/webp")


@router.get("/items/{item_id}/stream")
async def stream_library_item(
    item_id: int,
    download: bool = Query(False),
    range_header: Optional[str] = Header(None, alias="Range"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission("library", "view")),
    institution_id: int = Depends(enforce_institution_access),
    data_env: str = Depends(get_data_environment),
):
    """Stream library resource with HTTP 206 Range support, download permission enforcement, and dynamic student PDF watermarking."""
    sm = await _ensure_item_accessible(db, item_id, current_user, institution_id, data_env)
    if not sm.storage_path:
        raise HTTPException(status_code=400, detail="Resource is an external link and has no local binary stream.")

    role = (getattr(current_user, "role", "") or "").strip().lower()
    if download and role == "student" and not sm.allow_download:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Offline download is disabled for this resource.")

    abs_path = _safe_resolve_under_root(resolve_library_upload_root(), sm.storage_path)
    if not abs_path or not abs_path.is_file():
        raise HTTPException(status_code=404, detail="Library file not found on storage volume.")

    policies = await get_library_policies(db, institution_id)
    watermark_token: Optional[str] = None
    filename = sm.original_filename or f"resource_{sm.id}.bin"
    disposition = "attachment" if download else "inline"
    mime_type = sm.mime_type or "application/octet-stream"

    # Log access (best-effort audit trail)
    if not range_header or range_header.startswith("bytes=0-"):
        watermark_token = uuid.uuid4().hex[:12].upper()
        db.add(
            LibraryAccessLog(
                institution_id=institution_id,
                material_id=sm.id,
                user_id=current_user.id,
                student_id=current_user.student_id,
                action="download" if download else "stream",
                watermark_token=watermark_token,
            )
        )
        await db.commit()

    # Dynamic per-student PDF watermark on explicit downloads when policy enabled
    if (
        download
        and role == "student"
        and policies.get("enable_pdf_watermark", True)
        and (mime_type == "application/pdf" or filename.lower().endswith(".pdf"))
    ):
        student_label = f"{current_user.full_name} (ID:{current_user.student_id or current_user.id})"
        wm_bytes = render_watermarked_pdf_bytes(abs_path, student_label, watermark_token or "STUDENT")
        if wm_bytes is not None:
            return Response(
                content=wm_bytes,
                media_type="application/pdf",
                headers={
                    "Content-Disposition": f'{disposition}; filename="{filename}"',
                    "X-Watermark-Token": watermark_token or "STUDENT",
                },
            )

    file_size = abs_path.stat().st_size
    byte_range = parse_byte_range(range_header, file_size)
    base_headers = {
        "Accept-Ranges": "bytes",
        "Content-Disposition": f'{disposition}; filename="{filename}"',
    }
    if sm.sha256_checksum:
        base_headers["ETag"] = f'"{sm.sha256_checksum}"'

    if byte_range is not None:
        start, end = byte_range
        content_length = (end - start) + 1
        headers = {
            **base_headers,
            "Content-Range": f"bytes {start}-{end}/{file_size}",
            "Content-Length": str(content_length),
        }
        return StreamingResponse(
            file_chunk_iterator(abs_path, start, end),
            status_code=status.HTTP_206_PARTIAL_CONTENT,
            media_type=mime_type,
            headers=headers,
        )

    headers = {**base_headers, "Content-Length": str(file_size)}
    return StreamingResponse(
        file_chunk_iterator(abs_path, 0, file_size - 1),
        status_code=status.HTTP_200_OK,
        media_type=mime_type,
        headers=headers,
    )


@router.post("/items/{item_id}/progress", response_model=Dict[str, Any])
async def upsert_reading_progress(
    item_id: int,
    payload: ProgressUpsert,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission("library", "view")),
    institution_id: int = Depends(enforce_institution_access),
    data_env: str = Depends(get_data_environment),
):
    """Persist learner reading page/timestamp resume state and calculate completion."""
    sm = await _ensure_item_accessible(db, item_id, current_user, institution_id, data_env)
    computed_pct = payload.completion_pct
    if sm.page_count and sm.page_count > 0 and payload.last_page >= 1:
        page_pct = min(100.0, (payload.last_page / sm.page_count) * 100.0)
        computed_pct = max(computed_pct, page_pct)

    completed_flag = bool(payload.is_completed) if payload.is_completed is not None else (computed_pct >= 90.0)

    existing = (
        await db.execute(
            select(LibraryReadingProgress).where(
                LibraryReadingProgress.material_id == sm.id,
                LibraryReadingProgress.user_id == current_user.id,
            )
        )
    ).scalar_one_or_none()

    if existing:
        existing.last_page = payload.last_page
        existing.last_position_seconds = payload.last_position_seconds
        existing.completion_pct = max(existing.completion_pct, computed_pct)
        existing.total_time_seconds += payload.delta_time_seconds
        existing.is_completed = existing.is_completed or completed_flag
        prog = existing
    else:
        prog = LibraryReadingProgress(
            institution_id=institution_id,
            material_id=sm.id,
            user_id=current_user.id,
            student_id=current_user.student_id,
            last_page=payload.last_page,
            last_position_seconds=payload.last_position_seconds,
            completion_pct=computed_pct,
            total_time_seconds=payload.delta_time_seconds,
            is_completed=completed_flag,
        )
        db.add(prog)

    await db.flush()

    # Phase 3 Bridge: Auto-mark pending reading_assignment Homework records submitted once reading reaches completion
    if prog.is_completed and current_user.student_id:
        pending_records = (
            await db.execute(
                select(StudentHomeworkRecord, HomeworkAssignment)
                .join(HomeworkAssignment, StudentHomeworkRecord.assignment_id == HomeworkAssignment.id)
                .where(
                    StudentHomeworkRecord.student_id == current_user.student_id,
                    StudentHomeworkRecord.institution_id == institution_id,
                    StudentHomeworkRecord.submission_status == "pending",
                    HomeworkAssignment.assignment_type == "reading_assignment",
                    HomeworkAssignment.status == "published",
                )
            )
        ).all()
        now_utc = datetime.now(timezone.utc)
        for rec, hw in pending_records:
            linked = False
            if hw.attachments:
                try:
                    att_list = json.loads(hw.attachments)
                    if isinstance(att_list, list):
                        linked = any(
                            isinstance(a, dict) and a.get("type") == "library_item" and int(a.get("library_item_id") or 0) == sm.id
                            for a in att_list
                        )
                except Exception:
                    linked = False
            if linked:
                rec.status = "submitted"
                rec.submission_status = "submitted"
                rec.submission_time = now_utc
                rec.submission_text = f"Completed Digital Library reading: {sm.title} ({round(prog.completion_pct, 1)}%)."

    await db.commit()
    await db.refresh(prog)
    return {
        "success": True,
        "progress": {
            "last_page": prog.last_page,
            "last_position_seconds": prog.last_position_seconds,
            "completion_pct": round(prog.completion_pct, 1),
            "total_time_seconds": prog.total_time_seconds,
            "is_completed": prog.is_completed,
        },
    }


@router.post("/items/{item_id}/bookmarks", status_code=status.HTTP_201_CREATED, response_model=Dict[str, Any])
async def create_bookmark(
    item_id: int,
    payload: BookmarkCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission("library", "view")),
    institution_id: int = Depends(enforce_institution_access),
    data_env: str = Depends(get_data_environment),
):
    sm = await _ensure_item_accessible(db, item_id, current_user, institution_id, data_env)
    bm = LibraryBookmark(
        institution_id=institution_id,
        material_id=sm.id,
        user_id=current_user.id,
        student_id=current_user.student_id,
        page_number=payload.page_number,
        timestamp_seconds=payload.timestamp_seconds,
        label=payload.label.strip(),
    )
    db.add(bm)
    await db.commit()
    await db.refresh(bm)
    return {"success": True, "bookmark": {"id": bm.id, "page_number": bm.page_number, "timestamp_seconds": bm.timestamp_seconds, "label": bm.label}}


@router.delete("/items/{item_id}/bookmarks/{bookmark_id}", response_model=Dict[str, Any])
async def delete_bookmark(
    item_id: int,
    bookmark_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission("library", "view")),
):
    bm = (
        await db.execute(
            select(LibraryBookmark).where(
                LibraryBookmark.id == bookmark_id,
                LibraryBookmark.material_id == item_id,
                LibraryBookmark.user_id == current_user.id,
            )
        )
    ).scalar_one_or_none()
    if not bm:
        raise HTTPException(status_code=404, detail="Bookmark not found.")
    await db.delete(bm)
    await db.commit()
    return {"success": True}


@router.post("/items/{item_id}/annotations", status_code=status.HTTP_201_CREATED, response_model=Dict[str, Any])
async def create_annotation(
    item_id: int,
    payload: AnnotationCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission("library", "view")),
    institution_id: int = Depends(enforce_institution_access),
    data_env: str = Depends(get_data_environment),
):
    sm = await _ensure_item_accessible(db, item_id, current_user, institution_id, data_env)
    policies = await get_library_policies(db, institution_id)
    role = (getattr(current_user, "role", "") or "").strip().lower()
    if role == "student" and not policies.get("enable_student_annotations", True):
        raise HTTPException(status_code=403, detail="Student annotations are disabled by institute policy.")
    share_flag = bool(payload.is_shared_with_class) and role in STAFF_MANAGE_ROLES
    ann = LibraryAnnotation(
        institution_id=institution_id,
        material_id=sm.id,
        user_id=current_user.id,
        student_id=current_user.student_id,
        page_number=payload.page_number,
        timestamp_seconds=payload.timestamp_seconds,
        color=payload.color.strip()[:20],
        note_text=payload.note_text.strip(),
        highlight_json=payload.highlight_json,
        is_shared_with_class=share_flag,
    )
    db.add(ann)
    await db.commit()
    await db.refresh(ann)
    return {
        "success": True,
        "annotation": {
            "id": ann.id,
            "is_mine": True,
            "page_number": ann.page_number,
            "timestamp_seconds": ann.timestamp_seconds,
            "color": ann.color,
            "note_text": ann.note_text,
            "is_shared_with_class": ann.is_shared_with_class,
            "created_at": ann.created_at.isoformat(),
        },
    }


@router.delete("/items/{item_id}/annotations/{annotation_id}", response_model=Dict[str, Any])
async def delete_annotation(
    item_id: int,
    annotation_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission("library", "view")),
):
    ann = (
        await db.execute(
            select(LibraryAnnotation).where(
                LibraryAnnotation.id == annotation_id,
                LibraryAnnotation.material_id == item_id,
                LibraryAnnotation.user_id == current_user.id,
            )
        )
    ).scalar_one_or_none()
    if not ann:
        raise HTTPException(status_code=404, detail="Annotation not found.")
    await db.delete(ann)
    await db.commit()
    return {"success": True}


@router.get("/collections", response_model=Dict[str, Any])
async def list_collections(
    standard_id: Optional[int] = Query(None),
    subject_id: Optional[int] = Query(None),
    collection_type: Optional[str] = Query(None),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission("library", "view")),
    institution_id: int = Depends(enforce_institution_access),
    data_env: str = Depends(get_data_environment),
):
    """List curated playlists, syllabus units, and PYQ test bundles."""
    stmt = (
        select(LibraryCollection)
        .options(selectinload(LibraryCollection.items).selectinload(LibraryCollectionItem.material))
        .where(LibraryCollection.institution_id == institution_id)
    )
    if data_env in ("PRODUCTION", "TRAINING"):
        stmt = stmt.where(LibraryCollection.is_demo == (data_env == "TRAINING"))
    role = (getattr(current_user, "role", "") or "").strip().lower()
    if role == "student":
        stmt = stmt.where(LibraryCollection.is_published == True)
    if standard_id:
        stmt = stmt.where(LibraryCollection.standard_id == standard_id)
    subj_cond = await build_subject_filter_condition(db, LibraryCollection, subject_id, None)
    if subj_cond is not None:
        stmt = stmt.where(subj_cond)
    if collection_type:
        stmt = stmt.where(LibraryCollection.collection_type == collection_type)
    stmt = stmt.order_by(LibraryCollection.sort_order.asc(), desc(LibraryCollection.created_at))
    cols = (await db.execute(stmt)).scalars().all()

    return {
        "collections": [
            {
                "id": c.id,
                "title": c.title,
                "description": c.description or "",
                "collection_type": c.collection_type,
                "standard_id": c.standard_id,
                "division_id": c.division_id,
                "subject_id": c.subject_id,
                "canonical_subject_id": c.canonical_subject_id,
                "exam_track": c.exam_track,
                "sort_order": c.sort_order,
                "is_published": c.is_published,
                "item_count": len(c.items or []),
                "items": [
                    {
                        "id": ci.id,
                        "material_id": ci.material_id,
                        "sequence_order": ci.sequence_order,
                        "is_required": ci.is_required,
                        "notes": ci.notes,
                        "title": ci.material.title if ci.material else "Untitled",
                        "resource_kind": ci.material.resource_kind if ci.material else "notes",
                        "file_url": f"/api/v1/library/items/{ci.material_id}/stream" if (ci.material and ci.material.storage_path) else (ci.material.file_url if ci.material else ""),
                    }
                    for ci in sorted(c.items or [], key=lambda x: x.sequence_order)
                ],
                "created_at": c.created_at.isoformat(),
            }
            for c in cols
        ]
    }


@router.post("/collections", status_code=status.HTTP_201_CREATED, response_model=Dict[str, Any])
async def create_collection(
    payload: CollectionCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission("library", "curate")),
    institution_id: int = Depends(enforce_institution_access),
    data_env: str = Depends(get_data_environment),
):
    await validate_library_foreign_keys(
        db,
        institution_id,
        standard_id=payload.standard_id,
        division_id=payload.division_id,
        academic_year_id=payload.academic_year_id,
    )
    subj_id, canon_id, _sm_id = await resolve_subject_lineage(
        db,
        payload.subject_id,
        payload.canonical_subject_id,
        None,
        standard_id=payload.standard_id,
    )
    await validate_teacher_library_scope(
        db,
        current_user,
        institution_id,
        standard_id=payload.standard_id,
        division_id=payload.division_id,
        subject_id=subj_id,
    )
    resolved_ay = payload.academic_year_id or await resolve_institution_academic_year_id(db, institution_id)
    is_demo_flag = data_env == "TRAINING"
    col = LibraryCollection(
        institution_id=institution_id,
        created_by_user_id=current_user.id,
        academic_year_id=resolved_ay,
        standard_id=payload.standard_id,
        division_id=payload.division_id,
        subject_id=subj_id,
        canonical_subject_id=canon_id,
        title=payload.title.strip(),
        description=payload.description.strip() if payload.description else None,
        collection_type=payload.collection_type.strip().lower(),
        exam_track=payload.exam_track.strip() if payload.exam_track else None,
        sort_order=payload.sort_order,
        is_published=payload.is_published,
        is_demo=is_demo_flag,
        data_environment="TRAINING" if is_demo_flag else "PRODUCTION",
    )
    try:
        db.add(col)
        await db.commit()
    except IntegrityError:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unable to create library collection due to an invalid academic reference.",
        )
    await db.refresh(col)
    return {"success": True, "id": col.id, "title": col.title}


@router.post("/collections/{collection_id}/items", status_code=status.HTTP_201_CREATED, response_model=Dict[str, Any])
async def add_item_to_collection(
    collection_id: int,
    payload: CollectionItemAssign,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission("library", "curate")),
    institution_id: int = Depends(enforce_institution_access),
):
    col = (
        await db.execute(
            select(LibraryCollection).where(
                LibraryCollection.id == collection_id,
                LibraryCollection.institution_id == institution_id,
            )
        )
    ).scalar_one_or_none()
    if not col:
        raise HTTPException(status_code=404, detail="Collection not found.")
    existing = (
        await db.execute(
            select(LibraryCollectionItem).where(
                LibraryCollectionItem.collection_id == collection_id,
                LibraryCollectionItem.material_id == payload.material_id,
            )
        )
    ).scalar_one_or_none()
    if existing:
        existing.sequence_order = payload.sequence_order
        existing.is_required = payload.is_required
        existing.notes = payload.notes
    else:
        db.add(
            LibraryCollectionItem(
                collection_id=collection_id,
                material_id=payload.material_id,
                sequence_order=payload.sequence_order,
                is_required=payload.is_required,
                notes=payload.notes,
            )
        )
    await db.commit()
    return {"success": True}


@router.delete("/collections/{collection_id}/items/{material_id}", response_model=Dict[str, Any])
async def remove_item_from_collection(
    collection_id: int,
    material_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission("library", "curate")),
    institution_id: int = Depends(enforce_institution_access),
):
    col = (
        await db.execute(
            select(LibraryCollection).where(
                LibraryCollection.id == collection_id,
                LibraryCollection.institution_id == institution_id,
            )
        )
    ).scalar_one_or_none()
    if not col:
        raise HTTPException(status_code=404, detail="Collection not found.")
    ci = (
        await db.execute(
            select(LibraryCollectionItem).where(
                LibraryCollectionItem.collection_id == collection_id,
                LibraryCollectionItem.material_id == material_id,
            )
        )
    ).scalar_one_or_none()
    if ci:
        await db.delete(ci)
        await db.commit()
    return {"success": True}


@router.get("/analytics/summary", response_model=Dict[str, Any])
async def get_library_analytics_summary(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission("library", "analytics")),
    institution_id: int = Depends(enforce_institution_access),
    data_env: str = Depends(get_data_environment),
):
    """Single-surface telemetry ribbon KPIs for the Digital Library Command Deck (Rule 014)."""
    is_demo_flag = data_env == "TRAINING"
    base_filter = [StudyMaterial.institution_id == institution_id, StudyMaterial.status != "archived"]
    if data_env in ("PRODUCTION", "TRAINING"):
        base_filter.append(StudyMaterial.is_demo == is_demo_flag)

    total_items = (await db.execute(select(func.count(StudyMaterial.id)).where(*base_filter))).scalar() or 0
    total_bytes = (await db.execute(select(func.coalesce(func.sum(StudyMaterial.file_size_bytes), 0)).where(*base_filter))).scalar() or 0
    total_collections = (
        await db.execute(
            select(func.count(LibraryCollection.id)).where(
                LibraryCollection.institution_id == institution_id,
                LibraryCollection.is_demo == is_demo_flag if data_env in ("PRODUCTION", "TRAINING") else True,
            )
        )
    ).scalar() or 0
    avg_completion = (
        await db.execute(
            select(func.coalesce(func.avg(LibraryReadingProgress.completion_pct), 0.0)).where(
                LibraryReadingProgress.institution_id == institution_id
            )
        )
    ).scalar() or 0.0

    kind_rows = (
        await db.execute(
            select(StudyMaterial.resource_kind, func.count(StudyMaterial.id)).where(*base_filter).group_by(StudyMaterial.resource_kind)
        )
    ).all()

    return {
        "total_items": total_items,
        "total_collections": total_collections,
        "storage_used_bytes": int(total_bytes),
        "avg_completion_pct": round(float(avg_completion), 1),
        "kind_breakdown": {k: int(v) for k, v in kind_rows},
    }


@router.get("/items/{item_id}/engagement", response_model=Dict[str, Any])
async def get_item_cohort_engagement(
    item_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission("library", "analytics")),
    institution_id: int = Depends(enforce_institution_access),
    data_env: str = Depends(get_data_environment),
):
    """Cohort engagement breakdown showing students who read vs unread students."""
    sm = await _ensure_item_accessible(db, item_id, current_user, institution_id, data_env)

    # Target students based on primary standard/division or scopes
    enr_stmt = (
        select(Student)
        .join(StudentEnrollment, StudentEnrollment.student_id == Student.id)
        .where(
            Student.institution_id == institution_id,
            Student.is_demo == sm.is_demo,
            Student.is_active == True,
            StudentEnrollment.status == "active",
        )
    )
    if sm.division_id:
        enr_stmt = enr_stmt.where(StudentEnrollment.division_id == sm.division_id)
    elif sm.standard_id:
        enr_stmt = enr_stmt.where(StudentEnrollment.standard_id == sm.standard_id)

    students = (await db.execute(enr_stmt.distinct())).scalars().all()
    prog_rows = (
        await db.execute(
            select(LibraryReadingProgress).where(
                LibraryReadingProgress.material_id == sm.id,
                LibraryReadingProgress.student_id.is_not(None),
            )
        )
    ).scalars().all()
    prog_by_student = {p.student_id: p for p in prog_rows}

    readers = []
    unread = []
    for st in students[:200]:
        p = prog_by_student.get(st.id)
        entry = {
            "student_id": st.id,
            "admission_number": st.admission_number,
            "name": f"{st.first_name} {st.last_name}".strip(),
        }
        if p:
            readers.append({**entry, "completion_pct": round(p.completion_pct, 1), "last_page": p.last_page, "is_completed": p.is_completed})
        else:
            unread.append(entry)

    return {
        "material_id": sm.id,
        "total_target_students": len(students),
        "opened_count": len(readers),
        "unread_count": len(unread),
        "read_rate_pct": round((len(readers) / len(students) * 100.0) if students else 0.0, 1),
        "readers": readers,
        "unread": unread,
    }


@router.get("/policies", response_model=Dict[str, Any])
async def fetch_library_policies(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission("library", "view")),
    institution_id: int = Depends(enforce_institution_access),
):
    """Fetch persisted institutional Digital Library storage & security policies."""
    return {"policies": await get_library_policies(db, institution_id)}


@router.put("/policies", response_model=Dict[str, Any])
async def save_library_policies(
    payload: PolicyUpdatePayload,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission("library", "policy")),
    institution_id: int = Depends(enforce_institution_access),
):
    """Persist institutional Digital Library storage & watermark policies in SSOT institution_settings."""
    updated = await update_library_policies(
        db, institution_id, current_user.id, payload.model_dump(exclude_none=True)
    )
    return {"success": True, "policies": updated}


@router.post("/items/{item_id}/assign-homework", status_code=status.HTTP_201_CREATED, response_model=Dict[str, Any])
async def assign_library_item_as_homework(
    item_id: int,
    payload: AssignReadingHomeworkPayload,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission("homework", "create")),
    institution_id: int = Depends(enforce_institution_access),
    data_env: str = Depends(get_data_environment),
):
    """1-click Teacher bridge spawning a 'reading_assignment' HomeworkAssignment linked to this Digital Library item."""
    sm = await _ensure_item_accessible(db, item_id, current_user, institution_id, data_env)
    await validate_library_foreign_keys(
        db,
        institution_id,
        standard_id=payload.standard_id,
        division_id=payload.division_id or sm.division_id,
    )
    subj_id, canon_id, _ = await resolve_subject_lineage(
        db,
        payload.subject_id if payload.subject_id is not None else sm.subject_id,
        sm.canonical_subject_id if payload.subject_id is None else None,
        sm.subject_mapping_id,
        standard_id=payload.standard_id,
        board_id=sm.board_id,
    )
    if not subj_id and canon_id:
        fallback_subj = (
            await db.execute(
                select(Subject.id)
                .where(
                    Subject.standard_id == payload.standard_id,
                    Subject.canonical_subject_id == canon_id,
                    Subject.is_active == True,
                )
                .limit(1)
            )
        ).scalar_one_or_none()
        if fallback_subj:
            subj_id = fallback_subj
    if not subj_id:
        raise HTTPException(
            status_code=400,
            detail="Reading Homework requires a standard-level Subject entry in Academics -> Subjects before assigning.",
        )

    resolved_ay = sm.academic_year_id or await resolve_institution_academic_year_id(db, institution_id)
    due = payload.due_date or (date.today() + timedelta(days=3))
    hw_payload = {
        "academic_year_id": resolved_ay,
        "standard_id": payload.standard_id,
        "subject_id": subj_id,
        "division_id": payload.division_id or sm.division_id,
        "teacher_user_id": current_user.id,
        "assignment_type": "reading_assignment",
        "title": (payload.title or f"Read: {sm.title}").strip(),
        "description": sm.description or f"Digital Library reading assignment for {sm.title}",
        "instructions": payload.instructions or "Open the attached Digital Library resource and complete reading through the final page.",
        "chapter": sm.chapter_tag,
        "due_date": due,
        "estimated_duration_minutes": payload.estimated_duration_minutes,
        "submission_method": "no_submission",
        "recipient_type": "batch" if (payload.division_id or sm.division_id) else "standard",
        "status": "published",
        "attachments": [
            {
                "type": "library_item",
                "library_item_id": sm.id,
                "title": sm.title,
                "url": f"/api/v1/library/items/{sm.id}/stream" if sm.storage_path else sm.file_url,
                "resource_kind": sm.resource_kind,
            }
        ],
    }
    assignment = await HomeworkService.create_assignment(
        db=db,
        institution_id=institution_id,
        actor_user_id=current_user.id,
        actor_user=current_user,
        payload=hw_payload,
    )
    return {
        "success": True,
        "assignment_id": assignment.id,
        "assignment_code": assignment.assignment_code,
        "title": assignment.title,
    }


@router.post("/from-eduboard/{board_id}", status_code=status.HTTP_201_CREATED, response_model=Dict[str, Any])
async def publish_eduboard_to_library(
    board_id: int,
    title: Optional[str] = Query(None),
    chapter_tag: Optional[str] = Query(None),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission("library", "upload")),
    institution_id: int = Depends(enforce_institution_access),
    data_env: str = Depends(get_data_environment),
):
    """2-way EduBoard bridge publishing a classroom EduBoard session or attachment directly into Digital Library."""
    board = (
        await db.execute(
            select(EduBoard).where(EduBoard.id == board_id, EduBoard.institution_id == institution_id)
        )
    ).scalar_one_or_none()
    if not board:
        raise HTTPException(status_code=404, detail="EduBoard not found.")

    att = (
        await db.execute(
            select(EduBoardAttachment)
            .where(EduBoardAttachment.edu_board_id == board.id)
            .order_by(desc(EduBoardAttachment.id))
            .limit(1)
        )
    ).scalar_one_or_none()

    is_demo_flag = bool(board.is_demo) or (data_env == "TRAINING")
    material = StudyMaterial(
        institution_id=institution_id,
        standard_id=board.standard_id,
        subject_id=board.subject_id,
        academic_year_id=board.academic_year_id,
        subject_mapping_id=board.subject_mapping_id,
        division_id=board.division_id,
        uploaded_by_user_id=current_user.id,
        title=(title or f"EduBoard Notes: {board.title}").strip(),
        description=board.topic or f"Published from EduBoard {board.board_code}",
        file_type="EduBoard",
        resource_kind="eduboard_recording",
        file_url=f"/eduboard?boardId={board.id}",
        file_size_bytes=att.file_size_bytes if att else 0,
        page_count=att.page_count if att else None,
        chapter_tag=chapter_tag or board.topic,
        status="published",
        is_demo=is_demo_flag,
        data_environment="TRAINING" if is_demo_flag else "PRODUCTION",
    )
    db.add(material)
    await db.commit()
    await db.refresh(material)
    return {"success": True, "material_id": material.id, "title": material.title}
