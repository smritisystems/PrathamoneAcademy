# /**
#  * @file        study_materials.py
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
#  * @created     2026-11-07
#  * @updated     2026-11-30
#  *
#  * @description Backward-compatible REST API router delegating to unified Digital Library / StudyMaterial SSOT master.
#  */

from typing import Optional, List, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_, or_, desc

from app.core.database import get_db
from app.core.deps import get_current_active_user, enforce_institution_access, get_data_environment
from app.models.user import User
from app.models.portal import StudyMaterial
from app.models.standard import Standard
from app.models.subject import CanonicalSubject, Subject, SubjectMapping
from app.models.division import Division
from app.services.library_service import (
    build_subject_filter_condition,
    cleanup_orphan_blob_if_unused,
    infer_resource_kind,
    resolve_subject_lineage,
    validate_library_foreign_keys,
)

router = APIRouter()

ALLOWED_MANAGE_ROLES = {"superadmin", "super_admin", "admin", "sysadmin", "principal", "coordinator", "teacher", "staff"}


class StudyMaterialCreate(BaseModel):
    standard_id: Optional[int] = None
    subject_id: Optional[int] = None
    canonical_subject_id: Optional[int] = None
    division_id: Optional[int] = None
    title: str = Field(..., min_length=2, max_length=200)
    description: Optional[str] = None
    file_type: str = Field(default="Notes", max_length=50)
    resource_kind: Optional[str] = Field(default=None, max_length=40)
    file_url: str = Field(..., min_length=1, max_length=500)
    file_size_bytes: int = Field(default=0, ge=0)
    chapter_tag: Optional[str] = None
    exam_track: Optional[str] = None


class StudyMaterialUpdate(BaseModel):
    standard_id: Optional[int] = None
    subject_id: Optional[int] = None
    canonical_subject_id: Optional[int] = None
    division_id: Optional[int] = None
    title: Optional[str] = Field(None, min_length=2, max_length=200)
    description: Optional[str] = None
    file_type: Optional[str] = None
    resource_kind: Optional[str] = None
    file_url: Optional[str] = None
    file_size_bytes: Optional[int] = None
    chapter_tag: Optional[str] = None
    exam_track: Optional[str] = None


@router.get("", response_model=Dict[str, Any])
async def list_study_materials(
    standard_id: Optional[int] = Query(None, description="Filter by Standard ID"),
    subject_id: Optional[int] = Query(None, description="Filter by Subject ID"),
    division_id: Optional[int] = Query(None, description="Filter by Division ID"),
    file_type: Optional[str] = Query(None, description="Filter by File Type"),
    search: Optional[str] = Query(None, description="Search by title or description"),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
    institution_id: int = Depends(enforce_institution_access),
    data_env: str = Depends(get_data_environment),
):
    """
    List all study materials for the active institution with joined standard, subject, and division metadata.
    """
    stmt = (
        select(
            StudyMaterial,
            Standard.name.label("standard_name"),
            func.coalesce(Subject.name, CanonicalSubject.name).label("subject_name"),
            Division.name.label("division_name"),
        )
        .outerjoin(Standard, StudyMaterial.standard_id == Standard.id)
        .outerjoin(Subject, StudyMaterial.subject_id == Subject.id)
        .outerjoin(CanonicalSubject, StudyMaterial.canonical_subject_id == CanonicalSubject.id)
        .outerjoin(Division, StudyMaterial.division_id == Division.id)
        .where(
            StudyMaterial.institution_id == institution_id,
            StudyMaterial.status != "archived",
        )
    )
    if data_env in ("PRODUCTION", "TRAINING"):
        stmt = stmt.where(StudyMaterial.is_demo == (data_env == "TRAINING"))

    if standard_id:
        stmt = stmt.where(StudyMaterial.standard_id == standard_id)
    subj_cond = await build_subject_filter_condition(db, StudyMaterial, subject_id, None)
    if subj_cond is not None:
        stmt = stmt.where(subj_cond)
    if division_id:
        stmt = stmt.where(StudyMaterial.division_id == division_id)
    if file_type and file_type != "All":
        stmt = stmt.where(StudyMaterial.file_type == file_type)
    if search:
        search_pattern = f"%{search.strip()}%"
        stmt = stmt.where(
            or_(
                StudyMaterial.title.ilike(search_pattern),
                StudyMaterial.description.ilike(search_pattern),
                StudyMaterial.chapter_tag.ilike(search_pattern),
            )
        )

    # Count total
    count_stmt = select(func.count()).select_from(stmt.subquery())
    total_count = (await db.execute(count_stmt)).scalar() or 0

    # Paginate and order by newest first
    stmt = stmt.order_by(desc(StudyMaterial.created_at)).offset(skip).limit(limit)
    rows = (await db.execute(stmt)).all()

    items = []
    for sm, std_name, subj_name, div_name in rows:
        has_binary = bool(sm.storage_path)
        items.append({
            "id": sm.id,
            "institution_id": sm.institution_id,
            "standard_id": sm.standard_id,
            "standard_name": std_name,
            "subject_id": sm.subject_id,
            "subject_name": subj_name,
            "division_id": sm.division_id,
            "division_name": div_name,
            "title": sm.title,
            "description": sm.description or "",
            "file_type": sm.file_type,
            "resource_kind": sm.resource_kind,
            "file_url": f"/api/v1/library/items/{sm.id}/stream" if has_binary else sm.file_url,
            "stream_url": f"/api/v1/library/items/{sm.id}/stream" if has_binary else sm.file_url,
            "thumbnail_url": f"/api/v1/library/items/{sm.id}/thumbnail" if sm.thumbnail_path else None,
            "page_count": sm.page_count,
            "chapter_tag": sm.chapter_tag,
            "exam_track": sm.exam_track,
            "file_size_bytes": sm.file_size_bytes,
            "created_at": sm.created_at.isoformat() if sm.created_at else None,
        })

    return {
        "items": items,
        "total": total_count,
        "skip": skip,
        "limit": limit,
    }


@router.get("/stats", response_model=Dict[str, Any])
async def get_study_materials_stats(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
    institution_id: int = Depends(enforce_institution_access),
    data_env: str = Depends(get_data_environment),
):
    """
    Get summary metrics for study materials in the active institution.
    """
    base_cond = [StudyMaterial.institution_id == institution_id, StudyMaterial.status != "archived"]
    if data_env in ("PRODUCTION", "TRAINING"):
        base_cond.append(StudyMaterial.is_demo == (data_env == "TRAINING"))

    total_stmt = select(func.count(StudyMaterial.id)).where(*base_cond)
    total_materials = (await db.execute(total_stmt)).scalar() or 0

    stds_stmt = select(func.count(func.distinct(StudyMaterial.standard_id))).where(*base_cond)
    standards_covered = (await db.execute(stds_stmt)).scalar() or 0

    subjs_stmt = select(func.count(func.distinct(StudyMaterial.subject_id))).where(*base_cond)
    subjects_covered = (await db.execute(subjs_stmt)).scalar() or 0

    types_stmt = (
        select(StudyMaterial.file_type, func.count(StudyMaterial.id))
        .where(*base_cond)
        .group_by(StudyMaterial.file_type)
    )
    type_counts = dict((await db.execute(types_stmt)).all())

    return {
        "total_materials": total_materials,
        "standards_covered": standards_covered,
        "subjects_covered": subjects_covered,
        "question_banks": type_counts.get("Question Bank", 0),
        "formula_sheets": type_counts.get("Formula Sheet", 0),
        "notes": type_counts.get("Notes", 0),
        "assignments": type_counts.get("Assignment", 0),
        "revision": type_counts.get("Revision", 0),
        "type_breakdown": type_counts,
    }


@router.post("", status_code=status.HTTP_201_CREATED, response_model=Dict[str, Any])
async def create_study_material(
    payload: StudyMaterialCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
    institution_id: int = Depends(enforce_institution_access),
    data_env: str = Depends(get_data_environment),
):
    """
    Register a new study material or handbook. Requires authorized staff role.
    """
    if current_user.role not in ALLOWED_MANAGE_ROLES:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to upload or manage study materials.",
        )

    await validate_library_foreign_keys(
        db,
        institution_id,
        standard_id=payload.standard_id,
        division_id=payload.division_id,
    )
    std = await db.get(Standard, payload.standard_id) if payload.standard_id else None
    subj_id, canon_id, sm_id = await resolve_subject_lineage(
        db,
        payload.subject_id,
        payload.canonical_subject_id,
        None,
        standard_id=payload.standard_id,
    )
    subj_name = None
    if subj_id:
        s_row = await db.get(Subject, subj_id)
        subj_name = s_row.name if s_row else None
    elif canon_id:
        c_row = await db.get(CanonicalSubject, canon_id)
        subj_name = c_row.name if c_row else None

    is_demo_flag = data_env == "TRAINING"

    material = StudyMaterial(
        institution_id=institution_id,
        standard_id=payload.standard_id,
        subject_id=subj_id,
        canonical_subject_id=canon_id,
        subject_mapping_id=sm_id,
        division_id=payload.division_id,
        uploaded_by_user_id=current_user.id,
        title=payload.title.strip(),
        description=payload.description.strip() if payload.description else None,
        file_type=payload.file_type.strip(),
        resource_kind=infer_resource_kind("", "", payload.resource_kind, payload.file_type),
        file_url=payload.file_url.strip(),
        file_size_bytes=payload.file_size_bytes,
        chapter_tag=payload.chapter_tag.strip() if payload.chapter_tag else None,
        exam_track=payload.exam_track.strip() if payload.exam_track else None,
        status="published",
        is_demo=is_demo_flag,
        data_environment="TRAINING" if is_demo_flag else "PRODUCTION",
    )
    try:
        db.add(material)
        await db.commit()
    except IntegrityError:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unable to save study material due to an invalid academic reference.",
        )
    await db.refresh(material)

    return {
        "success": True,
        "message": f"Study material '{material.title}' uploaded successfully.",
        "id": material.id,
        "title": material.title,
        "standard_name": std.name if std else None,
        "subject_name": subj_name,
    }


@router.put("/{material_id}", response_model=Dict[str, Any])
async def update_study_material(
    material_id: int,
    payload: StudyMaterialUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
    institution_id: int = Depends(enforce_institution_access),
):
    """
    Update study material attributes. Requires authorized staff role.
    """
    if current_user.role not in ALLOWED_MANAGE_ROLES:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to edit study materials.",
        )

    stmt = select(StudyMaterial).where(and_(StudyMaterial.id == material_id, StudyMaterial.institution_id == institution_id))
    material = (await db.execute(stmt)).scalar_one_or_none()
    if not material:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Study material not found.")

    await validate_library_foreign_keys(
        db,
        institution_id,
        standard_id=payload.standard_id,
        division_id=payload.division_id,
    )
    if payload.standard_id is not None:
        material.standard_id = payload.standard_id
    if payload.subject_id is not None or payload.canonical_subject_id is not None:
        subj_id, canon_id, sm_id = await resolve_subject_lineage(
            db,
            payload.subject_id,
            payload.canonical_subject_id,
            None,
            standard_id=material.standard_id,
        )
        material.subject_id = subj_id
        material.canonical_subject_id = canon_id
        material.subject_mapping_id = sm_id
    if payload.division_id is not None:
        material.division_id = payload.division_id
    if payload.title is not None:
        material.title = payload.title.strip()
    if payload.description is not None:
        material.description = payload.description.strip() if payload.description else None
    if payload.file_type is not None:
        material.file_type = payload.file_type.strip()
    if payload.resource_kind is not None:
        material.resource_kind = infer_resource_kind("", "", payload.resource_kind, material.file_type)
    if payload.file_url is not None:
        material.file_url = payload.file_url.strip()
    if payload.file_size_bytes is not None:
        material.file_size_bytes = payload.file_size_bytes
    if payload.chapter_tag is not None:
        material.chapter_tag = payload.chapter_tag.strip() or None
    if payload.exam_track is not None:
        material.exam_track = payload.exam_track.strip() or None

    await db.commit()
    await db.refresh(material)

    return {
        "success": True,
        "message": f"Study material '{material.title}' updated successfully.",
        "id": material.id,
        "title": material.title,
    }


@router.delete("/{material_id}", response_model=Dict[str, Any])
async def delete_study_material(
    material_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
    institution_id: int = Depends(enforce_institution_access),
):
    """
    Delete a study material document and clean orphaned binary if unreferenced.
    """
    if current_user.role not in {"superadmin", "super_admin", "admin", "sysadmin", "principal"}:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only institute administrators can delete study materials.",
        )

    stmt = select(StudyMaterial).where(and_(StudyMaterial.id == material_id, StudyMaterial.institution_id == institution_id))
    material = (await db.execute(stmt)).scalar_one_or_none()
    if not material:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Study material not found.")

    deleted_title = material.title
    sha = material.sha256_checksum
    sp = material.storage_path
    tp = material.thumbnail_path
    await db.delete(material)
    await db.commit()
    await cleanup_orphan_blob_if_unused(db, sha, sp, tp)

    return {
        "success": True,
        "message": f"Study material '{deleted_title}' deleted successfully.",
        "id": material_id,
    }
