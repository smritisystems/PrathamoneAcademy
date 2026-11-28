# /**
#  * @file        backup.py
#  * @project     PrathamOne Academy Coaching Institute Management System
#  * @module      backend.app.api.v1.endpoints.backup
#  *
#  * @author      Jawahar R. Mallah
#  * @organization Smritisys & AITDL Networks
#  * @client      Prashant Academy Coaching Institute
#  * @copyright   Copyright (c) 2026 PrathamOne EduOS
#  * @license     Proprietary
#  *
#  * @version     1.0.0
#  * @created     2026-11-28
#  * @updated     2026-11-29
#  *
#  * @description API endpoints for .edu v3 Identity-Bound Encrypted Backup & Restore (inspect, offline license unlock, online email OTP unlock, same-or-higher version gate, and RAM-piped pg_restore).
#  */

import base64
import hashlib
import hmac
import json
import re
import time
from typing import Optional

import httpx
from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile, status
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.database import get_db
from app.core.deps import get_current_active_user
from app.models.user import User
from app.services.edu_backup_crypto import (
    EduBackupUnlockError,
    EduBackupVersionConflictError,
    derive_default_recovery_secret,
)
from app.services.housekeeping_service import HousekeepingService, RESTORE_CONFIRMATION_PHRASE

router = APIRouter()
MAX_EDU_UPLOAD_BYTES = 500 * 1024 * 1024  # 500 MB
_OTP_TOKEN_TTL_SECONDS = 900


def _require_backup_admin(current_user: User = Depends(get_current_active_user)) -> User:
    role = (getattr(current_user, "role", "") or "").lower()
    if role not in ("admin", "sysadmin", "superadmin", "super_admin"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only Institute Administrators or SysAdmins may manage encrypted .edu backups and restores.",
        )
    return current_user


def _otp_signing_key() -> bytes:
    secret = (settings.SECRET_KEY or "fallback-dev-secret").encode("utf-8")
    return hashlib.sha256(b"poedu-v3-email-unlock-token|" + secret).digest()


def issue_email_unlock_token(email: str, recovery_secret: str) -> str:
    payload = {
        "email": email.strip().lower(),
        "recovery_secret": recovery_secret,
        "exp": int(time.time()) + _OTP_TOKEN_TTL_SECONDS,
    }
    raw = base64.urlsafe_b64encode(json.dumps(payload, separators=(",", ":")).encode("utf-8")).decode("ascii").rstrip("=")
    sig = hmac.new(_otp_signing_key(), raw.encode("ascii"), hashlib.sha256).hexdigest()
    return f"{raw}.{sig}"


def verify_email_unlock_token(token: str) -> tuple[str, str]:
    try:
        raw, sig = token.split(".", 1)
    except ValueError as exc:
        raise EduBackupUnlockError("Malformed email OTP unlock token.") from exc
    expected = hmac.new(_otp_signing_key(), raw.encode("ascii"), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(sig, expected):
        raise EduBackupUnlockError("Invalid email OTP unlock token signature.")
    padded = raw + "=" * (-len(raw) % 4)
    payload = json.loads(base64.urlsafe_b64decode(padded).decode("utf-8"))
    if int(payload.get("exp", 0)) < int(time.time()):
        raise EduBackupUnlockError("Email OTP unlock session has expired. Please verify OTP again.")
    return str(payload["email"]).strip().lower(), str(payload["recovery_secret"])


class EduCreateBackupRequest(BaseModel):
    label: str = Field(default="manual", max_length=40)
    backup_format: str = Field(default="edu")
    notes: Optional[str] = Field(default=None, max_length=500)


class BackupEmailOtpRequest(BaseModel):
    email: str = Field(min_length=3, max_length=254)


class BackupEmailOtpVerifyRequest(BaseModel):
    challenge_id: str = Field(min_length=8, max_length=64)
    code: str = Field(min_length=4, max_length=16)
    email: Optional[str] = Field(default=None, max_length=254)


@router.get("/list")
async def list_edu_backups(
    refresh: bool = Query(default=False),
    _current_user: User = Depends(_require_backup_admin),
):
    return {"backups": HousekeepingService.list_backups(force_refresh=refresh)}


@router.post("/create", status_code=status.HTTP_201_CREATED)
async def create_edu_v3_backup(
    payload: EduCreateBackupRequest,
    institution_id: Optional[int] = Query(default=None),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(_require_backup_admin),
):
    if payload.backup_format not in ("edu", "edu_v3"):
        raise HTTPException(
            status_code=400,
            detail="Only encrypted .edu v3 backups are permitted; raw .dump, .sql, and unencrypted .zip exports are prohibited.",
        )
    inst_id = institution_id or current_user.institution_id or 1
    try:
        return await HousekeepingService.create_backup(
            db=db,
            user=current_user,
            label=payload.label,
            backup_format="edu",
            notes=payload.notes,
            institution_id=inst_id,
        )
    except RuntimeError as e:
        raise HTTPException(status_code=503, detail=str(e))
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/inspect")
async def inspect_edu_backup(
    file: Optional[UploadFile] = File(default=None),
    filename: Optional[str] = Form(default=None),
    source: str = Form(default="backups"),
    institution_id: Optional[int] = Query(default=None),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(_require_backup_admin),
):
    """
    Inspect a .edu v3 archive (uploaded or stored) strictly in RAM before decryption.
    Returns backup version, created_at, masked license/email hints, auto-unlock state, and version gate verdict.
    """
    inst_id = institution_id or current_user.institution_id or 1
    try:
        if file is not None:
            if not (file.filename or "").lower().endswith(".edu"):
                raise HTTPException(status_code=400, detail="Only encrypted .edu backup archives are accepted.")
            raw_bytes = await file.read(MAX_EDU_UPLOAD_BYTES + 1)
            if len(raw_bytes) > MAX_EDU_UPLOAD_BYTES:
                raise HTTPException(status_code=413, detail="Backup file exceeds maximum 500 MB limit.")
            info = await HousekeepingService.inspect_backup_bytes(raw_bytes, db=db, institution_id=inst_id)
            info["filename"] = file.filename
            info["size_bytes"] = len(raw_bytes)
            return info
        if filename:
            return await HousekeepingService.inspect_stored_backup(filename, source, db=db, institution_id=inst_id)
        raise HTTPException(status_code=400, detail="Provide either an uploaded .edu file or stored filename.")
    except HTTPException:
        raise
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/email-otp/request")
async def request_backup_email_otp(
    body: BackupEmailOtpRequest,
    _current_user: User = Depends(_require_backup_admin),
):
    email = body.email.strip().lower()
    if not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", email):
        raise HTTPException(status_code=400, detail="A valid registered email address is required.")
    authority_url = (settings.LICENSE_AUTHORITY_URL or "").strip().rstrip("/")
    if not authority_url:
        raise HTTPException(status_code=503, detail="License authority URL is not configured.")
    try:
        async with httpx.AsyncClient(timeout=httpx.Timeout(10.0, connect=5.0)) as client:
            resp = await client.post(
                f"{authority_url}/api/license/email/request",
                json={
                    "purpose": "backup_recovery",
                    "email": email,
                    "product_code": settings.LICENSE_PRODUCT_CODE,
                },
            )
    except httpx.RequestError as exc:
        raise HTTPException(status_code=503, detail="License authority is temporarily unavailable.") from exc
    if resp.status_code >= 400:
        raise HTTPException(status_code=503, detail="License authority could not send backup recovery OTP.")
    data = resp.json()
    return {
        "ok": True,
        "challenge_id": data.get("challenge_id"),
        "message": data.get("message") or f"Verification OTP sent to {email}.",
    }


@router.post("/email-otp/verify")
async def verify_backup_email_otp(
    body: BackupEmailOtpVerifyRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(_require_backup_admin),
):
    authority_url = (settings.LICENSE_AUTHORITY_URL or "").strip().rstrip("/")
    if not authority_url:
        raise HTTPException(status_code=503, detail="License authority URL is not configured.")
    try:
        async with httpx.AsyncClient(timeout=httpx.Timeout(10.0, connect=5.0)) as client:
            resp = await client.post(
                f"{authority_url}/api/license/email/verify",
                json={"challenge_id": body.challenge_id, "code": body.code},
            )
    except httpx.RequestError as exc:
        raise HTTPException(status_code=503, detail="License authority is temporarily unavailable.") from exc
    if resp.status_code >= 400:
        raise HTTPException(status_code=400, detail="The backup recovery OTP is invalid or expired.")
    data = resp.json()
    verified_email = str(data.get("registered_email") or body.email or "").strip().lower()
    if not verified_email:
        raise HTTPException(status_code=400, detail="License authority did not return a verified email address.")

    inst_id = current_user.institution_id or 1
    identity = await HousekeepingService.resolve_installation_identity(db, inst_id)
    rec_secret = str(
        data.get("tenant_recovery_secret")
        or identity.get("tenant_recovery_secret")
        or derive_default_recovery_secret(identity.get("tenant_uuid") or f"inst-{inst_id}", verified_email)
    )
    unlock_token = issue_email_unlock_token(verified_email, rec_secret)
    return {
        "ok": True,
        "registered_email": verified_email,
        "email_unlock_token": unlock_token,
        "message": f"Email {verified_email} verified. Ready to unlock .edu v3 Slot 2.",
    }


@router.post("/restore")
async def restore_edu_backup(
    file: Optional[UploadFile] = File(default=None),
    filename: Optional[str] = Form(default=None),
    source: str = Form(default="backups"),
    confirmation_phrase: str = Form(default=RESTORE_CONFIRMATION_PHRASE),
    reason: str = Form(...),
    unlock_mode: str = Form(default="auto"),
    license_number: Optional[str] = Form(default=None),
    registered_email: Optional[str] = Form(default=None),
    email_unlock_token: Optional[str] = Form(default=None),
    institution_id: Optional[int] = Query(default=None),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(_require_backup_admin),
):
    """
    Restore an encrypted .edu v3 backup strictly in RAM (Zero Temp-File Policy):
    - Enforces Same-or-Higher semantic version gate (returns HTTP 409 if running_version < backup_version).
    - Silently auto-unlocks when active installation license matches Slot 1, or uses offline License Number / online Email OTP.
    - Pipes decrypted dump bytes directly into pg_restore via stdin=subprocess.PIPE and runs alembic upgrade head if needed.
    """
    eff_license = license_number if unlock_mode == "license" else (license_number or None)
    eff_email: Optional[str] = None
    eff_recovery: Optional[str] = None

    if unlock_mode == "email":
        if not email_unlock_token:
            raise HTTPException(status_code=400, detail="Verified email OTP unlock token is required for email recovery.")
        try:
            eff_email, eff_recovery = verify_email_unlock_token(email_unlock_token)
        except EduBackupUnlockError as exc:
            raise HTTPException(status_code=403, detail=str(exc)) from exc
        if registered_email and registered_email.strip().lower() != eff_email:
            raise HTTPException(status_code=403, detail="Verified OTP email does not match provided registered email.")

    try:
        if file is not None:
            if not (file.filename or "").lower().endswith(".edu"):
                raise HTTPException(status_code=400, detail="Only encrypted .edu backup files may be restored.")
            raw_bytes = await file.read(MAX_EDU_UPLOAD_BYTES + 1)
            if len(raw_bytes) > MAX_EDU_UPLOAD_BYTES:
                raise HTTPException(status_code=413, detail="Uploaded backup exceeds maximum 500 MB limit.")
            return await HousekeepingService.restore_edu_bytes(
                db=db,
                raw_bytes=raw_bytes,
                source_label=f"upload/{file.filename}",
                user=current_user,
                confirmation_phrase=confirmation_phrase,
                reason=reason,
                license_number=eff_license,
                registered_email=eff_email,
                tenant_recovery_secret=eff_recovery,
                institution_id=institution_id,
            )

        if filename:
            return await HousekeepingService.restore_backup(
                db=db,
                filename=filename,
                source=source,
                user=current_user,
                confirmation_phrase=confirmation_phrase,
                reason=reason,
                license_number=eff_license,
                registered_email=eff_email,
                tenant_recovery_secret=eff_recovery,
                institution_id=institution_id,
            )

        raise HTTPException(status_code=400, detail="Provide either an uploaded .edu file or a stored backup filename.")
    except HTTPException:
        raise
    except EduBackupVersionConflictError as exc:
        raise HTTPException(status_code=409, detail=str(exc))
    except EduBackupUnlockError as exc:
        raise HTTPException(status_code=403, detail=str(exc))
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc))
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.get("/{filename}/download")
async def download_edu_backup(
    filename: str,
    source: str = Query(default="backups"),
    _current_user: User = Depends(_require_backup_admin),
):
    try:
        file_path = HousekeepingService.resolve_safe_path(filename, source)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="Backup file not found")
    return FileResponse(
        path=str(file_path),
        filename=file_path.name,
        media_type="application/octet-stream",
    )
