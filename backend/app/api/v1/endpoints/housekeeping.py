# /**
#  * @file        housekeeping.py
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
#  * @created     2026-11-11
#  * @updated     2026-11-29
#  *
#  * @description Protected REST API endpoints for the Housekeeping Module: DB backups, verification, retention pruning, sandbox restore drills, guarded production restore, vacuum maintenance, and backup schedules.
#  */

import logging
from typing import List, Optional
from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.deps import check_institution_access, is_sysadmin, require_role, require_sysadmin
from app.models.user import User
from app.services.financial_governance_service import FinancialFilter, FinancialGovernanceService
from app.services.edu_backup_crypto import EduBackupUnlockError, EduBackupVersionConflictError
from app.services.housekeeping_service import HousekeepingService, read_history_events
from app.services.system_integrity_service import SystemIntegrityService, VALID_REPAIR_MODES

logger = logging.getLogger(__name__)
router = APIRouter(tags=["housekeeping"])

MAX_BACKUP_UPLOAD_BYTES = 500 * 1024 * 1024  # 500 MB hard upload cap
HOUSEKEEPING_AUTHORIZED_ROLES = ("sysadmin", "superadmin", "super_admin", "admin")


async def _require_housekeeping_access(
    current_user: User = Depends(require_role(*HOUSEKEEPING_AUTHORIZED_ROLES)),
) -> User:
    """Full database backup, restore, download, maintenance, and archival controls for Admin & SysAdmin."""
    return current_user


async def _require_housekeeping_view_or_backup_access(
    current_user: User = Depends(require_role(*HOUSEKEEPING_AUTHORIZED_ROLES)),
) -> User:
    """Cluster database backups, vacuum, and maintenance for Admin & SysAdmin."""
    return current_user


def _resolve_housekeeping_inst_id(institution_id: Optional[int], current_user: User) -> int:
    if institution_id is not None:
        check_institution_access(institution_id, current_user)
        return institution_id
    return current_user.institution_id or 1


class CreateBackupRequest(BaseModel):
    label: str = Field(default="manual", max_length=40)
    backup_format: str = Field(default="edu")  # edu | edu_sql | custom | plain_sql
    notes: Optional[str] = Field(default=None, max_length=500)
    mirror_dir: Optional[str] = None


class VerifyBackupRequest(BaseModel):
    source: str = Field(default="backups")


class PruneBackupsRequest(BaseModel):
    retain_daily: int = Field(default=7, ge=1, le=90)
    retain_weekly: int = Field(default=4, ge=0, le=52)
    retain_monthly: int = Field(default=6, ge=0, le=36)


class RestoreDrillRequest(BaseModel):
    filename: str
    source: str = Field(default="backups")


class RestoreExecuteRequest(BaseModel):
    filename: str
    source: str = Field(default="backups")
    confirmation_phrase: str
    reason: str = Field(min_length=10, max_length=500)


class VacuumRequest(BaseModel):
    tables: Optional[List[str]] = None


class PolicyUpdateRequest(BaseModel):
    backup_frequency: Optional[str] = None
    backup_time: Optional[str] = None
    backup_format: Optional[str] = None
    backup_destination: Optional[str] = None
    offsite_mirror_path: Optional[str] = None
    retain_daily: Optional[int] = Field(default=None, ge=1, le=90)
    retain_weekly: Optional[int] = Field(default=None, ge=0, le=52)
    retain_monthly: Optional[int] = Field(default=None, ge=0, le=36)
    auto_vacuum_enabled: Optional[bool] = None
    log_retention_days: Optional[int] = Field(default=None, ge=7, le=3650)
    alert_enabled: Optional[bool] = None
    alert_email: Optional[str] = None
    alert_max_backup_age_hours: Optional[int] = Field(default=None, ge=1, le=720)
    alert_min_free_disk_percent: Optional[int] = Field(default=None, ge=1, le=80)
    dead_tuple_alert_threshold: Optional[int] = Field(default=None, ge=100, le=10000000)
    archive_before_purge: Optional[bool] = None
    reason: str = Field(default="Housekeeping policy updated")


class LogCleanupExecuteRequest(BaseModel):
    retention_days: Optional[int] = Field(default=None, ge=7, le=3650)
    categories: Optional[List[str]] = None
    confirm: bool = False


class AlertNotifyRequest(BaseModel):
    recipient_email: Optional[str] = None


class DestinationInput(BaseModel):
    id: Optional[str] = None
    name: str = Field(min_length=1, max_length=100)
    type: str = Field(default="local_path", pattern="^(local_path|network_share|gdrive_sync|s3_compatible)$")
    path: Optional[str] = None
    endpoint_url: Optional[str] = None
    bucket_name: Optional[str] = None
    region: Optional[str] = "auto"
    access_key_id: Optional[str] = None
    secret_access_key: Optional[str] = None
    is_enabled: bool = True
    retention_days: int = Field(default=30, ge=1, le=365)


class DestinationTestRequest(BaseModel):
    type: str = Field(default="local_path", pattern="^(local_path|network_share|gdrive_sync|s3_compatible)$")
    path: Optional[str] = None
    endpoint_url: Optional[str] = None
    bucket_name: Optional[str] = None
    region: Optional[str] = "auto"
    access_key_id: Optional[str] = None
    secret_access_key: Optional[str] = None


class BackupDispatchRequest(BaseModel):
    filename: Optional[str] = None
    source: str = Field(default="backups")


@router.get("/overview")
async def get_housekeeping_overview(
    institution_id: Optional[int] = Query(default=None),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(_require_housekeeping_view_or_backup_access),
):
    inst_id = _resolve_housekeeping_inst_id(institution_id, current_user)
    return await HousekeepingService.get_overview_telemetry(db, inst_id)


@router.get("/backups")
async def list_database_backups(
    refresh: bool = Query(default=False),
    _current_user: User = Depends(_require_housekeeping_view_or_backup_access),
):
    try:
        return {"backups": HousekeepingService.list_backups(force_refresh=refresh)}
    except Exception as e:
        logger.exception("Failed to list database backups: %s", e)
        return {"backups": [], "error": str(e)}


@router.post("/backups", status_code=status.HTTP_201_CREATED)
async def create_database_backup(
    payload: CreateBackupRequest,
    institution_id: Optional[int] = Query(default=None),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(_require_housekeeping_view_or_backup_access),
):
    if payload.backup_format not in ("edu", "edu_v3"):
        raise HTTPException(
            status_code=400,
            detail="Only encrypted .edu v3 backups ('edu') are supported; raw .dump, .sql, and unencrypted .zip exports are prohibited.",
        )
    inst_id = _resolve_housekeeping_inst_id(institution_id, current_user)
    try:
        policy = await HousekeepingService.get_housekeeping_policy(db, inst_id)
        has_mirror_override = is_sysadmin(current_user) or (getattr(current_user, "role", "") or "").lower() == "admin"
        mirror = (
            payload.mirror_dir
            if has_mirror_override and payload.mirror_dir is not None
            else policy.get("offsite_mirror_path")
        )
        return await HousekeepingService.create_backup(
            db=db,
            user=current_user,
            label=payload.label,
            backup_format=payload.backup_format,
            notes=payload.notes,
            mirror_dir=mirror or None,
            institution_id=inst_id,
        )
    except RuntimeError as e:
        logger.error("Runtime error creating database backup: %s", e)
        raise HTTPException(status_code=503, detail=str(e))
    except ValueError as e:
        logger.error("Validation error creating database backup: %s", e)
        raise HTTPException(status_code=400, detail=str(e))
    except HTTPException:
        raise
    except Exception as e:
        logger.exception("Unexpected error creating database backup: %s", e)
        raise HTTPException(status_code=500, detail=f"Database backup failed: {str(e)}")


@router.post("/backups/{filename}/verify")
async def verify_database_backup(
    filename: str,
    source: str = Query(default="backups"),
    current_user: User = Depends(_require_housekeeping_access),
):
    try:
        return await HousekeepingService.verify_backup(filename, source=source, user=current_user)
    except RuntimeError as e:
        raise HTTPException(status_code=503, detail=str(e))
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/backups/{filename}/download")
async def download_database_backup(
    filename: str,
    source: str = Query(default="backups"),
    _current_user: User = Depends(_require_housekeeping_access),
):
    try:
        file_path = HousekeepingService.resolve_safe_path(filename, source)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="Backup file not found")
    return FileResponse(
        path=str(file_path),
        filename=file_path.name,
        media_type="application/octet-stream",
    )


@router.post("/backups/upload", status_code=status.HTTP_201_CREATED)
async def upload_database_backup(
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(_require_housekeeping_access),
):
    chunks = []
    total_size = 0
    while True:
        chunk = await file.read(1024 * 1024)
        if not chunk:
            break
        total_size += len(chunk)
        if total_size > MAX_BACKUP_UPLOAD_BYTES:
            raise HTTPException(
                status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                detail="Uploaded backup exceeds maximum allowed size of 500 MB",
            )
        chunks.append(chunk)
    raw = b"".join(chunks)
    try:
        return await HousekeepingService.save_uploaded_backup(file.filename or "upload.edu", raw, user=current_user, db=db)
    except RuntimeError as e:
        raise HTTPException(status_code=503, detail=str(e))
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/backups/prune")
async def prune_database_backups(
    payload: PruneBackupsRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(_require_housekeeping_access),
):
    return await HousekeepingService.prune_backups(
        db=db,
        user=current_user,
        retain_daily=payload.retain_daily,
        retain_weekly=payload.retain_weekly,
        retain_monthly=payload.retain_monthly,
    )


@router.post("/restore/drill")
async def run_sandbox_restore_drill(
    payload: RestoreDrillRequest,
    current_user: User = Depends(_require_housekeeping_access),
):
    try:
        return await HousekeepingService.run_restore_drill(payload.filename, payload.source, user=current_user)
    except RuntimeError as e:
        raise HTTPException(status_code=503, detail=str(e))
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/restore")
async def execute_live_database_restore(
    payload: RestoreExecuteRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(_require_housekeeping_access),
):
    try:
        return await HousekeepingService.restore_backup(
            db=db,
            filename=payload.filename,
            source=payload.source,
            user=current_user,
            confirmation_phrase=payload.confirmation_phrase,
            reason=payload.reason,
        )
    except EduBackupVersionConflictError as e:
        raise HTTPException(status_code=409, detail=str(e))
    except EduBackupUnlockError as e:
        raise HTTPException(status_code=403, detail=str(e))
    except RuntimeError as e:
        raise HTTPException(status_code=503, detail=str(e))
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/maintenance/vacuum")
async def run_database_vacuum(
    payload: VacuumRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(_require_housekeeping_access),
):
    try:
        inst_id = _resolve_housekeeping_inst_id(None, current_user)
        return await HousekeepingService.run_vacuum_analyze(
            db, user=current_user, tables=payload.tables, institution_id=inst_id
        )
    except RuntimeError as e:
        raise HTTPException(status_code=503, detail=str(e))
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/maintenance/reconcile")
async def run_housekeeping_reconciliation(
    institution_id: Optional[int] = Query(default=None),
    is_demo: Optional[bool] = Query(default=False),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(_require_housekeeping_access),
):
    inst_id = _resolve_housekeeping_inst_id(institution_id, current_user)
    return await FinancialGovernanceService.reconcile_financial_ledgers(
        db,
        FinancialFilter(institution_id=inst_id, is_demo=is_demo),
    )


@router.get("/policy")
async def get_housekeeping_policy(
    institution_id: Optional[int] = Query(default=None),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(_require_housekeeping_view_or_backup_access),
):
    inst_id = _resolve_housekeeping_inst_id(institution_id, current_user)
    return await HousekeepingService.get_housekeeping_policy(db, inst_id)


@router.put("/policy")
async def update_housekeeping_policy(
    payload: PolicyUpdateRequest,
    institution_id: Optional[int] = Query(default=None),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(_require_housekeeping_access),
):
    inst_id = _resolve_housekeeping_inst_id(institution_id, current_user)
    updates = payload.model_dump(exclude_unset=True)
    if updates.get("offsite_mirror_path"):
        try:
            HousekeepingService.validate_mirror_dir(updates["offsite_mirror_path"])
        except ValueError as e:
            raise HTTPException(status_code=400, detail=str(e))
    reason = updates.pop("reason", "Housekeeping policy updated")
    return await HousekeepingService.update_housekeeping_policy(
        db=db,
        user=current_user,
        institution_id=inst_id,
        updates=updates,
        reason=reason,
    )


@router.get("/history")
async def get_housekeeping_history(
    limit: int = Query(default=50, ge=1, le=200),
    _current_user: User = Depends(_require_housekeeping_view_or_backup_access),
):
    return {"events": read_history_events(limit=limit)}


@router.get("/storage")
async def get_housekeeping_storage(
    _current_user: User = Depends(_require_housekeeping_view_or_backup_access),
):
    return HousekeepingService.get_storage_telemetry()


@router.post("/storage/clean-orphans")
async def clean_orphan_storage_files(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(_require_housekeeping_access),
):
    return await HousekeepingService.clean_orphan_files(db, user=current_user)


@router.get("/cleanup/preview")
async def preview_housekeeping_log_cleanup(
    retention_days: Optional[int] = Query(default=None, ge=7, le=3650),
    categories: Optional[List[str]] = Query(default=None),
    institution_id: Optional[int] = Query(default=None),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(_require_housekeeping_view_or_backup_access),
):
    inst_id = _resolve_housekeeping_inst_id(institution_id, current_user)
    try:
        return await HousekeepingService.preview_log_cleanup(
            db, institution_id=inst_id, retention_days=retention_days, categories=categories
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/cleanup/execute")
async def execute_housekeeping_log_cleanup(
    payload: LogCleanupExecuteRequest,
    institution_id: Optional[int] = Query(default=None),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(_require_housekeeping_access),
):
    inst_id = _resolve_housekeeping_inst_id(institution_id, current_user)
    try:
        return await HousekeepingService.execute_log_cleanup(
            db,
            user=current_user,
            institution_id=inst_id,
            retention_days=payload.retention_days,
            categories=payload.categories,
            confirm=payload.confirm,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/cleanup/archives/{filename}/download")
async def download_log_archive(
    filename: str,
    _current_user: User = Depends(_require_housekeeping_access),
):
    try:
        path = HousekeepingService.resolve_safe_log_archive_path(filename)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    if not path.exists():
        raise HTTPException(status_code=404, detail="Log archive not found")
    return FileResponse(path=str(path), filename=path.name, media_type="application/gzip")


@router.get("/alerts")
async def get_housekeeping_alerts(
    institution_id: Optional[int] = Query(default=None),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(_require_housekeeping_view_or_backup_access),
):
    inst_id = _resolve_housekeeping_inst_id(institution_id, current_user)
    return await HousekeepingService.evaluate_health_alerts(db, institution_id=inst_id)


@router.post("/alerts/notify")
async def dispatch_housekeeping_alert_email(
    payload: AlertNotifyRequest,
    institution_id: Optional[int] = Query(default=None),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(_require_housekeeping_access),
):
    inst_id = _resolve_housekeeping_inst_id(institution_id, current_user)
    try:
        return await HousekeepingService.dispatch_health_alert_notification(
            db, user=current_user, institution_id=inst_id, recipient_email=payload.recipient_email
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/destinations")
async def get_backup_destinations(
    institution_id: Optional[int] = Query(default=None),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(_require_housekeeping_view_or_backup_access),
):
    inst_id = _resolve_housekeeping_inst_id(institution_id, current_user)
    destinations = await HousekeepingService.get_backup_destinations(db, institution_id=inst_id, redact_secrets=True)
    return {"destinations": destinations}


@router.post("/destinations")
async def save_backup_destination(
    payload: DestinationInput,
    institution_id: Optional[int] = Query(default=None),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(_require_housekeeping_access),
):
    inst_id = _resolve_housekeeping_inst_id(institution_id, current_user)
    try:
        saved = await HousekeepingService.save_backup_destination(
            db=db,
            user=current_user,
            institution_id=inst_id,
            dest_data=payload.dict(),
        )
        return {"destination": saved, "message": "Destination saved successfully."}
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.delete("/destinations/{dest_id}")
async def delete_backup_destination(
    dest_id: str,
    institution_id: Optional[int] = Query(default=None),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(_require_housekeeping_access),
):
    inst_id = _resolve_housekeeping_inst_id(institution_id, current_user)
    success = await HousekeepingService.delete_backup_destination(
        db=db,
        user=current_user,
        institution_id=inst_id,
        dest_id=dest_id,
    )
    if not success:
        raise HTTPException(status_code=404, detail="Destination not found.")
    return {"success": True, "message": "Destination deleted successfully."}


@router.post("/destinations/test")
async def test_backup_destination(
    payload: DestinationTestRequest,
    _current_user: User = Depends(_require_housekeeping_access),
):
    return HousekeepingService.test_destination(payload.dict())


@router.post("/backups/dispatch")
async def dispatch_existing_backup(
    payload: BackupDispatchRequest,
    institution_id: Optional[int] = Query(default=None),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(_require_housekeeping_access),
):
    inst_id = _resolve_housekeeping_inst_id(institution_id, current_user)
    target_filename = payload.filename
    if not target_filename:
        backups = HousekeepingService.list_backups()
        if not backups:
            raise HTTPException(status_code=404, detail="No backup archives available to dispatch.")
        target_filename = backups[0]["filename"]
    safe_path = HousekeepingService.resolve_safe_path(target_filename, payload.source)
    if not safe_path.exists():
        raise HTTPException(status_code=404, detail=f"Backup file '{target_filename}' not found.")
    dispatched = await HousekeepingService.dispatch_to_destinations(
        backup_file=safe_path,
        db=db,
        institution_id=inst_id,
    )
    return {
        "filename": target_filename,
        "dispatched_count": len(dispatched),
        "results": dispatched,
    }


class IntegrityRepairRequest(BaseModel):
    mode: str = Field(..., min_length=3, max_length=40)


@router.get("/integrity")
async def get_system_integrity_diagnostics(
    frontend_version: Optional[str] = Query(default=None),
    frontend_build: Optional[str] = Query(default=None),
    db: AsyncSession = Depends(get_db),
    _current_user: User = Depends(_require_housekeeping_view_or_backup_access),
):
    """Run multi-layer System Integrity & Recovery diagnostics across code, UI bundle, Data Vault, locks, schema, and ledger parity."""
    _exit_code, report = await SystemIntegrityService.diagnose_all(
        db=db,
        frontend_version_override=frontend_version,
        frontend_build_override=frontend_build,
    )
    return report


@router.get("/version-history")
async def get_system_version_history(
    limit: int = Query(default=25, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    _current_user: User = Depends(_require_housekeeping_view_or_backup_access),
):
    """Return chronological upgrade, migration, repair, and restore records from system_version_history."""
    items = await SystemIntegrityService.get_version_history(db=db, limit=limit)
    return {"items": items, "count": len(items)}


@router.post("/integrity/repair")
async def execute_system_integrity_repair(
    payload: IntegrityRepairRequest,
    institution_id: Optional[int] = Query(default=None),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(_require_housekeeping_access),
):
    """Execute a safe, idempotent System Integrity & Recovery action (automatically capturing a pre-repair .edu v3 safety snapshot)."""
    if payload.mode not in VALID_REPAIR_MODES:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported repair mode '{payload.mode}'. Allowed: {', '.join(VALID_REPAIR_MODES)}",
        )
    inst_id = _resolve_housekeeping_inst_id(institution_id, current_user)
    try:
        result = await SystemIntegrityService.repair(
            payload.mode,
            db=db,
            user=current_user,
            actor=current_user.username,
            institution_id=inst_id,
        )
        _, updated_report = await SystemIntegrityService.diagnose_all(db=db)
        return {**result, "diagnostics": updated_report}
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except Exception as exc:
        logger.exception("System Integrity repair failed (%s)", payload.mode)
        raise HTTPException(status_code=500, detail=str(exc))
