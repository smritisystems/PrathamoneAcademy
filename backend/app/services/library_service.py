# /**
#  * @file        library_service.py
#  * @project     PrathamOne Academy Coaching Institute Management System
#  * @module      backend.app.services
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
#  * @description Domain service for unified Digital Library binary storage (PRATHAM_DATA_ROOT), SHA-256 deduplication, PyMuPDF indexing/thumbnails/watermarking, HTTP 206 streaming, multi-batch scope resolution, and policy management.
#  */

import hashlib
import io
import json
import mimetypes
import os
import re
import shutil
import tempfile
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, AsyncGenerator, Dict, Iterable, List, Optional, Tuple

from fastapi import HTTPException, UploadFile, status
from sqlalchemy import and_, desc, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.academic_year import AcademicYear
from app.models.board import Board
from app.models.division import Division
from app.models.enrollment import StudentEnrollment
from app.models.library import (
    LibraryAccessLog,
    LibraryCollection,
    LibraryCollectionItem,
    LibraryReadingProgress,
    LibraryResourceScope,
)
from app.models.portal import StudyMaterial
from app.models.settings import InstitutionSetting, SettingAuditLog
from app.models.standard import Standard
from app.models.student import Student
from app.models.subject import CanonicalSubject, Subject, SubjectMapping
from app.models.user import User
from app.services.homework_service import HomeworkService
from app.services.housekeeping_service import _resolve_runtime_data_root

DEFAULT_LIBRARY_POLICIES: Dict[str, Any] = {
    "max_upload_mb": 50,
    "allow_offline_download": True,
    "enable_pdf_watermark": True,
    "enable_student_annotations": True,
    "allowed_mime_types": (
        "application/pdf,video/mp4,video/webm,audio/mpeg,audio/mp4,"
        "image/png,image/jpeg,"
        "application/vnd.openxmlformats-officedocument.presentationml.presentation,"
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    ),
}

ALLOWED_RESOURCE_KINDS = {
    "ebook",
    "notes",
    "pyq",
    "video",
    "audio",
    "slides",
    "eduboard_recording",
    "syllabus",
}

ALLOWED_SAFE_EXTENSIONS = {
    ".pdf",
    ".mp4",
    ".webm",
    ".mkv",
    ".mp3",
    ".m4a",
    ".wav",
    ".ogg",
    ".png",
    ".jpg",
    ".jpeg",
    ".webp",
    ".ppt",
    ".pptx",
    ".doc",
    ".docx",
    ".xls",
    ".xlsx",
    ".txt",
}

MAX_SEARCH_TEXT_CHARS = 250_000
MAX_PDF_INDEX_PAGES = 150


def resolve_library_upload_root() -> Path:
    """Resolve upgrade-safe writable storage root under PRATHAM_DATA_ROOT/uploads/library."""
    env_override = os.getenv("LIBRARY_UPLOAD_ROOT", "").strip()
    if env_override:
        candidate = Path(env_override)
        try:
            candidate.mkdir(parents=True, exist_ok=True)
            if os.access(candidate, os.W_OK):
                return candidate
        except OSError:
            pass

    data_root = _resolve_runtime_data_root()
    candidates = [
        data_root / "uploads" / "library",
        Path(tempfile.gettempdir()) / "prathamone_uploads" / "library",
    ]
    for root in candidates:
        try:
            root.mkdir(parents=True, exist_ok=True)
            if os.access(root, os.W_OK):
                return root
        except OSError:
            continue
    return candidates[0]


def _safe_resolve_under_root(root: Path, rel_path: str) -> Optional[Path]:
    """Resolve relative library path safely inside root, rejecting path traversal."""
    if not rel_path:
        return None
    normalized = rel_path.replace("\\", "/").lstrip("/")
    target = (root / normalized).resolve()
    root_resolved = root.resolve()
    try:
        target.relative_to(root_resolved)
    except ValueError:
        return None
    return target


def infer_mime_and_ext(filename: Optional[str], content_type: Optional[str]) -> Tuple[str, str]:
    """Infer normalized extension and MIME type cleanly."""
    clean_name = (filename or "resource.bin").strip()
    ext = Path(clean_name).suffix.lower()
    if ext not in ALLOWED_SAFE_EXTENSIONS:
        guessed_ext = mimetypes.guess_extension(content_type or "") or ""
        ext = guessed_ext.lower() if guessed_ext.lower() in ALLOWED_SAFE_EXTENSIONS else ".bin"
    mime = (content_type or "").split(";")[0].strip().lower()
    if not mime or mime == "application/octet-stream":
        guessed_mime, _ = mimetypes.guess_type(f"file{ext}")
        mime = guessed_mime or "application/octet-stream"
    return mime, ext


def infer_resource_kind(mime_type: str, ext: str, requested_kind: Optional[str] = None, file_type: Optional[str] = None) -> str:
    """Normalize resource_kind against canonical vocabulary."""
    req = (requested_kind or "").strip().lower()
    if req in ALLOWED_RESOURCE_KINDS:
        return req
    ft = (file_type or "").strip().lower()
    if "question" in ft or "pyq" in ft:
        return "pyq"
    if "video" in ft or mime_type.startswith("video/") or ext in {".mp4", ".webm", ".mkv"}:
        return "video"
    if "audio" in ft or mime_type.startswith("audio/") or ext in {".mp3", ".m4a", ".wav", ".ogg"}:
        return "audio"
    if "slide" in ft or ext in {".ppt", ".pptx"}:
        return "slides"
    if "syllabus" in ft:
        return "syllabus"
    if "book" in ft or "ebook" in ft:
        return "ebook"
    return "notes"


def _parse_policy_value(raw: Optional[str], data_type: str, fallback: Any) -> Any:
    if raw is None:
        return fallback
    if data_type == "boolean":
        return str(raw).strip().lower() in {"true", "1", "yes", "on"}
    if data_type == "integer":
        try:
            return int(float(raw))
        except ValueError:
            return fallback
    return raw


async def get_library_policies(db: AsyncSession, institution_id: int) -> Dict[str, Any]:
    """Fetch persisted Digital Library storage and security policies for institution_id."""
    stmt = select(InstitutionSetting).where(
        InstitutionSetting.institution_id == institution_id,
        InstitutionSetting.category == "library",
    )
    rows = (await db.execute(stmt)).scalars().all()
    result = dict(DEFAULT_LIBRARY_POLICIES)
    for row in rows:
        if row.key in result:
            result[row.key] = _parse_policy_value(row.value, row.data_type, result[row.key])
    return result


async def update_library_policies(
    db: AsyncSession,
    institution_id: int,
    actor_user_id: int,
    updates: Dict[str, Any],
) -> Dict[str, Any]:
    """Persist Digital Library policies in institution_settings with audit trail."""
    current = await get_library_policies(db, institution_id)
    for key, val in updates.items():
        if key not in DEFAULT_LIBRARY_POLICIES or val is None:
            continue
        if key == "max_upload_mb":
            coerced = max(1, min(500, int(val)))
            data_type = "integer"
            val_str = str(coerced)
        elif key in {"allow_offline_download", "enable_pdf_watermark", "enable_student_annotations"}:
            coerced = bool(val)
            data_type = "boolean"
            val_str = "true" if coerced else "false"
        else:
            coerced = str(val).strip()
            data_type = "string"
            val_str = coerced

        existing = (
            await db.execute(
                select(InstitutionSetting).where(
                    InstitutionSetting.institution_id == institution_id,
                    InstitutionSetting.key == key,
                )
            )
        ).scalar_one_or_none()
        old_val = existing.value if existing else str(current.get(key))
        if existing:
            existing.category = "library"
            existing.value = val_str
            existing.data_type = data_type
            existing.updated_by_id = actor_user_id
        else:
            db.add(
                InstitutionSetting(
                    institution_id=institution_id,
                    category="library",
                    key=key,
                    value=val_str,
                    data_type=data_type,
                    scope="institute",
                    description=f"Digital Library policy: {key}",
                    updated_by_id=actor_user_id,
                )
            )
        db.add(
            SettingAuditLog(
                institution_id=institution_id,
                setting_key=key,
                category="library",
                previous_value=old_val,
                new_value=val_str,
                changed_by_id=actor_user_id,
                reason="Updated via Digital Library Storage Policies",
            )
        )
    await db.commit()
    return await get_library_policies(db, institution_id)


def _extract_pdf_metadata_and_thumb(pdf_path: Path, thumb_path: Path) -> Tuple[Optional[int], Optional[str], Optional[str]]:
    """Use PyMuPDF (fitz) + Pillow to extract page count, normalized plain text, and page-1 WebP thumbnail."""
    try:
        import fitz  # PyMuPDF
    except Exception:
        return None, None, None

    page_count: Optional[int] = None
    search_text: Optional[str] = None
    saved_thumb: Optional[str] = None

    try:
        with fitz.open(str(pdf_path)) as doc:
            page_count = len(doc)
            chunks: List[str] = []
            char_total = 0
            for idx in range(min(page_count, MAX_PDF_INDEX_PAGES)):
                txt = (doc[idx].get_text("text") or "").strip()
                if txt:
                    normalized = re.sub(r"\s+", " ", txt)
                    chunks.append(normalized)
                    char_total += len(normalized)
                    if char_total >= MAX_SEARCH_TEXT_CHARS:
                        break
            if chunks:
                search_text = " ".join(chunks)[:MAX_SEARCH_TEXT_CHARS]

            if page_count > 0 and not thumb_path.is_file():
                try:
                    from PIL import Image

                    thumb_path.parent.mkdir(parents=True, exist_ok=True)
                    pix = doc[0].get_pixmap(matrix=fitz.Matrix(1.1, 1.1), alpha=False)
                    img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
                    img.thumbnail((360, 480))
                    img.save(str(thumb_path), format="WEBP", quality=80)
                    saved_thumb = thumb_path.name
                except Exception:
                    saved_thumb = None
            elif thumb_path.is_file():
                saved_thumb = thumb_path.name
    except Exception:
        return page_count, search_text, saved_thumb

    return page_count, search_text, saved_thumb


async def save_uploaded_binary(
    upload: UploadFile,
    max_upload_mb: int,
) -> Dict[str, Any]:
    """Stream upload cleanly into content-addressed PRATHAM_DATA_ROOT/uploads/library/sha256 storage."""
    mime_type, ext = infer_mime_and_ext(upload.filename, upload.content_type)
    if ext == ".bin" and Path(upload.filename or "").suffix.lower() not in ALLOWED_SAFE_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported file format '{Path(upload.filename or '').suffix}'.",
        )

    root = resolve_library_upload_root()
    tmp_dir = root / "_tmp"
    tmp_dir.mkdir(parents=True, exist_ok=True)
    tmp_path = tmp_dir / f"{uuid.uuid4().hex}{ext}"

    hasher = hashlib.sha256()
    size_bytes = 0
    max_bytes = max(1, int(max_upload_mb)) * 1024 * 1024

    try:
        with open(tmp_path, "wb") as fp:
            while True:
                chunk = await upload.read(1024 * 1024)
                if not chunk:
                    break
                size_bytes += len(chunk)
                if size_bytes > max_bytes:
                    raise HTTPException(
                        status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                        detail=f"File exceeds configured maximum upload size of {max_upload_mb} MB.",
                    )
                hasher.update(chunk)
                fp.write(chunk)
    except HTTPException:
        if tmp_path.exists():
            tmp_path.unlink(missing_ok=True)
        raise
    except Exception as exc:
        if tmp_path.exists():
            tmp_path.unlink(missing_ok=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to persist uploaded file: {exc}",
        )

    if size_bytes == 0:
        tmp_path.unlink(missing_ok=True)
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded file is empty.",
        )

    sha256_hex = hasher.hexdigest()
    rel_blob = f"sha256/{sha256_hex[:2]}/{sha256_hex[2:4]}/{sha256_hex}{ext}"
    final_path = root / rel_blob
    final_path.parent.mkdir(parents=True, exist_ok=True)

    # Deduplicate on disk cleanly (Rule 011)
    if final_path.is_file():
        tmp_path.unlink(missing_ok=True)
    else:
        shutil.move(str(tmp_path), str(final_path))

    rel_thumb: Optional[str] = None
    page_count: Optional[int] = None
    search_text: Optional[str] = None
    if mime_type == "application/pdf" or ext == ".pdf":
        thumb_rel = f"thumbs/{sha256_hex}.webp"
        thumb_abs = root / thumb_rel
        page_count, search_text, saved_thumb_name = _extract_pdf_metadata_and_thumb(final_path, thumb_abs)
        if saved_thumb_name:
            rel_thumb = thumb_rel

    return {
        "sha256_checksum": sha256_hex,
        "storage_path": rel_blob,
        "thumbnail_path": rel_thumb,
        "mime_type": mime_type,
        "original_filename": os.path.basename(upload.filename or f"resource{ext}"),
        "file_size_bytes": size_bytes,
        "page_count": page_count,
        "search_text": search_text,
    }


async def cleanup_orphan_blob_if_unused(db: AsyncSession, sha256_checksum: Optional[str], storage_path: Optional[str], thumbnail_path: Optional[str]) -> None:
    """Delete physical blob & thumbnail only when no remaining study_materials rows reference the SHA-256."""
    if not sha256_checksum:
        return
    remaining = (
        await db.execute(
            select(func.count(StudyMaterial.id)).where(StudyMaterial.sha256_checksum == sha256_checksum)
        )
    ).scalar() or 0
    if remaining > 0:
        return
    root = resolve_library_upload_root()
    for rel in (storage_path, thumbnail_path):
        if rel:
            abs_p = _safe_resolve_under_root(root, rel)
            if abs_p and abs_p.is_file():
                try:
                    abs_p.unlink(missing_ok=True)
                except OSError:
                    pass


async def validate_teacher_library_scope(
    db: AsyncSession,
    current_user: User,
    institution_id: int,
    standard_id: Optional[int] = None,
    division_id: Optional[int] = None,
    subject_id: Optional[int] = None,
    extra_scopes: Optional[List[Dict[str, Any]]] = None,
) -> None:
    """Delegate teacher assignment boundary checks to existing HomeworkService SSOT validator."""
    role = (getattr(current_user, "role", "") or "").strip().lower()
    if role != "teacher":
        return
    try:
        if standard_id or division_id or subject_id:
            await HomeworkService.validate_teacher_scope(
                db=db,
                user=current_user,
                institution_id=institution_id,
                standard_id=standard_id,
                division_id=division_id,
                subject_id=subject_id,
            )
        for sc in extra_scopes or []:
            await HomeworkService.validate_teacher_scope(
                db=db,
                user=current_user,
                institution_id=institution_id,
                standard_id=sc.get("standard_id"),
                division_id=sc.get("division_id"),
            )
    except PermissionError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc))


async def _lookup_subject_mapping(
    db: AsyncSession,
    canon_id: int,
    standard_id: Optional[int] = None,
    board_id: Optional[int] = None,
) -> Optional[SubjectMapping]:
    """Select the best matching SubjectMapping for a canonical subject, preferring standard & board context."""
    if standard_id is not None and board_id is not None:
        sm = (
            await db.execute(
                select(SubjectMapping)
                .where(
                    SubjectMapping.canonical_subject_id == canon_id,
                    SubjectMapping.standard_id == standard_id,
                    SubjectMapping.board_id == board_id,
                    SubjectMapping.is_active == True,
                )
                .order_by(SubjectMapping.id.asc())
                .limit(1)
            )
        ).scalar_one_or_none()
        if sm:
            return sm

    if standard_id is not None:
        sm = (
            await db.execute(
                select(SubjectMapping)
                .where(
                    SubjectMapping.canonical_subject_id == canon_id,
                    SubjectMapping.standard_id == standard_id,
                    SubjectMapping.is_active == True,
                )
                .order_by(SubjectMapping.id.asc())
                .limit(1)
            )
        ).scalar_one_or_none()
        if sm:
            return sm

    sm = (
        await db.execute(
            select(SubjectMapping)
            .where(
                SubjectMapping.canonical_subject_id == canon_id,
                SubjectMapping.is_active == True,
            )
            .order_by(SubjectMapping.id.asc())
            .limit(1)
        )
    ).scalar_one_or_none()
    if sm:
        return sm

    return (
        await db.execute(
            select(SubjectMapping)
            .where(SubjectMapping.canonical_subject_id == canon_id)
            .order_by(SubjectMapping.id.asc())
            .limit(1)
        )
    ).scalar_one_or_none()


async def _verified_legacy_subject(db: AsyncSession, subject_id: Optional[int]) -> Optional[Subject]:
    """Return legacy Subject ORM row only if it exists in the subjects table."""
    if not subject_id:
        return None
    return (await db.execute(select(Subject).where(Subject.id == subject_id))).scalar_one_or_none()


async def resolve_subject_lineage(
    db: AsyncSession,
    subject_id: Optional[int],
    canonical_subject_id: Optional[int],
    subject_mapping_id: Optional[int],
    standard_id: Optional[int] = None,
    board_id: Optional[int] = None,
) -> Tuple[Optional[int], Optional[int], Optional[int]]:
    """
    Auto-link subject_id, canonical_subject_id, and subject_mapping_id safely.
    Never returns an unverified subject_id that is absent from `subjects` (prevents FK 500s when
    callers supply a CanonicalSubject.id from consolidated `/api/v1/subjects/` in `subject_id`).
    """
    resolved_subj_id: Optional[int] = None
    resolved_canon_id: Optional[int] = canonical_subject_id
    resolved_sm_id: Optional[int] = subject_mapping_id

    if resolved_sm_id is not None:
        sm_direct = (
            await db.execute(select(SubjectMapping).where(SubjectMapping.id == resolved_sm_id))
        ).scalar_one_or_none()
        if not sm_direct:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Subject mapping ID {resolved_sm_id} not found.",
            )
        if resolved_canon_id is None:
            resolved_canon_id = sm_direct.canonical_subject_id
        leg = await _verified_legacy_subject(db, sm_direct.legacy_subject_id)
        if leg:
            resolved_subj_id = leg.id

    if resolved_canon_id is not None:
        canon = (
            await db.execute(select(CanonicalSubject).where(CanonicalSubject.id == resolved_canon_id))
        ).scalar_one_or_none()
        if not canon:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Canonical subject ID {resolved_canon_id} not found.",
            )
        if resolved_sm_id is None:
            sm = await _lookup_subject_mapping(db, resolved_canon_id, standard_id=standard_id, board_id=board_id)
            if sm:
                resolved_sm_id = sm.id
                if resolved_subj_id is None:
                    leg = await _verified_legacy_subject(db, sm.legacy_subject_id)
                    if leg:
                        resolved_subj_id = leg.id
        if resolved_subj_id is None and subject_id:
            # Accept explicit legacy subject_id only if it exists AND actually matches this canonical subject
            subj = await _verified_legacy_subject(db, subject_id)
            if subj and (
                subj.canonical_subject_id == resolved_canon_id
                or (
                    subj.canonical_subject_id is None
                    and (standard_id is None or subj.standard_id == standard_id)
                    and subj.name.strip().lower() == canon.name.strip().lower()
                )
            ):
                resolved_subj_id = subj.id
        return resolved_subj_id, resolved_canon_id, resolved_sm_id

    if subject_id is not None:
        subj = await _verified_legacy_subject(db, subject_id)
        if subj:
            resolved_subj_id = subj.id
            resolved_canon_id = getattr(subj, "canonical_subject_id", None)
            if resolved_sm_id is None:
                sm = (
                    await db.execute(
                        select(SubjectMapping)
                        .where(SubjectMapping.legacy_subject_id == subj.id)
                        .order_by(SubjectMapping.id.asc())
                        .limit(1)
                    )
                ).scalar_one_or_none()
                if not sm and resolved_canon_id is not None:
                    sm = await _lookup_subject_mapping(db, resolved_canon_id, standard_id=standard_id, board_id=board_id)
                if sm:
                    resolved_sm_id = sm.id
                    if resolved_canon_id is None:
                        resolved_canon_id = sm.canonical_subject_id
            return resolved_subj_id, resolved_canon_id, resolved_sm_id

        # Consolidated `/api/v1/subjects/` passes canonical_subjects.id as `id` when no legacy row exists.
        canon = (
            await db.execute(select(CanonicalSubject).where(CanonicalSubject.id == subject_id))
        ).scalar_one_or_none()
        if canon:
            resolved_canon_id = canon.id
            if resolved_sm_id is None:
                sm = await _lookup_subject_mapping(db, canon.id, standard_id=standard_id, board_id=board_id)
                if sm:
                    resolved_sm_id = sm.id
                    leg = await _verified_legacy_subject(db, sm.legacy_subject_id)
                    if leg:
                        resolved_subj_id = leg.id
            return resolved_subj_id, resolved_canon_id, resolved_sm_id

        sm_fallback = (
            await db.execute(select(SubjectMapping).where(SubjectMapping.id == subject_id))
        ).scalar_one_or_none()
        if sm_fallback:
            resolved_sm_id = sm_fallback.id
            resolved_canon_id = sm_fallback.canonical_subject_id
            leg = await _verified_legacy_subject(db, sm_fallback.legacy_subject_id)
            if leg:
                resolved_subj_id = leg.id
            return resolved_subj_id, resolved_canon_id, resolved_sm_id

        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Selected subject ID {subject_id} was not found.",
        )

    return resolved_subj_id, resolved_canon_id, resolved_sm_id


async def validate_library_foreign_keys(
    db: AsyncSession,
    institution_id: int,
    standard_id: Optional[int] = None,
    division_id: Optional[int] = None,
    board_id: Optional[int] = None,
    academic_year_id: Optional[int] = None,
    scopes: Optional[List[Dict[str, Any]]] = None,
) -> None:
    """Validate referenced academic foreign keys cleanly before persisting blobs or DB rows."""
    if standard_id is not None:
        std = (
            await db.execute(
                select(Standard.id).where(Standard.id == standard_id, Standard.institution_id == institution_id)
            )
        ).scalar_one_or_none()
        if not std:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Selected standard not found in active institution.",
            )

    if division_id is not None:
        div = (
            await db.execute(
                select(Division.id)
                .join(Standard, Division.standard_id == Standard.id)
                .where(Division.id == division_id, Standard.institution_id == institution_id)
            )
        ).scalar_one_or_none()
        if not div:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Selected division/batch not found in active institution.",
            )

    if board_id is not None:
        brd = (
            await db.execute(
                select(Board.id).where(Board.id == board_id, Board.institution_id == institution_id)
            )
        ).scalar_one_or_none()
        if not brd:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Selected board not found in active institution.",
            )

    if academic_year_id is not None:
        ay = (
            await db.execute(
                select(AcademicYear.id).where(
                    AcademicYear.id == academic_year_id,
                    AcademicYear.institution_id == institution_id,
                )
            )
        ).scalar_one_or_none()
        if not ay:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Selected academic year not found in active institution.",
            )

    for sc in scopes or []:
        sc_std = sc.get("standard_id")
        if sc_std is not None:
            ok = (
                await db.execute(
                    select(Standard.id).where(Standard.id == sc_std, Standard.institution_id == institution_id)
                )
            ).scalar_one_or_none()
            if not ok:
                raise HTTPException(status_code=400, detail=f"Invalid scope standard_id {sc_std}.")
        sc_div = sc.get("division_id")
        if sc_div is not None:
            ok = (
                await db.execute(
                    select(Division.id)
                    .join(Standard, Division.standard_id == Standard.id)
                    .where(Division.id == sc_div, Standard.institution_id == institution_id)
                )
            ).scalar_one_or_none()
            if not ok:
                raise HTTPException(status_code=400, detail=f"Invalid scope division_id {sc_div}.")
        sc_brd = sc.get("board_id")
        if sc_brd is not None:
            ok = (
                await db.execute(
                    select(Board.id).where(Board.id == sc_brd, Board.institution_id == institution_id)
                )
            ).scalar_one_or_none()
            if not ok:
                raise HTTPException(status_code=400, detail=f"Invalid scope board_id {sc_brd}.")
        sc_ay = sc.get("academic_year_id")
        if sc_ay is not None:
            ok = (
                await db.execute(
                    select(AcademicYear.id).where(
                        AcademicYear.id == sc_ay, AcademicYear.institution_id == institution_id
                    )
                )
            ).scalar_one_or_none()
            if not ok:
                raise HTTPException(status_code=400, detail=f"Invalid scope academic_year_id {sc_ay}.")
        sc_sm = sc.get("subject_mapping_id")
        if sc_sm is not None:
            ok = (
                await db.execute(select(SubjectMapping.id).where(SubjectMapping.id == sc_sm))
            ).scalar_one_or_none()
            if not ok:
                raise HTTPException(status_code=400, detail=f"Invalid scope subject_mapping_id {sc_sm}.")


async def build_subject_filter_condition(
    db: AsyncSession,
    model: Any,
    subject_id: Optional[int] = None,
    canonical_subject_id: Optional[int] = None,
) -> Any:
    """Build SQLAlchemy filter expression matching both legacy Subject rows and CanonicalSubject lineage."""
    if canonical_subject_id is not None:
        legacy_ids = set(
            (
                await db.execute(
                    select(Subject.id).where(Subject.canonical_subject_id == canonical_subject_id)
                )
            )
            .scalars()
            .all()
        )
        legacy_ids.update(
            x
            for x in (
                await db.execute(
                    select(SubjectMapping.legacy_subject_id).where(
                        SubjectMapping.canonical_subject_id == canonical_subject_id,
                        SubjectMapping.legacy_subject_id.is_not(None),
                    )
                )
            )
            .scalars()
            .all()
            if x is not None
        )
        clauses = [model.canonical_subject_id == canonical_subject_id]
        if legacy_ids:
            clauses.append(model.subject_id.in_(legacy_ids))
        if subject_id is not None and subject_id != canonical_subject_id:
            clauses.append(model.subject_id == subject_id)
        return or_(*clauses)

    if subject_id is not None:
        subj = await _verified_legacy_subject(db, subject_id)
        if subj:
            if subj.canonical_subject_id is not None:
                return or_(
                    model.subject_id == subject_id,
                    model.canonical_subject_id == subj.canonical_subject_id,
                )
            return model.subject_id == subject_id

        canon = (
            await db.execute(select(CanonicalSubject.id).where(CanonicalSubject.id == subject_id))
        ).scalar_one_or_none()
        if canon:
            legacy_ids = set(
                (
                    await db.execute(
                        select(Subject.id).where(Subject.canonical_subject_id == canon)
                    )
                )
                .scalars()
                .all()
            )
            clauses = [model.canonical_subject_id == canon, model.subject_id == subject_id]
            if legacy_ids:
                clauses.append(model.subject_id.in_(legacy_ids))
            return or_(*clauses)
        return model.subject_id == subject_id

    return None


async def sync_resource_scopes(
    db: AsyncSession,
    institution_id: int,
    material_id: int,
    scopes: Optional[List[Dict[str, Any]]],
) -> None:
    """Replace LibraryResourceScope rows cleanly when explicit multi-batch scopes are submitted."""
    if scopes is None:
        return
    existing = (
        await db.execute(
            select(LibraryResourceScope).where(LibraryResourceScope.material_id == material_id)
        )
    ).scalars().all()
    for row in existing:
        await db.delete(row)

    seen = set()
    for sc in scopes:
        key = (
            sc.get("academic_year_id"),
            sc.get("board_id"),
            sc.get("standard_id"),
            sc.get("division_id"),
            sc.get("subject_mapping_id"),
        )
        if not any(key) or key in seen:
            continue
        seen.add(key)
        db.add(
            LibraryResourceScope(
                institution_id=institution_id,
                material_id=material_id,
                academic_year_id=sc.get("academic_year_id"),
                board_id=sc.get("board_id"),
                standard_id=sc.get("standard_id"),
                division_id=sc.get("division_id"),
                subject_mapping_id=sc.get("subject_mapping_id"),
            )
        )


def parse_byte_range(range_header: Optional[str], file_size: int) -> Optional[Tuple[int, int]]:
    """Parse HTTP Range: bytes=start-end header cleanly; returns None when absent or invalid."""
    if not range_header or file_size <= 0:
        return None
    m = re.match(r"bytes=(\d*)-(\d*)", range_header.strip())
    if not m:
        return None
    start_s, end_s = m.group(1), m.group(2)
    if not start_s and not end_s:
        return None
    if start_s and not end_s:
        start = int(start_s)
        end = file_size - 1
    elif not start_s and end_s:
        suffix_len = int(end_s)
        start = max(0, file_size - suffix_len)
        end = file_size - 1
    else:
        start = int(start_s)
        end = min(int(end_s), file_size - 1)
    if start < 0 or start > end or start >= file_size:
        raise HTTPException(
            status_code=status.HTTP_416_REQUESTED_RANGE_NOT_SATISFIABLE,
            detail="Requested byte range not satisfiable.",
            headers={"Content-Range": f"bytes */{file_size}"},
        )
    return start, end


async def file_chunk_iterator(path: Path, start: int, end: int, chunk_size: int = 256 * 1024) -> AsyncGenerator[bytes, None]:
    """Stream requested byte window cleanly from disk without loading entire media into RAM."""
    remaining = (end - start) + 1
    with open(path, "rb") as fp:
        fp.seek(start)
        while remaining > 0:
            to_read = min(chunk_size, remaining)
            data = fp.read(to_read)
            if not data:
                break
            remaining -= len(data)
            yield data


def render_watermarked_pdf_bytes(
    source_path: Path,
    student_label: str,
    watermark_token: str,
) -> Optional[bytes]:
    """Stamp per-student attribution watermark dynamically onto PDF pages via PyMuPDF."""
    try:
        import fitz

        stamp_text = f"PrathamOne EduOS  |  {student_label}  |  ID:{watermark_token}"
        with fitz.open(str(source_path)) as doc:
            for page in doc:
                rect = page.rect
                footer_rect = fitz.Rect(24, max(0, rect.height - 22), rect.width - 24, rect.height - 4)
                page.insert_textbox(
                    footer_rect,
                    stamp_text,
                    fontsize=7.5,
                    color=(0.35, 0.42, 0.55),
                    align=fitz.TEXT_ALIGN_CENTER,
                    overlay=True,
                )
            return doc.tobytes(deflate=True)
    except Exception:
        return None


async def build_student_accessible_materials_query(
    db: AsyncSession,
    student: Student,
    subject_id: Optional[int] = None,
    canonical_subject_id: Optional[int] = None,
    resource_kind: Optional[str] = None,
    search: Optional[str] = None,
):
    """Build strictly tenant-, demo-, and enrollment-scoped query for Student Portal & /library."""
    enr_rows = (
        await db.execute(
            select(
                StudentEnrollment.standard_id,
                StudentEnrollment.division_id,
                StudentEnrollment.academic_year_id,
            ).where(
                StudentEnrollment.student_id == student.id,
                StudentEnrollment.status == "active",
            )
        )
    ).all()
    std_ids = [r[0] for r in enr_rows if r[0] is not None]
    div_ids = [r[1] for r in enr_rows if r[1] is not None]

    # Direct match on primary standard/division OR mapped via LibraryResourceScope (Rule 011)
    if std_ids and div_ids:
        direct_cond = and_(
            StudyMaterial.standard_id.in_(std_ids),
            or_(StudyMaterial.division_id.is_(None), StudyMaterial.division_id.in_(div_ids)),
        )
    elif std_ids:
        direct_cond = and_(
            StudyMaterial.standard_id.in_(std_ids),
            StudyMaterial.division_id.is_(None),
        )
    else:
        # Un-enrolled student only sees institution-wide open library resources (standard_id IS NULL)
        direct_cond = StudyMaterial.standard_id.is_(None)

    scope_std_filter = (
        or_(LibraryResourceScope.standard_id.is_(None), LibraryResourceScope.standard_id.in_(std_ids))
        if std_ids
        else LibraryResourceScope.standard_id.is_(None)
    )
    scope_div_filter = (
        or_(LibraryResourceScope.division_id.is_(None), LibraryResourceScope.division_id.in_(div_ids))
        if div_ids
        else LibraryResourceScope.division_id.is_(None)
    )

    scope_subq = (
        select(LibraryResourceScope.id)
        .where(
            LibraryResourceScope.material_id == StudyMaterial.id,
            LibraryResourceScope.institution_id == student.institution_id,
            scope_std_filter,
            scope_div_filter,
        )
    )

    stmt = (
        select(StudyMaterial)
        .where(
            StudyMaterial.institution_id == student.institution_id,
            StudyMaterial.is_demo == student.is_demo,
            StudyMaterial.status == "published",
            or_(direct_cond, scope_subq.exists()),
        )
    )
    subj_cond = await build_subject_filter_condition(db, StudyMaterial, subject_id, canonical_subject_id)
    if subj_cond is not None:
        stmt = stmt.where(subj_cond)
    if resource_kind and resource_kind != "all":
        stmt = stmt.where(StudyMaterial.resource_kind == resource_kind.strip().lower())
    if search and search.strip():
        pat = f"%{search.strip()}%"
        stmt = stmt.where(
            or_(
                StudyMaterial.title.ilike(pat),
                StudyMaterial.description.ilike(pat),
                StudyMaterial.chapter_tag.ilike(pat),
                StudyMaterial.exam_track.ilike(pat),
                StudyMaterial.search_text.ilike(pat),
            )
        )
    return stmt.order_by(desc(StudyMaterial.created_at))
