# /**
#  * @file        license.py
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
#  * @created     2026-11-16
#  * @updated     2026-12-03
#  *
#  * @description License activation, signed snapshot storage, status, and API enforcement.
#  */

import json
import logging
import re
import time
from datetime import datetime, timezone
from typing import Optional, Dict, Any, List
from urllib.parse import urlencode
from uuid import uuid4

import httpx
from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.database import get_db
from app.core.hardware import (
    get_machine_hardware_fingerprint,
    is_hardware_probe_complete,
    verify_hardware_fingerprint,
)
from app.core.deps import (
    enforce_institution_access,
    get_current_active_user,
    get_current_user_optional,
    get_data_environment,
    is_sysadmin,
    require_role,
)
from app.models.institution import Institution, InstitutionBranch
from app.models.settings import InstitutionSetting, SettingAuditLog
from app.models.user import User
from app.services.license_service import (
    LICENSE_REFRESH_INTERVAL,
    LICENSE_REFRESH_RETRY_INTERVAL,
    LicenseArtifactError,
    LicenseReactivationError,
    LICENSE_CLOCK_CHECKPOINT_INTERVAL,
    LICENSE_CLOCK_ROLLBACK_TOLERANCE,
    TRIAL_DURATION_DAYS,
    TRIAL_MAX_STAFF,
    TRIAL_MAX_STUDENTS,
    TRIAL_SEATS,
    build_trial_record,
    calculate_license_mode,
    create_license_clock_checkpoint,
    create_refresh_keypair,
    customer_account_login,
    customer_activate_reactivation,
    customer_create_reactivation_request,
    customer_get_reactivations,
    customer_poll_reactivation_status,
    decrypt_refresh_private_key,
    encrypt_refresh_private_key,
    evaluate_machine_trial,
    get_verified_lease_claims,
    merge_strictest_trial_records,
    read_machine_trial_anchors,
    refresh_public_key,
    sign_license_management_request,
    sign_refresh_request,
    sign_trial_record,
    verify_and_import_reactivation_artifact,
    verify_license_clock_checkpoint,
    verify_signed_license_artifact,
    verify_trial_record,
    write_machine_trial_anchors,
)

logger = logging.getLogger(__name__)
router = APIRouter()

_SETTING_ARTIFACT = "license.artifact"
_SETTING_TRIAL_ARTIFACT = "license.trial_artifact"
_SETTING_INSTALLATION_ID = "license.installation_id"
_SETTING_ACTIVATION_ID = "license.activation_identifier"
_SETTING_SERIAL_NUMBER = "license.serial_number"
_SETTING_REGISTERED_EMAIL = "license.registered_email"
_SETTING_REFRESH_PRIVATE_KEY = "license.refresh_private_key"
_SETTING_REFRESH_ATTEMPTED_AT = "license.refresh_attempted_at"
_SETTING_CLOCK_CHECKPOINT = "license.clock_checkpoint"
_SETTING_CUSTOMER_SESSION_TOKEN = "license.customer_session_token"
_SERIAL_NUMBER_PATTERN = re.compile(r"(?:[0-9]{1,9}|SMR-LIC-(?:[0-9]{8}|[A-Fa-f0-9]{20}))")
_ACTIVATION_KEY_PATTERN = re.compile(r"(?:[A-Za-z0-9]{16}|ACT-[A-Fa-f0-9]{48})")
_ACTIVATION_IDENTIFIER_PATTERN = re.compile(
    r"^[0-9a-f]{8}-[0-9a-f]{4}-[1-8][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$",
    re.IGNORECASE,
)
_CORE_SAFE_READ_PATHS = (
    "/users/me",
    "/settings/profile",
    "/institutions",
    "/academic-years",
)
_ROUTE_MODULES = (
    ("/reports/intelligence", "premium_analytics"),
    ("/academic-years", "academic_management"),
    ("/institutions", "academic_management"),
    ("/boards", "academic_management"),
    ("/standards", "academic_management"),
    ("/divisions", "academic_management"),
    ("/subjects", "academic_management"),
    ("/timetable", "academic_management"),
    ("/enrollments", "academic_management"),
    ("/catalogue", "academic_management"),
    ("/students", "students"),
    ("/student-portal", "students"),
    ("/attendance", "attendance"),
    ("/fees/concessions/reports", "billing"),
    ("/fees/concessions/dashboard", "billing"),
    ("/fees/concessions", "billing"),
    ("/fees/overview", "billing"),
    ("/fees/matrix", "billing"),
    ("/fees/batch-monthly-matrix", "billing"),
    ("/fees/month-collection-matrix", "billing"),
    ("/fees/dimension-analytics", "billing"),
    ("/fees/student-monthly-pivot", "billing"),
    ("/fees/former-students-recovery", "billing"),
    ("/fees", "billing"),
    ("/payments", "accounting"),
    ("/finance/budgets/overview", "accounting"),
    ("/finance/budgets", "accounting"),
    ("/finance/forecasts", "accounting"),
    ("/finance", "accounting"),
    ("/teacher-payroll", "payroll"),
    ("/examinations", "examinations"),
    ("/homework", "homework"),
    ("/planning", "planning"),
    ("/reports", "reports"),
    ("/import/fee-register", "billing"),
    ("/import-export", "data_management"),
    ("/forms", "forms"),
    ("/staff", "staff"),
    ("/users", "staff"),
    ("/communication", "communication"),
    ("/chat", "communication"),
    ("/releases", "releases"),
    ("/study-materials", "study_materials"),
    ("/library", "study_materials"),
    ("/video-studio", "video_studio"),
    ("/eduboard", "eduboard"),
    ("/leads", "crm"),
    ("/dashboard", "dashboard"),
    ("/sysadmin", "administration"),
    ("/settings", "administration"),
    ("/navigation", "administration"),
    ("/governance", "administration"),
    ("/security/device-binding", "administration"),
    ("/housekeeping", "housekeeping"),
    ("/backup", "housekeeping"),
    ("/help", "core"),
    ("/codex", "developer_tools"),
    ("/training", "training"),
)
_CANONICAL_LICENSE_MODULES = tuple(dict.fromkeys(["core", *[mod for _, mod in _ROUTE_MODULES]]))
_DEFAULT_EVALUATION_POLICY = {
    "allow_dashboard": True,
    "allow_read_only_records": True,
    "allow_reports": True,
    "allow_backups": True,
    "allow_exports": True,
    "locked_modules": ["billing", "accounting", "payroll"],
}


class LicenseRegistrationRequest(BaseModel):
    institution_name: str = Field(min_length=1, max_length=200)
    contact_name: str = Field(min_length=1, max_length=120)
    contact_email: str = Field(min_length=3, max_length=254)
    phone: str = Field(min_length=1, max_length=50)
    address: str | None = Field(default=None, max_length=300)
    city: str | None = Field(default=None, max_length=120)
    state: str | None = Field(default=None, max_length=120)
    pincode: str | None = Field(default=None, max_length=30)
    tax_id: str | None = Field(default=None, max_length=80)
    website: str | None = Field(default=None, max_length=200)


class LicenseActivationRequest(BaseModel):
    license_key: str | None = Field(default=None, min_length=8, max_length=200)
    serial_number: str | None = Field(default=None, min_length=1, max_length=80)
    activation_key: str | None = Field(default=None, min_length=8, max_length=100)
    email: str | None = Field(default=None, min_length=3, max_length=254)
    email_challenge_id: str | None = Field(default=None, min_length=36, max_length=36)
    license_id: int | None = Field(default=None, ge=1)
    registration: LicenseRegistrationRequest | None = None
    reactivation_request_id: str | None = Field(default=None, min_length=1, max_length=100)


class CustomerLoginRequest(BaseModel):
    email: str = Field(min_length=3, max_length=254)
    password: str = Field(min_length=1, max_length=256)


class CustomerReactivationRequest(BaseModel):
    license_id: int = Field(ge=1)
    session_token: str | None = None
    surrender_confirmed: bool = False
    surrender_reason: str | None = Field(default=None, min_length=10, max_length=300)
    surrendered_activation_id: int | None = Field(default=None, ge=1)


class CustomerReactivationActivateRequest(BaseModel):
    reactivation_request_id: str = Field(min_length=1, max_length=100)


class LicenseEmailCodeRequest(BaseModel):
    purpose: str = Field(default="activation", max_length=20)
    email: str = Field(min_length=3, max_length=254)
    target_email: str | None = Field(default=None, min_length=3, max_length=254)
    serial_number: str | None = Field(default=None, min_length=1, max_length=80)


class LicenseEmailCodeVerificationRequest(BaseModel):
    challenge_id: str = Field(min_length=36, max_length=36)
    code: str = Field(min_length=8, max_length=8)


class OfflineActivationRequest(BaseModel):
    serial_number: str = Field(min_length=1, max_length=80)
    registration: LicenseRegistrationRequest


class OfflineArtifactImportRequest(BaseModel):
    artifact: dict[str, object]


async def _get_setting(db: AsyncSession, institution_id: int, key: str) -> InstitutionSetting | None:
    result = await db.execute(
        select(InstitutionSetting).where(
            InstitutionSetting.institution_id == institution_id,
            InstitutionSetting.key == key,
        )
    )
    return result.scalar_one_or_none()


def _audit_value(key: str, value: str | None) -> str | None:
    if value is None:
        return None
    if key in {_SETTING_REFRESH_PRIVATE_KEY, _SETTING_CLOCK_CHECKPOINT, _SETTING_CUSTOMER_SESSION_TOKEN}:
        return "[redacted]"
    if key != _SETTING_ARTIFACT:
        return value
    try:
        artifact = json.loads(value)
    except json.JSONDecodeError:
        return "invalid-artifact"
    return json.dumps({
        "document_id": artifact.get("document_id"),
        "key_id": artifact.get("key_id"),
    }, separators=(",", ":"))


async def _save_setting(
    db: AsyncSession,
    institution_id: int,
    user: User | None,
    key: str,
    value: str,
    description: str,
) -> None:
    setting = await _get_setting(db, institution_id, key)
    old_value = setting.value if setting else None
    if old_value == value:
        return
    if setting:
        setting.value = value
        setting.data_type = "json" if key == _SETTING_ARTIFACT else "string"
        setting.is_secret = key in {_SETTING_REFRESH_PRIVATE_KEY, _SETTING_CLOCK_CHECKPOINT, _SETTING_CUSTOMER_SESSION_TOKEN}
        setting.description = description
        setting.updated_by_id = user.id if user else None if user else None
    else:
        setting = InstitutionSetting(
            institution_id=institution_id,
            category="licensing",
            key=key,
            value=value,
            data_type="json" if key == _SETTING_ARTIFACT else "string",
            is_secret=key in {_SETTING_REFRESH_PRIVATE_KEY, _SETTING_CLOCK_CHECKPOINT, _SETTING_CUSTOMER_SESSION_TOKEN},
            scope="institute",
            description=description,
            updated_by_id=user.id if user else None,
        )
        db.add(setting)
    db.add(SettingAuditLog(
        institution_id=institution_id,
        setting_key=key,
        category="licensing",
        previous_value=_audit_value(key, old_value),
        new_value=_audit_value(key, value),
        changed_by_id=user.id if user else None,
        changed_by_name=user.full_name if user else "License Authority",
        reason="License activation or signed snapshot refresh",
    ))


async def _check_license_clock_checkpoint(
    db: AsyncSession,
    institution_id: int,
    now: datetime | None = None,
) -> str | None:
    current_time = now or datetime.now(timezone.utc)
    checkpoint_setting = await _get_setting(db, institution_id, _SETTING_CLOCK_CHECKPOINT)
    previous_time = None
    if checkpoint_setting and checkpoint_setting.value:
        try:
            previous_time = verify_license_clock_checkpoint(
                institution_id,
                checkpoint_setting.value,
                settings.SECRET_KEY,
            )
        except LicenseArtifactError:
            return "The license time-integrity check failed. Reactivate the license or contact support."
        if current_time + LICENSE_CLOCK_ROLLBACK_TOLERANCE < previous_time:
            return "The application server clock moved backwards. Correct the system date and time to continue."
        if current_time < previous_time + LICENSE_CLOCK_CHECKPOINT_INTERVAL:
            return None

    await _save_setting(
        db,
        institution_id,
        None,
        _SETTING_CLOCK_CHECKPOINT,
        create_license_clock_checkpoint(institution_id, current_time, settings.SECRET_KEY),
        "Protected checkpoint for detecting local system-clock rollback.",
    )
    await db.commit()
    return None


async def _prepare_installation_identity(
    db: AsyncSession,
    institution_id: int,
    user: User,
) -> tuple[str, str, str]:
    installation_setting = await _get_setting(db, institution_id, _SETTING_INSTALLATION_ID)
    activation_setting = await _get_setting(db, institution_id, _SETTING_ACTIVATION_ID)
    refresh_key_setting = await _get_setting(db, institution_id, _SETTING_REFRESH_PRIVATE_KEY)
    
    # Cryptographic Physical Hardware Node-Locking (fail closed if WMI probe is incomplete)
    if not is_hardware_probe_complete():
        raise HTTPException(
            status_code=503,
            detail="Host hardware identification probe is temporarily incomplete; please retry in a moment.",
        )
    installation_id = get_machine_hardware_fingerprint()
    activation_identifier = (
        activation_setting.value.strip()
        if activation_setting and activation_setting.value
        else str(uuid4())
    )
    if not _ACTIVATION_IDENTIFIER_PATTERN.fullmatch(activation_identifier):
        activation_identifier = str(uuid4())
    try:
        if refresh_key_setting and refresh_key_setting.value:
            refresh_private_key = decrypt_refresh_private_key(
                refresh_key_setting.value,
                settings.SECRET_KEY,
                institution_id,
            )
            public_key = refresh_public_key(refresh_private_key)
            encrypted_refresh_key = refresh_key_setting.value
        else:
            refresh_private_key, public_key = create_refresh_keypair()
            encrypted_refresh_key = encrypt_refresh_private_key(
                refresh_private_key,
                settings.SECRET_KEY,
                institution_id,
            )
    except LicenseArtifactError:
        refresh_private_key, public_key = create_refresh_keypair()
        encrypted_refresh_key = encrypt_refresh_private_key(
            refresh_private_key,
            settings.SECRET_KEY,
            institution_id,
        )
    await _save_setting(
        db, institution_id, user, _SETTING_INSTALLATION_ID, installation_id,
        "Random installation identity used for license activation.",
    )
    await _save_setting(
        db, institution_id, user, _SETTING_ACTIVATION_ID, activation_identifier,
        "Activation identity used for license recovery and idempotency.",
    )
    await _save_setting(
        db, institution_id, user, _SETTING_REFRESH_PRIVATE_KEY, encrypted_refresh_key,
        "Encrypted installation-scoped private key for license snapshot refresh.",
    )
    await db.commit()
    return installation_id, activation_identifier, public_key


def _license_registration(institution: Institution, user: User) -> dict[str, str | None]:
    return {
        "institution_name": institution.name,
        "contact_name": user.full_name,
        "contact_email": institution.email or user.email,
        "phone": institution.phone,
        "address": institution.address,
        "city": institution.city,
        "state": institution.state,
        "pincode": institution.pincode,
        "tax_id": institution.tax_id,
        "website": institution.website,
    }


def _license_verification_url(document_id: str | None) -> str | None:
    authority_url = settings.LICENSE_AUTHORITY_URL.strip().rstrip("/")
    if not document_id or not authority_url:
        return None
    return f"{authority_url}/api/license/verify?{urlencode({'document_id': document_id})}"


def _license_certificate_fields(payload: dict[str, Any] | None) -> dict[str, Any]:
    entitlements = payload.get("entitlements") if payload else None
    document_id = payload.get("document_id") if payload else None
    return {
        "license_id": payload.get("license_id") if payload else None,
        "license_status": payload.get("status") if payload else None,
        "entitlements": entitlements if isinstance(entitlements, dict) else None,
        "verification_url": _license_verification_url(document_id),
    }


async def _claim_refresh_attempt(db: AsyncSession, institution_id: int, now: datetime) -> bool:
    result = await db.execute(
        select(InstitutionSetting)
        .where(
            InstitutionSetting.institution_id == institution_id,
            InstitutionSetting.key == _SETTING_REFRESH_ATTEMPTED_AT,
        )
        .with_for_update()
    )
    setting = result.scalar_one_or_none()
    if setting and setting.value:
        try:
            previous_attempt = datetime.fromisoformat(setting.value)
            if previous_attempt.tzinfo is None:
                previous_attempt = previous_attempt.replace(tzinfo=timezone.utc)
            if (now - previous_attempt) < LICENSE_REFRESH_RETRY_INTERVAL:
                return False
        except ValueError:
            logger.warning("Invalid license refresh attempt time for institution_id=%s", institution_id)

    if setting:
        setting.value = now.isoformat()
    else:
        db.add(InstitutionSetting(
            institution_id=institution_id,
            category="licensing",
            key=_SETTING_REFRESH_ATTEMPTED_AT,
            value=now.isoformat(),
            data_type="string",
            is_secret=False,
            scope="institute",
            description="Last attempted automatic signed license refresh.",
        ))
    try:
        await db.commit()
    except IntegrityError:
        await db.rollback()
        return False
    return True


async def _collect_non_pii_health_snapshot(
    db: AsyncSession,
    institution_id: int,
    expires_at: Optional[str] = None,
) -> Dict[str, Any]:
    """Collect aggregate non-PII campus health telemetry for proactive backup & version alerts."""
    active_branches = 1
    try:
        cnt = await db.scalar(
            select(func.count(InstitutionBranch.id)).where(
                InstitutionBranch.institution_id == institution_id,
                InstitutionBranch.is_active.is_(True),
            )
        )
        if isinstance(cnt, int) and cnt >= 1:
            active_branches = cnt
    except Exception:
        pass

    last_backup_at: Optional[str] = None
    vault_age_hours: Optional[int] = None
    try:
        hk_setting = await _get_setting(db, institution_id, "housekeeping.policy")
        if hk_setting and hk_setting.value:
            hk_json = json.loads(hk_setting.value)
            raw_date = hk_json.get("last_backup_date") if isinstance(hk_json, dict) else None
            if isinstance(raw_date, str) and raw_date.strip():
                last_backup_at = raw_date.strip()
                dt = datetime.fromisoformat(last_backup_at.replace("Z", "+00:00"))
                if dt.tzinfo is None:
                    dt = dt.replace(tzinfo=timezone.utc)
                age_sec = max(0.0, (datetime.now(timezone.utc) - dt).total_seconds())
                vault_age_hours = int(age_sec // 3600)
    except Exception:
        pass

    return {
        "app_version": settings.VERSION,
        "runtime_target": settings.runtime_target,
        "active_branches": active_branches,
        "last_backup_at": last_backup_at,
        "vault_age_hours": vault_age_hours,
        "expires_at": expires_at,
    }


async def _dispatch_prathamone_health_ping(
    db: AsyncSession,
    institution_id: int,
    installation_id: str,
    health_snapshot: Dict[str, Any],
) -> None:
    """Best-effort non-PII heartbeat to prathamone.com Institute Portal when configured."""
    ping_url = (getattr(settings, "PRATHAMONE_HEALTH_PING_URL", "") or "").strip()
    if not ping_url:
        return
    try:
        serial_setting = await _get_setting(db, institution_id, _SETTING_SERIAL_NUMBER)
        serial_key = (serial_setting.value if serial_setting else "") or ""
        if len(serial_key.strip()) < 16:
            return
        async with httpx.AsyncClient(timeout=httpx.Timeout(4.0, connect=2.5)) as client:
            await client.post(
                ping_url,
                json={
                    "serialKey": serial_key.strip(),
                    "machineId": installation_id,
                    "appVersion": health_snapshot.get("app_version"),
                    "runtimeTarget": health_snapshot.get("runtime_target"),
                    "activeBranches": health_snapshot.get("active_branches"),
                    "vaultAgeHours": health_snapshot.get("vault_age_hours"),
                    "expiresAt": health_snapshot.get("expires_at"),
                },
            )
    except Exception:
        logger.debug("Optional PrathamOne portal health ping skipped for institution_id=%s", institution_id)


async def _refresh_license_if_due(
    db: AsyncSession,
    institution_id: int,
    company_binding: str,
) -> str:
    context = await _load_license_context(db, institution_id, company_binding)
    payload = context["payload"]
    if not payload:
        return "not_activated"

    now = datetime.now(timezone.utc)
    try:
        issued_at = datetime.fromisoformat(payload["issued_at"].replace("Z", "+00:00"))
        if (now - issued_at) < LICENSE_REFRESH_INTERVAL:
            return "up_to_date"
    except (AttributeError, TypeError, ValueError):
        logger.warning("License snapshot has no usable issue time for institution_id=%s", institution_id)

    private_key_setting = await _get_setting(db, institution_id, _SETTING_REFRESH_PRIVATE_KEY)
    if not private_key_setting or not private_key_setting.value:
        return "manual_required"
    try:
        private_key = decrypt_refresh_private_key(
            private_key_setting.value,
            settings.SECRET_KEY,
            institution_id,
        )
    except LicenseArtifactError as exc:
        logger.warning("Automatic license refresh unavailable for institution_id=%s: %s", institution_id, exc)
        return "manual_required"

    if not await _claim_refresh_attempt(db, institution_id, now):
        return "retry_scheduled"

    authority_url = settings.LICENSE_AUTHORITY_URL.strip().rstrip("/")
    if not authority_url:
        logger.warning("License authority URL is not configured for institution_id=%s", institution_id)
        return "unavailable"
    installation_id = context["installation_id"]
    activation_identifier = context["activation_identifier"]
    if not installation_id or not activation_identifier:
        return "manual_required"

    timestamp = int(time.time() * 1000)
    nonce = str(uuid4())
    signature = sign_refresh_request(
        private_key,
        settings.LICENSE_PRODUCT_CODE,
        company_binding,
        installation_id,
        activation_identifier,
        timestamp,
        nonce,
    )
    health_snapshot = await _collect_non_pii_health_snapshot(
        db,
        institution_id,
        expires_at=payload.get("expires_at") if isinstance(payload, dict) else None,
    )
    try:
        async with httpx.AsyncClient(timeout=httpx.Timeout(10.0, connect=5.0)) as client:
            response = await client.post(
                f"{authority_url}/api/license/refresh",
                json={
                    "product_code": settings.LICENSE_PRODUCT_CODE,
                    "company_binding": company_binding,
                    "installation_id": installation_id,
                    "activation_identifier": activation_identifier,
                    "timestamp": timestamp,
                    "nonce": nonce,
                    "signature": signature,
                    "health_snapshot": health_snapshot,
                },
            )
    except httpx.RequestError as exc:
        logger.warning("License snapshot refresh request failed for institution_id=%s: %s", institution_id, exc)
        return "unavailable"

    if response.status_code >= 400:
        logger.warning(
            "License snapshot refresh rejected for institution_id=%s with status=%s",
            institution_id,
            response.status_code,
        )
        return "unavailable"
    try:
        response_body = response.json()
        envelope = response_body.get("artifact") if isinstance(response_body, dict) else None
        if not isinstance(envelope, dict):
            raise ValueError("Missing signed artifact.")
        refreshed_payload = verify_signed_license_artifact(envelope, settings.LICENSE_PUBLIC_KEYS_JSON)
    except (ValueError, json.JSONDecodeError) as exc:
        logger.warning("License authority returned an invalid refresh artifact for institution_id=%s: %s", institution_id, exc)
        return "unavailable"

    if (
        refreshed_payload.get("product_code") != settings.LICENSE_PRODUCT_CODE
        or refreshed_payload.get("installation_id") != installation_id
        or refreshed_payload.get("activation_identifier") != activation_identifier
        or refreshed_payload.get("company_binding") != company_binding
    ):
        logger.warning("License authority returned a mismatched refresh artifact for institution_id=%s", institution_id)
        return "unavailable"

    await _save_setting(
        db,
        institution_id,
        None,
        _SETTING_ARTIFACT,
        json.dumps(envelope, separators=(",", ":"), sort_keys=True),
        "Signed license snapshot verified using the configured public key.",
    )
    await db.commit()
    await _dispatch_prathamone_health_ping(db, institution_id, installation_id, health_snapshot)
    return "refreshed"


async def _load_trial_context(
    db: AsyncSession,
    institution_id: int,
    current_hw_fingerprint: str,
    configured_stage: str,
) -> dict | None:
    trial_setting = await _get_setting(db, institution_id, _SETTING_TRIAL_ARTIFACT)
    candidate_records: list[dict[str, Any]] = []

    if trial_setting and trial_setting.value:
        try:
            db_env = json.loads(trial_setting.value)
            db_rec = verify_trial_record(db_env)
            rec_hw = (db_rec.get("hardware_id") or "").strip()
            is_hw_valid, hw_msg = verify_hardware_fingerprint(rec_hw)
            if not is_hw_valid:
                raise LicenseArtifactError(f"Node-Lock Mismatch: {hw_msg}")
            if db_rec.get("product_code") != settings.LICENSE_PRODUCT_CODE:
                raise LicenseArtifactError("Machine trial artifact does not match this product installation.")
            candidate_records.append(db_rec)
        except (LicenseArtifactError, json.JSONDecodeError) as exc:
            return {
                "mode": "invalid",
                "rollout_stage": configured_stage,
                "payload": None,
                "installation_id": current_hw_fingerprint,
                "hardware_fingerprint": current_hw_fingerprint,
                "activation_identifier": None,
                "trial": {"trial_active": False, "trial_expired": True, "days_remaining": 0},
                "error": str(exc),
            }

    anchor_records = read_machine_trial_anchors(current_hw_fingerprint)
    for rec in anchor_records:
        if rec.get("product_code") == settings.LICENSE_PRODUCT_CODE:
            candidate_records.append(rec)

    if not candidate_records:
        return None

    strictest = merge_strictest_trial_records(candidate_records)
    clock_error = await _check_license_clock_checkpoint(db, institution_id)
    trial_eval = evaluate_machine_trial(strictest)
    if clock_error:
        trial_eval = {
            **trial_eval,
            "mode": "evaluation",
            "trial_active": False,
            "trial_expired": True,
            "days_remaining": 0,
            "error": clock_error,
        }

    now_utc = datetime.now(timezone.utc)
    try:
        last_seen_dt = datetime.fromisoformat(str(strictest["last_seen_at"]).replace("Z", "+00:00"))
    except ValueError:
        last_seen_dt = now_utc - LICENSE_CLOCK_CHECKPOINT_INTERVAL

    needs_sync = (
        not (trial_setting and trial_setting.value)
        or not anchor_records
        or (trial_eval["mode"] == "trial" and now_utc >= last_seen_dt + LICENSE_CLOCK_CHECKPOINT_INTERVAL)
    )
    if needs_sync:
        if trial_eval["mode"] == "trial" and now_utc > last_seen_dt:
            strictest["last_seen_at"] = now_utc.isoformat()
        signed_env = sign_trial_record(strictest)
        write_machine_trial_anchors(signed_env, current_hw_fingerprint)
        if hasattr(db, "commit"):
            await _save_setting(
                db,
                institution_id,
                None,
                _SETTING_TRIAL_ARTIFACT,
                json.dumps(signed_env, separators=(",", ":"), sort_keys=True),
                "Hardware-locked 30-day evaluation trial snapshot.",
            )
            await db.commit()

    return {
        "mode": trial_eval["mode"],
        "rollout_stage": configured_stage,
        "payload": None,
        "installation_id": current_hw_fingerprint,
        "hardware_fingerprint": current_hw_fingerprint,
        "activation_identifier": None,
        "trial": trial_eval,
        "error": trial_eval.get("error"),
    }


async def _load_license_context(
    db: AsyncSession,
    institution_id: int,
    company_binding: str,
) -> dict:
    configured_stage = settings.LICENSE_ENFORCEMENT_STAGE.strip().lower()
    if configured_stage not in {"shadow", "enforced"}:
        raise HTTPException(status_code=503, detail="License enforcement stage is misconfigured.")

    artifact_setting = await _get_setting(db, institution_id, _SETTING_ARTIFACT)
    installation_setting = await _get_setting(db, institution_id, _SETTING_INSTALLATION_ID)
    activation_setting = await _get_setting(db, institution_id, _SETTING_ACTIVATION_ID)
    current_hw_fingerprint = get_machine_hardware_fingerprint()

    if not artifact_setting or not artifact_setting.value:
        if settings.runtime_target == "desktop":
            trial_ctx = await _load_trial_context(
                db, institution_id, current_hw_fingerprint, configured_stage,
            )
            if trial_ctx is not None:
                return trial_ctx
        return {
            "mode": "unactivated",
            "rollout_stage": configured_stage,
            "payload": None,
            "installation_id": installation_setting.value if installation_setting else current_hw_fingerprint,
            "hardware_fingerprint": current_hw_fingerprint,
            "activation_identifier": activation_setting.value if activation_setting else None,
            "trial": None,
            "error": None,
        }

    try:
        artifact = json.loads(artifact_setting.value)
        payload = verify_signed_license_artifact(artifact, settings.LICENSE_PUBLIC_KEYS_JSON)

        # Enforce Cryptographic Physical Hardware Node-Locking
        payload_inst_id = (payload.get("installation_id") or "").strip()
        is_hw_valid, hw_msg = verify_hardware_fingerprint(payload_inst_id)
        if not is_hw_valid:
            # Never permit database-cloning fallback for physical hardware-bound PRATHAM-* leases.
            # Legacy non-hardware-bound identifiers remain supported only for historical/test records.
            is_hardware_bound = payload_inst_id.upper().startswith("PRATHAM-")
            legacy_match = (
                not is_hardware_bound
                and installation_setting
                and payload_inst_id == installation_setting.value
            )
            if not legacy_match:
                raise LicenseArtifactError(f"Node-Lock Mismatch: {hw_msg}")

        if (
            payload.get("product_code") != settings.LICENSE_PRODUCT_CODE
            or payload.get("company_binding") != company_binding
        ):
            raise LicenseArtifactError("License artifact does not match this product installation.")
        stage = payload.get("rollout_stage")
        if stage not in {"shadow", "enforced"}:
            raise LicenseArtifactError("License rollout stage is invalid.")
        clock_error = await _check_license_clock_checkpoint(db, institution_id)
        mode = "evaluation" if clock_error else calculate_license_mode(payload)
        return {
            "mode": mode,
            "rollout_stage": stage,
            "payload": payload,
            "installation_id": payload_inst_id or (installation_setting.value if installation_setting else current_hw_fingerprint),
            "hardware_fingerprint": current_hw_fingerprint,
            "activation_identifier": activation_setting.value if activation_setting else None,
            "error": clock_error,
        }
    except (LicenseArtifactError, json.JSONDecodeError) as exc:
        return {
            "mode": "invalid",
            "rollout_stage": configured_stage,
            "payload": None,
            "installation_id": installation_setting.value if installation_setting else current_hw_fingerprint,
            "hardware_fingerprint": current_hw_fingerprint,
            "activation_identifier": activation_setting.value if activation_setting else None,
            "error": str(exc),
        }


def _is_core_safe_read(path: str, method: str | None) -> bool:
    """Return True when the request is a read-only shell/boot lookup required on all tiers."""
    if (method or "").upper() not in {"GET", "HEAD"}:
        return False
    return any(
        path == f"/api/v1{prefix}" or path.startswith(f"/api/v1{prefix}/")
        for prefix in _CORE_SAFE_READ_PATHS
    )


def _module_for_path(path: str, method: str | None = None) -> str | None:
    if _is_core_safe_read(path, method):
        return "core"
    for prefix, module in _ROUTE_MODULES:
        if path == f"/api/v1{prefix}" or path.startswith(f"/api/v1{prefix}/"):
            return module
    return None


def _is_license_exempt_telemetry_path(path: str) -> bool:
    return path == "/api/v1/navigation" or path.startswith("/api/v1/navigation/")


def _resolve_license_module(path: str, method: str | None = None) -> str | None:
    if path == "/api/v1/license" or path.startswith("/api/v1/license/"):
        return None
    if _is_license_exempt_telemetry_path(path):
        return None
    module = _module_for_path(path, method)
    if module is None:
        raise HTTPException(status_code=423, detail="A license module policy is not configured for this API route.")
    return module


def is_module_entitled(module: str | None, entitlements: dict[str, Any] | None) -> bool:
    """Evaluate module access supporting both legacy opt-out and allowlist module policies."""
    if not module or module == "core":
        return True
    ent = entitlements if isinstance(entitlements, dict) else {}
    policy = str(ent.get("module_policy") or "").strip().lower()
    flag = ent.get(f"module.{module}")
    if policy == "allowlist":
        return flag is True
    return flag is not False


def resolve_module_lists(
    entitlements: dict[str, Any] | None,
    *,
    mode: str = "active",
    evaluation_policy: dict[str, Any] | None = None,
    company_binding: str | None = None,
) -> tuple[list[str], list[str]]:
    """Compute canonical active and locked license module lists consistently for API and UI."""
    if company_binding == "TRAINING" or mode == "trial":
        return list(_CANONICAL_LICENSE_MODULES), []

    ent = entitlements if isinstance(entitlements, dict) else {}
    policy = evaluation_policy if isinstance(evaluation_policy, dict) else _DEFAULT_EVALUATION_POLICY
    eval_locked = set(policy.get("locked_modules", [])) if mode in {"evaluation", "unactivated", "invalid"} else set()

    active: list[str] = []
    locked: list[str] = []
    for mod in _CANONICAL_LICENSE_MODULES:
        if mod != "core" and (not is_module_entitled(mod, ent) or mod in eval_locked):
            locked.append(mod)
        else:
            active.append(mod)
    return active, locked


def is_lease_module_allowed(claims: dict[str, Any] | None, module: str) -> bool:
    """Check whether verified request lease claims permit access to a given module."""
    if not claims or not module or module == "core":
        return True
    locked = claims.get("locked_modules")
    if isinstance(locked, list) and module in locked:
        return False
    active = claims.get("active_modules")
    if isinstance(active, list) and active:
        return "all" in active or module in active
    return True


def _enforce_module_entitlement(path: str, entitlements: dict, method: str | None = None) -> str | None:
    module = _resolve_license_module(path, method)
    if module and not is_module_entitled(module, entitlements):
        raise HTTPException(status_code=423, detail=f"The {module} module is not included in this license.")
    return module


async def enforce_ws_module_access(
    db: AsyncSession,
    institution_id: int,
    data_env: str,
    module_key: str,
) -> bool:
    """Enforce commercial license & module entitlement on WebSocket handshakes outside api_router."""
    if data_env == "TRAINING":
        return True
    institution = await db.get(Institution, institution_id)
    if not institution:
        return False
    context = await _load_license_context(db, institution_id, institution.code)
    mode = context.get("mode", "unactivated")
    payload = context.get("payload")
    entitlements = payload.get("entitlements", {}) if payload else {}
    if not is_module_entitled(module_key, entitlements):
        return False
    if mode in {"trial", "active", "grace"}:
        return True
    policy = payload.get("evaluation_policy") if payload else _DEFAULT_EVALUATION_POLICY
    eval_locked = set(policy.get("locked_modules", [])) if isinstance(policy, dict) else set()
    return module_key not in eval_locked


_FEE_ANALYTICS_REPORT_PATHS = (
    "/api/v1/fees/matrix",
    "/api/v1/fees/batch-monthly-matrix",
    "/api/v1/fees/month-collection-matrix",
    "/api/v1/fees/dimension-analytics",
    "/api/v1/fees/student-monthly-pivot",
    "/api/v1/fees/former-students-recovery",
    "/api/v1/finance/budgets/overview",
    "/api/v1/finance/forecasts/overview",
)


def _is_evaluation_read_allowed(request: Request, policy: dict) -> bool:
    path = request.url.path
    method = request.method.upper()
    if path.startswith("/api/v1/license/") or _is_license_exempt_telemetry_path(path):
        return True
    is_report = (
        path == "/api/v1/reports"
        or path.startswith("/api/v1/reports/")
        or (path.startswith("/api/v1/finance/budgets/") and path.endswith("/variance"))
        or any(path == p or path.startswith(f"{p}/") for p in _FEE_ANALYTICS_REPORT_PATHS)
    )
    is_export = path == "/api/v1/import-export/export" or path.endswith("/export")
    backup_roots = ("/api/v1/housekeeping/backups", "/api/v1/backup")
    is_backup = any(path == root or path.startswith(f"{root}/") for root in backup_roots)
    is_dashboard = (
        path == "/api/v1/dashboard"
        or path.startswith("/api/v1/dashboard/")
        or path == "/api/v1/fees/overview"
    )

    if is_report:
        if not policy.get("allow_reports", True):
            return False
        if method in {"GET", "HEAD"}:
            return True
        return method == "POST" and path.endswith("/generate")
    if is_export:
        return policy.get("allow_exports", True) and method in {"GET", "HEAD", "POST"}
    if is_backup:
        if not policy.get("allow_backups", True) or path.endswith("/prune"):
            return False
        return method in {"GET", "HEAD"} or (
            method == "POST" and not path.endswith("/restore")
        )
    if is_dashboard:
        return policy.get("allow_dashboard", True) and method in {"GET", "HEAD"}
    if method in {"GET", "HEAD"} and policy.get("allow_read_only_records", True):
        return True
    return False


async def enforce_license_request(
    request: Request,
    current_user: Optional[User] = Depends(get_current_user_optional),
    db: AsyncSession = Depends(get_db),
    data_environment: str = Depends(get_data_environment),
) -> None:
    # Exempt server-to-server webhooks and public shared documents from user credential requirement
    path = request.url.path
    if (
        path.endswith("/online/webhook")
        or "/communication/shared-doc/" in path
        or path.startswith("/api/v1/auth")
        or "/institutions/public" in path
    ):
        return

    if not current_user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Could not validate credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # Telemetry and navigation endpoints never trigger 423 Locked regardless of license/trial state.
    if _is_license_exempt_telemetry_path(path):
        return

    raw_institution_id = (
        request.path_params.get("institution_id")
        or request.query_params.get("institution_id")
    )
    try:
        requested_institution_id = int(raw_institution_id) if raw_institution_id else None
    except (TypeError, ValueError) as exc:
        raise HTTPException(status_code=422, detail="Institution ID must be an integer.") from exc
    institution_id = await enforce_institution_access(
        institution_id=requested_institution_id,
        data_env=data_environment,
        current_user=current_user,
        db=db,
    )
    if data_environment == "TRAINING":
        request.state.verified_lease_claims = {
            "company_binding": "TRAINING",
            "max_students": 50,
            "max_staff": 20,
            "seats": 10,
            "active_modules": ["all"],
            "installation_id": "TRAINING",
            "expires_at": "2099-12-31T23:59:59Z",
            "mode": "active",
            "rollout_stage": "shadow",
            "document_id": "TRAINING",
            "serial_number": "TRAINING",
        }
        return
    if data_environment == "ALL":
        raise HTTPException(status_code=409, detail="Select one institution; licensed data cannot be combined across institutions.")
    if institution_id is None:
        raise HTTPException(status_code=409, detail="Select an institution before using the licensed workspace.")

    institution = await db.get(Institution, institution_id)
    if not institution:
        raise HTTPException(status_code=404, detail="Institution not found.")
    context = await _load_license_context(db, institution_id, institution.code)
    request.state.license_mode = context["mode"]
    request.state.license_rollout_stage = context["rollout_stage"]

    # Rollout metadata must never bypass entitlement checks on customer installations.
    payload = context["payload"]
    entitlements = payload.get("entitlements", {}) if payload else {}
    eval_policy = payload.get("evaluation_policy") if payload else _DEFAULT_EVALUATION_POLICY
    active_modules, resolved_locked_modules = resolve_module_lists(
        entitlements,
        mode=context["mode"],
        evaluation_policy=eval_policy if isinstance(eval_policy, dict) else _DEFAULT_EVALUATION_POLICY,
    )

    # Bind tamper-proof verified Ed25519 lease claims to in-memory request state
    if payload:
        request.state.verified_lease_claims = {
            "company_binding": payload.get("company_binding"),
            "max_students": entitlements.get("max_students"),
            "max_staff": entitlements.get("max_staff"),
            "seats": entitlements.get("seats"),
            "active_modules": active_modules,
            "locked_modules": resolved_locked_modules,
            "installation_id": payload.get("installation_id"),
            "expires_at": payload.get("expires_at"),
            "mode": context["mode"],
            "rollout_stage": context["rollout_stage"],
            "document_id": payload.get("document_id"),
            "serial_number": payload.get("serial_number"),
        }
    else:
        request.state.verified_lease_claims = {
            "company_binding": None,
            "max_students": None,
            "max_staff": None,
            "seats": None,
            "active_modules": active_modules,
            "locked_modules": resolved_locked_modules,
            "installation_id": context.get("installation_id"),
            "expires_at": None,
            "mode": context.get("mode", "unactivated"),
            "rollout_stage": context.get("rollout_stage"),
            "document_id": None,
            "serial_number": None,
        }

    module = _enforce_module_entitlement(request.url.path, entitlements, request.method)
    if context["mode"] == "trial":
        trial_info = context.get("trial") or {}
        request.state.verified_lease_claims = {
            "company_binding": institution.code,
            "max_students": TRIAL_MAX_STUDENTS,
            "max_staff": TRIAL_MAX_STAFF,
            "seats": TRIAL_SEATS,
            "active_modules": ["all"],
            "locked_modules": [],
            "installation_id": context.get("installation_id"),
            "expires_at": trial_info.get("expires_at"),
            "mode": "trial",
            "rollout_stage": context["rollout_stage"],
            "document_id": None,
            "serial_number": "TRIAL-30D",
        }
        return
    if context["mode"] in {"active", "grace"}:
        return
    policy = payload.get("evaluation_policy") if payload else _DEFAULT_EVALUATION_POLICY
    if not isinstance(policy, dict):
        raise HTTPException(status_code=423, detail="License evaluation policy is invalid.")
    locked_modules = policy.get("locked_modules", [])
    if not isinstance(locked_modules, list):
        raise HTTPException(status_code=423, detail="License locked-module policy is invalid.")
    if module and module in locked_modules:
        raise HTTPException(status_code=423, detail=f"The {module} module is unavailable in Evaluation Mode.")
    if _is_evaluation_read_allowed(request, policy):
        return
    if request.url.path.startswith("/api/v1/license/"):
        return
    trial_info = context.get("trial") or {}
    if trial_info.get("trial_expired"):
        raise HTTPException(
            status_code=423,
            detail="Your 30-day free trial has ended. PrathamOne EduOS is in read-only Evaluation Mode; activate a commercial license to make changes.",
        )
    raise HTTPException(
        status_code=423,
        detail="PrathamOne EduOS is in Evaluation Mode. Activate or renew the license to make changes.",
    )


@router.get("/status")
async def get_license_status(
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
    institution_id: int = Depends(enforce_institution_access),
):
    institution = await db.get(Institution, institution_id)
    if not institution:
        raise HTTPException(status_code=404, detail="Institution not found.")
    refresh_status = await _refresh_license_if_due(db, institution_id, institution.code)
    context = await _load_license_context(db, institution_id, institution.code)
    payload = context["payload"]
    trial_info = context.get("trial") or {}
    is_trial = context["mode"] == "trial"
    serial_setting = await _get_setting(db, institution_id, _SETTING_SERIAL_NUMBER)
    registered_email_setting = await _get_setting(db, institution_id, _SETTING_REGISTERED_EMAIL)
    current_hw_fingerprint = get_machine_hardware_fingerprint()
    status_entitlements = payload.get("entitlements", {}) if payload else {}
    status_eval_policy = payload.get("evaluation_policy") if payload else _DEFAULT_EVALUATION_POLICY
    active_modules, locked_modules = resolve_module_lists(
        status_entitlements,
        mode=context["mode"],
        evaluation_policy=status_eval_policy if isinstance(status_eval_policy, dict) else _DEFAULT_EVALUATION_POLICY,
    )
    return {
        "product": settings.PRODUCT_NAME,
        "mode": context["mode"],
        "rollout_stage": context["rollout_stage"],
        "document_id": payload.get("document_id") if payload else None,
        **_license_certificate_fields(payload),
        "active_modules": active_modules,
        "locked_modules": locked_modules,
        "serial_number": payload.get("serial_number") if payload else (serial_setting.value if serial_setting else None),
        "registered_email": registered_email_setting.value if registered_email_setting else None,
        "license_model": payload.get("license_model") if payload else ("offline_trial_30d" if is_trial else None),
        "edition": payload.get("edition") if payload else ("30-Day Machine Trial" if is_trial else None),
        "expires_at": payload.get("expires_at") if payload else trial_info.get("expires_at"),
        "issued_at": payload.get("issued_at") if payload else trial_info.get("started_at"),
        "provisional": bool(payload.get("provisional", False)) if payload else False,
        "provisional_expires_at": payload.get("provisional_expires_at") if payload else None,
        "review_status": payload.get("review_status") if payload else None,
        "status_reason_code": payload.get("status_reason_code") if payload else None,
        "status_reason_message": payload.get("status_reason_message") if payload else None,
        "offline_validity_days": payload.get("offline_validity_days") if payload else (TRIAL_DURATION_DAYS if is_trial else None),
        "installation_id": context.get("installation_id") or current_hw_fingerprint,
        "hardware_fingerprint": current_hw_fingerprint,
        "refresh_status": refresh_status,
        "evaluation_policy": payload.get("evaluation_policy") if payload else None,
        "registration": _license_registration(institution, current_user),
        "trial_active": bool(trial_info.get("trial_active", False)),
        "trial_expired": bool(trial_info.get("trial_expired", False)),
        "trial_started_at": trial_info.get("started_at"),
        "trial_days_remaining": trial_info.get("days_remaining"),
        "trial_limits": {
            "max_students": TRIAL_MAX_STUDENTS,
            "max_staff": TRIAL_MAX_STAFF,
            "seats": TRIAL_SEATS,
        },
        "error": context["error"],
    }


@router.post("/trial/start")
async def start_machine_trial(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_role("admin")),
    institution_id: int | None = Query(None, ge=1),
    data_environment: str = Depends(get_data_environment),
):
    """Activate or resume a one-time 30-day offline trial strictly bound to this host machine."""
    if settings.runtime_target != "desktop":
        raise HTTPException(
            status_code=409,
            detail="Hardware-locked 30-day offline trials apply only to Desktop installations; activate a tenant subscription in Hosted mode.",
        )
    if data_environment != "PRODUCTION":
        raise HTTPException(
            status_code=409,
            detail="The 30-day machine trial applies only to the Live institution workspace.",
        )
    target_institution_id = _resolve_target_institution_id(current_user, institution_id)
    institution = await db.get(Institution, target_institution_id)
    if not institution or not institution.is_active:
        raise HTTPException(status_code=404, detail="Active institution not found.")

    context = await _load_license_context(db, target_institution_id, institution.code)
    if context.get("payload") and context.get("mode") in {"active", "grace"}:
        raise HTTPException(status_code=409, detail="A verified license is already active for this institution.")

    current_hw = get_machine_hardware_fingerprint()
    is_hw_valid, hw_msg = verify_hardware_fingerprint(current_hw)
    if not is_hw_valid:
        raise HTTPException(status_code=409, detail=f"Cannot start unique-machine trial: {hw_msg}")

    trial_setting = await _get_setting(db, target_institution_id, _SETTING_TRIAL_ARTIFACT)
    candidate_records: list[dict[str, Any]] = []
    if trial_setting and trial_setting.value:
        try:
            db_rec = verify_trial_record(json.loads(trial_setting.value))
            ok_db_hw, db_hw_msg = verify_hardware_fingerprint((db_rec.get("hardware_id") or "").strip())
            if not ok_db_hw:
                raise HTTPException(status_code=409, detail=f"Node-Lock Mismatch: {db_hw_msg}")
            candidate_records.append(db_rec)
        except (LicenseArtifactError, json.JSONDecodeError):
            pass

    for rec in read_machine_trial_anchors(current_hw):
        if rec.get("product_code") == settings.LICENSE_PRODUCT_CODE:
            candidate_records.append(rec)

    now_utc = datetime.now(timezone.utc)
    already_started = False
    if candidate_records:
        strictest = merge_strictest_trial_records(candidate_records)
        clock_error = await _check_license_clock_checkpoint(db, target_institution_id, now_utc)
        trial_eval = evaluate_machine_trial(strictest, now_utc)
        if clock_error or trial_eval["trial_expired"]:
            raise HTTPException(
                status_code=409,
                detail="This machine's 30-day free trial has already expired. Activate a commercial license or switch to Training Mode.",
            )
        strictest["last_seen_at"] = now_utc.isoformat()
        already_started = True
    else:
        strictest = build_trial_record(
            current_hw,
            settings.LICENSE_PRODUCT_CODE,
            institution.code,
            now=now_utc,
        )
        trial_eval = evaluate_machine_trial(strictest, now_utc)

    signed_env = sign_trial_record(strictest)
    write_machine_trial_anchors(signed_env, current_hw)
    await _save_setting(
        db,
        target_institution_id,
        current_user,
        _SETTING_TRIAL_ARTIFACT,
        json.dumps(signed_env, separators=(",", ":"), sort_keys=True),
        "Hardware-locked 30-day evaluation trial snapshot.",
    )
    await _save_setting(
        db,
        target_institution_id,
        current_user,
        _SETTING_INSTALLATION_ID,
        current_hw,
        "Physical machine fingerprint anchored for 30-day trial.",
    )
    await _save_setting(
        db,
        target_institution_id,
        current_user,
        _SETTING_CLOCK_CHECKPOINT,
        create_license_clock_checkpoint(target_institution_id, now_utc, settings.SECRET_KEY),
        "Protected checkpoint for detecting local system-clock rollback.",
    )
    await db.commit()

    return {
        "ok": True,
        "already_started": already_started,
        "mode": "trial",
        "license_model": "offline_trial_30d",
        "edition": "30-Day Machine Trial",
        "started_at": trial_eval["started_at"],
        "expires_at": trial_eval["expires_at"],
        "days_remaining": trial_eval["days_remaining"],
        "limits": {
            "max_students": TRIAL_MAX_STUDENTS,
            "max_staff": TRIAL_MAX_STAFF,
            "seats": TRIAL_SEATS,
        },
    }


@router.post("/activate")
async def activate_license(
    body: LicenseActivationRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_role("admin")),
    institution_id: int | None = Query(None, ge=1),
    data_environment: str = Depends(get_data_environment),
):
    if data_environment != "PRODUCTION":
        raise HTTPException(status_code=409, detail="License activation is available only for the production institution.")
    if is_sysadmin(current_user):
        target_institution_id = institution_id or current_user.institution_id
    else:
        if institution_id is not None and institution_id != current_user.institution_id:
            raise HTTPException(status_code=403, detail="Administrators can only activate a license for their own institution.")
        target_institution_id = current_user.institution_id
    if target_institution_id is None:
        raise HTTPException(status_code=400, detail="An institution must be selected for license activation.")
    institution = await db.get(Institution, target_institution_id)
    if not institution or not institution.is_active:
        raise HTTPException(status_code=404, detail="Active institution not found.")
    authority_url = settings.LICENSE_AUTHORITY_URL.strip().rstrip("/")
    if not authority_url:
        raise HTTPException(status_code=503, detail="License authority URL is not configured.")

    license_key = body.license_key.strip() if body.license_key else None
    serial_number = body.serial_number.strip().upper() if body.serial_number else None
    activation_key = body.activation_key.strip() if body.activation_key else None
    reactivation_request_id = body.reactivation_request_id.strip() if body.reactivation_request_id else None
    uses_reactivation = bool(reactivation_request_id)
    uses_activation_code = bool(serial_number or activation_key)
    uses_email_verification = bool(body.email or body.email_challenge_id or body.license_id)

    valid_modes = [uses_activation_code, uses_email_verification, bool(license_key), uses_reactivation]
    if sum(valid_modes) != 1:
        raise HTTPException(
            status_code=400,
            detail="Provide a license key, serial and activation key, verified email activation details, or a reactivation request ID.",
        )
    if uses_activation_code and (not serial_number or not activation_key):
        raise HTTPException(status_code=400, detail="Provide both serial number and activation key.")
    if uses_email_verification and (not body.email or not body.email_challenge_id or not body.license_id):
        raise HTTPException(status_code=400, detail="Provide verified email activation details.")
    if uses_email_verification and not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", body.email or ""):
        raise HTTPException(status_code=400, detail="A valid registered email is required for activation.")
    if serial_number and not _SERIAL_NUMBER_PATTERN.fullmatch(serial_number):
        raise HTTPException(status_code=400, detail="The serial number format is invalid.")
    if activation_key and not _ACTIVATION_KEY_PATTERN.fullmatch(activation_key):
        raise HTTPException(status_code=400, detail="The activation key format is invalid.")
    registration = body.registration.dict() if body.registration else None
    if uses_activation_code and registration is None:
        registration = _license_registration(institution, current_user)
    if uses_activation_code and not registration:
        raise HTTPException(status_code=400, detail="Registration details are required for an activation code.")
    if uses_activation_code and registration and (
        not (registration.get("institution_name") or "").strip()
        or not (registration.get("contact_name") or "").strip()
        or not (registration.get("phone") or "").strip()
        or not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", registration.get("contact_email") or "")
    ):
        raise HTTPException(status_code=400, detail="Provide an institution, contact name, valid email, and phone number.")

    installation_id, activation_identifier, refresh_public_key_b64 = await _prepare_installation_identity(
        db, target_institution_id, current_user,
    )
    if serial_number:
        await _save_setting(
            db, target_institution_id, current_user, _SETTING_SERIAL_NUMBER, serial_number,
            "Serial number presented for this institution license activation.",
        )
    await _save_setting(db, target_institution_id, current_user, _SETTING_REFRESH_ATTEMPTED_AT,
        datetime.now(timezone.utc).isoformat(), "Last attempted automatic signed license refresh.")
    await db.commit()

    activation_payload = {
        "product_code": settings.LICENSE_PRODUCT_CODE,
        "company_binding": institution.code,
        "installation_id": installation_id,
        "activation_identifier": activation_identifier,
        "refresh_public_key": refresh_public_key_b64,
    }
    if uses_reactivation:
        activation_payload["reactivation_request_id"] = reactivation_request_id
    elif uses_activation_code:
        activation_payload.update({
            "serial_number": serial_number,
            "activation_key": activation_key,
            "registration": registration,
        })
    elif uses_email_verification:
        activation_payload.update({
            "email": body.email.strip().lower(),
            "email_challenge_id": body.email_challenge_id,
            "license_id": body.license_id,
        })
    else:
        activation_payload["license_key"] = license_key

    try:
        activation_headers = None
        if uses_reactivation:
            reactivation_session_setting = await _get_setting(
                db, target_institution_id, _SETTING_CUSTOMER_SESSION_TOKEN
            )
            reactivation_session_token = (
                reactivation_session_setting.value
                if reactivation_session_setting and reactivation_session_setting.value
                else None
            )
            if not reactivation_session_token:
                raise HTTPException(
                    status_code=400,
                    detail="Customer sign-in is required to complete approved reactivation.",
                )
            activation_headers = {"Authorization": f"Bearer {reactivation_session_token}"}
        async with httpx.AsyncClient(timeout=httpx.Timeout(10.0, connect=5.0)) as client:
            response = await client.post(
                f"{authority_url}/api/license/activate",
                json=activation_payload,
                headers=activation_headers,
            )
    except httpx.RequestError as exc:
        logger.warning("License authority request failed: %s", exc)
        raise HTTPException(status_code=503, detail="License authority is temporarily unavailable.") from exc

    if response.status_code >= 400:
        status_code = response.status_code if response.status_code in {400, 404, 409, 429} else 503
        detail = "License authority rejected or could not process activation."
        try:
            err_data = response.json()
            if isinstance(err_data, dict) and err_data.get("detail"):
                detail = str(err_data["detail"])
            elif isinstance(err_data, dict) and err_data.get("message"):
                detail = str(err_data["message"])
        except Exception:
            pass
        raise HTTPException(status_code=status_code, detail=detail)
    try:
        response_body = response.json()
        if not isinstance(response_body, dict) or not isinstance(response_body.get("artifact"), dict):
            raise ValueError("Missing signed artifact.")
        envelope = response_body["artifact"]
        payload = verify_signed_license_artifact(envelope, settings.LICENSE_PUBLIC_KEYS_JSON)
    except (ValueError, json.JSONDecodeError) as exc:
        raise HTTPException(status_code=502, detail="License authority returned an invalid signed artifact.") from exc
    if (
        payload.get("product_code") != settings.LICENSE_PRODUCT_CODE
        or payload.get("installation_id") != installation_id
        or payload.get("activation_identifier") != activation_identifier
        or payload.get("company_binding") != institution.code
        or (serial_number and payload.get("serial_number") != serial_number)
    ):
        raise HTTPException(status_code=502, detail="Signed artifact does not match this institution installation.")

    raw_remark = response_body.get("approval_remark") or response_body.get("decision_reason")
    approval_remark = raw_remark.strip()[:240] if isinstance(raw_remark, str) and raw_remark.strip() else None
    raw_mode = response_body.get("approval_mode")
    approval_mode = raw_mode.strip()[:64] if isinstance(raw_mode, str) and raw_mode.strip() else None

    artifact_json = json.dumps(envelope, separators=(",", ":"), sort_keys=True)
    artifact_audit_note = (
        f"Signed license snapshot verified ({approval_remark})."
        if approval_remark
        else "Signed license snapshot verified using the configured public key."
    )
    await _save_setting(db, target_institution_id, current_user, _SETTING_ARTIFACT,
        artifact_json, artifact_audit_note)
    if isinstance(payload.get("serial_number"), str):
        await _save_setting(
            db, target_institution_id, current_user, _SETTING_SERIAL_NUMBER,
            payload["serial_number"], "Serial number bound to this signed license snapshot.",
        )
    await db.commit()
    registered_email = response_body.get("registered_email")
    if isinstance(registered_email, str):
        await _save_setting(
            db, target_institution_id, current_user, _SETTING_REGISTERED_EMAIL,
            registered_email, "Email verified as the license account contact.",
        )
        await db.commit()
    mode = calculate_license_mode(payload)
    return {
        "ok": True,
        "mode": mode,
        "document_id": payload["document_id"],
        "registered_email": registered_email,
        "license_model": payload["license_model"],
        "edition": payload.get("edition"),
        "expires_at": payload.get("expires_at"),
        "approval_remark": approval_remark,
        "approval_mode": approval_mode,
    }


@router.post("/email/request")
async def request_license_email_code(
    body: LicenseEmailCodeRequest,
    current_user: User = Depends(require_role("admin")),
    db: AsyncSession = Depends(get_db),
    institution_id: int | None = Query(None, ge=1),
    data_environment: str = Depends(get_data_environment),
):
    if data_environment != "PRODUCTION":
        raise HTTPException(status_code=409, detail="License email verification is available only for the production institution.")
    if is_sysadmin(current_user):
        target_institution_id = institution_id or current_user.institution_id
    else:
        if institution_id is not None and institution_id != current_user.institution_id:
            raise HTTPException(status_code=403, detail="Administrators can only manage their own institution license.")
        target_institution_id = current_user.institution_id
    if target_institution_id is None:
        raise HTTPException(status_code=400, detail="An institution must be selected.")
    institution = await db.get(Institution, target_institution_id)
    if not institution or not institution.is_active:
        raise HTTPException(status_code=404, detail="Active institution not found.")
    email = body.email.strip().lower()
    if not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", email):
        raise HTTPException(status_code=400, detail="A valid email address is required.")
    if body.purpose not in {"activation", "email_change"}:
        raise HTTPException(status_code=400, detail="Unsupported email verification purpose.")
    if body.purpose == "email_change":
        serial_number = (body.serial_number or "").strip().upper()
        if not _SERIAL_NUMBER_PATTERN.fullmatch(serial_number) or not body.target_email:
            raise HTTPException(status_code=400, detail="A valid license serial and new email address are required.")
        expected_serial = await _get_setting(db, target_institution_id, _SETTING_SERIAL_NUMBER)
        if not expected_serial or expected_serial.value != serial_number:
            raise HTTPException(status_code=409, detail="The serial number does not match this institution's license.")
        target_email = body.target_email.strip().lower()
        if not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", target_email) or target_email == email:
            raise HTTPException(status_code=400, detail="A different valid new email address is required.")
    else:
        serial_number = None
        target_email = None

    authority_url = settings.LICENSE_AUTHORITY_URL.strip().rstrip("/")
    if not authority_url:
        raise HTTPException(status_code=503, detail="License authority URL is not configured.")
    request_payload = {
        "purpose": body.purpose,
        "email": email,
        "target_email": target_email,
        "serial_number": serial_number,
        "product_code": settings.LICENSE_PRODUCT_CODE,
        "company_binding": institution.code,
    }
    try:
        async with httpx.AsyncClient(timeout=httpx.Timeout(10.0, connect=5.0)) as client:
            response = await client.post(f"{authority_url}/api/license/email/request", json=request_payload)
    except httpx.RequestError as exc:
        logger.warning("License email verification request failed: %s", exc)
        raise HTTPException(status_code=503, detail="License authority is temporarily unavailable.") from exc
    if response.status_code >= 400:
        raise HTTPException(status_code=503, detail="License authority could not process email verification.")
    try:
        response_body = response.json()
    except ValueError as exc:
        raise HTTPException(status_code=502, detail="License authority returned an invalid verification response.") from exc
    return {
        "ok": True,
        "challenge_id": response_body.get("challenge_id"),
        "message": response_body.get("message"),
    }


@router.post("/email/verify")
async def verify_license_email_code(
    body: LicenseEmailCodeVerificationRequest,
    current_user: User = Depends(require_role("admin")),
    db: AsyncSession = Depends(get_db),
    institution_id: int | None = Query(None, ge=1),
    data_environment: str = Depends(get_data_environment),
):
    if data_environment != "PRODUCTION":
        raise HTTPException(status_code=409, detail="License email verification is available only for the production institution.")
    if is_sysadmin(current_user):
        target_institution_id = institution_id or current_user.institution_id
    else:
        if institution_id is not None and institution_id != current_user.institution_id:
            raise HTTPException(status_code=403, detail="Administrators can only manage their own institution license.")
        target_institution_id = current_user.institution_id
    if target_institution_id is None:
        raise HTTPException(status_code=400, detail="An institution must be selected.")
    institution = await db.get(Institution, target_institution_id)
    if not institution or not institution.is_active:
        raise HTTPException(status_code=404, detail="Active institution not found.")
    authority_url = settings.LICENSE_AUTHORITY_URL.strip().rstrip("/")
    if not authority_url:
        raise HTTPException(status_code=503, detail="License authority URL is not configured.")
    try:
        async with httpx.AsyncClient(timeout=httpx.Timeout(10.0, connect=5.0)) as client:
            response = await client.post(
                f"{authority_url}/api/license/email/verify",
                json={"challenge_id": body.challenge_id, "code": body.code},
            )
    except httpx.RequestError as exc:
        logger.warning("License email verification failed: %s", exc)
        raise HTTPException(status_code=503, detail="License authority is temporarily unavailable.") from exc
    if response.status_code >= 400:
        raise HTTPException(status_code=400, detail="The email verification code is invalid or expired.")
    try:
        response_body = response.json()
    except ValueError as exc:
        raise HTTPException(status_code=502, detail="License authority returned an invalid verification response.") from exc
    if response_body.get("stage") == "complete" and isinstance(response_body.get("registered_email"), str):
        await _save_setting(
            db, target_institution_id, current_user, _SETTING_REGISTERED_EMAIL,
            response_body["registered_email"], "Email verified as the license account contact.",
        )
        await db.commit()
    return response_body


@router.post("/deactivate")
async def deactivate_license(
    current_user: User = Depends(require_role("admin")),
    db: AsyncSession = Depends(get_db),
    institution_id: int | None = Query(None, ge=1),
    data_environment: str = Depends(get_data_environment),
):
    if data_environment != "PRODUCTION":
        raise HTTPException(status_code=409, detail="License deactivation is available only for the production institution.")
    if is_sysadmin(current_user):
        target_institution_id = institution_id or current_user.institution_id
    else:
        if institution_id is not None and institution_id != current_user.institution_id:
            raise HTTPException(status_code=403, detail="Administrators can only deactivate their own institution license.")
        target_institution_id = current_user.institution_id
    if target_institution_id is None:
        raise HTTPException(status_code=400, detail="An institution must be selected.")
    institution = await db.get(Institution, target_institution_id)
    if not institution or not institution.is_active:
        raise HTTPException(status_code=404, detail="Active institution not found.")
    context = await _load_license_context(db, target_institution_id, institution.code)
    payload = context["payload"]
    if not payload:
        raise HTTPException(status_code=409, detail="A verified active license is required for deactivation.")
    installation_setting = await _get_setting(db, target_institution_id, _SETTING_INSTALLATION_ID)
    activation_setting = await _get_setting(db, target_institution_id, _SETTING_ACTIVATION_ID)
    refresh_key_setting = await _get_setting(db, target_institution_id, _SETTING_REFRESH_PRIVATE_KEY)
    if not installation_setting or not activation_setting or not refresh_key_setting or not refresh_key_setting.value:
        raise HTTPException(status_code=409, detail="Installation management credentials are not available.")
    try:
        private_key = decrypt_refresh_private_key(
            refresh_key_setting.value, settings.SECRET_KEY, target_institution_id,
        )
    except LicenseArtifactError as exc:
        raise HTTPException(status_code=409, detail="Installation management credentials cannot be verified.") from exc
    authority_url = settings.LICENSE_AUTHORITY_URL.strip().rstrip("/")
    if not authority_url:
        raise HTTPException(status_code=503, detail="License authority URL is not configured.")
    timestamp = int(time.time() * 1000)
    nonce = str(uuid4())
    signature = sign_license_management_request(
        private_key,
        "deactivate",
        settings.LICENSE_PRODUCT_CODE,
        institution.code,
        installation_setting.value,
        activation_setting.value,
        timestamp,
        nonce,
    )
    try:
        async with httpx.AsyncClient(timeout=httpx.Timeout(10.0, connect=5.0)) as client:
            response = await client.post(
                f"{authority_url}/api/license/manage",
                json={
                    "action": "deactivate",
                    "product_code": settings.LICENSE_PRODUCT_CODE,
                    "company_binding": institution.code,
                    "installation_id": installation_setting.value,
                    "activation_identifier": activation_setting.value,
                    "timestamp": timestamp,
                    "nonce": nonce,
                    "signature": signature,
                },
            )
    except httpx.RequestError as exc:
        logger.warning("License deactivation request failed: %s", exc)
        raise HTTPException(status_code=503, detail="License authority is temporarily unavailable; this installation remains activated.") from exc
    if response.status_code == 429:
        try:
            response_body = response.json()
        except ValueError:
            response_body = {}
        detail = response_body.get("error") if isinstance(response_body, dict) else None
        raise HTTPException(
            status_code=429,
            detail=detail if isinstance(detail, str) else "License transfer is temporarily rate-limited.",
        )
    if response.status_code >= 400:
        raise HTTPException(status_code=409, detail="License authority rejected the deactivation request.")

    for key, description in (
        (_SETTING_ARTIFACT, "Cleared after verified online license deactivation."),
        (_SETTING_INSTALLATION_ID, "Cleared after verified online license deactivation."),
        (_SETTING_ACTIVATION_ID, "Cleared after verified online license deactivation."),
        (_SETTING_REFRESH_PRIVATE_KEY, "Cleared after verified online license deactivation."),
        (_SETTING_REFRESH_ATTEMPTED_AT, "Cleared after verified online license deactivation."),
        (_SETTING_CLOCK_CHECKPOINT, "Cleared after verified online license deactivation."),
    ):
        await _save_setting(db, target_institution_id, current_user, key, "", description)
    await db.commit()
    return {"ok": True, "deactivated": True}


@router.post("/offline-request")
async def create_offline_activation_request(
    body: OfflineActivationRequest,
    current_user: User = Depends(require_role("admin")),
    db: AsyncSession = Depends(get_db),
    institution_id: int | None = Query(None, ge=1),
    data_environment: str = Depends(get_data_environment),
):
    if data_environment != "PRODUCTION":
        raise HTTPException(status_code=409, detail="Offline license activation is available only for the production institution.")
    if is_sysadmin(current_user):
        target_institution_id = institution_id or current_user.institution_id
    else:
        if institution_id is not None and institution_id != current_user.institution_id:
            raise HTTPException(status_code=403, detail="Administrators can only activate a license for their own institution.")
        target_institution_id = current_user.institution_id
    if target_institution_id is None:
        raise HTTPException(status_code=400, detail="An institution must be selected for license activation.")
    institution = await db.get(Institution, target_institution_id)
    if not institution or not institution.is_active:
        raise HTTPException(status_code=404, detail="Active institution not found.")

    serial_number = body.serial_number.strip().upper()
    if not _SERIAL_NUMBER_PATTERN.fullmatch(serial_number):
        raise HTTPException(status_code=400, detail="The serial number format is invalid.")
    registration = body.registration.dict()
    if (
        not registration["institution_name"].strip()
        or not registration["contact_name"].strip()
        or not registration["phone"].strip()
        or not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", registration["contact_email"])
    ):
        raise HTTPException(status_code=400, detail="Provide an institution, contact name, valid email, and phone number.")
    installation_id, activation_identifier, public_key = await _prepare_installation_identity(
        db, target_institution_id, current_user,
    )
    await _save_setting(
        db, target_institution_id, current_user, _SETTING_SERIAL_NUMBER, serial_number,
        "Serial number presented for this institution license activation.",
    )
    await _save_setting(
        db, target_institution_id, current_user, _SETTING_REFRESH_ATTEMPTED_AT,
        datetime.now(timezone.utc).isoformat(), "Last attempted automatic signed license refresh.",
    )
    await db.commit()
    return {
        "schema_version": 1,
        "request_type": "prathamone-offline-activation-request",
        "serial_number": serial_number,
        "product_code": settings.LICENSE_PRODUCT_CODE,
        "company_binding": institution.code,
        "installation_id": installation_id,
        "activation_identifier": activation_identifier,
        "refresh_public_key": public_key,
        "registration": registration,
    }


@router.post("/offline-import")
async def import_offline_activation_artifact(
    body: OfflineArtifactImportRequest,
    current_user: User = Depends(require_role("admin")),
    db: AsyncSession = Depends(get_db),
    institution_id: int | None = Query(None, ge=1),
    data_environment: str = Depends(get_data_environment),
):
    if data_environment != "PRODUCTION":
        raise HTTPException(status_code=409, detail="Offline license activation is available only for the production institution.")
    if is_sysadmin(current_user):
        target_institution_id = institution_id or current_user.institution_id
    else:
        if institution_id is not None and institution_id != current_user.institution_id:
            raise HTTPException(status_code=403, detail="Administrators can only activate a license for their own institution.")
        target_institution_id = current_user.institution_id
    if target_institution_id is None:
        raise HTTPException(status_code=400, detail="An institution must be selected for license activation.")
    institution = await db.get(Institution, target_institution_id)
    if not institution or not institution.is_active:
        raise HTTPException(status_code=404, detail="Active institution not found.")

    installation_setting = await _get_setting(db, target_institution_id, _SETTING_INSTALLATION_ID)
    activation_setting = await _get_setting(db, target_institution_id, _SETTING_ACTIVATION_ID)
    serial_setting = await _get_setting(db, target_institution_id, _SETTING_SERIAL_NUMBER)
    if not installation_setting or not activation_setting or not serial_setting:
        raise HTTPException(status_code=409, detail="Create an offline activation request for this serial number first.")
    try:
        payload = verify_signed_license_artifact(body.artifact, settings.LICENSE_PUBLIC_KEYS_JSON)
        if (
            payload.get("product_code") != settings.LICENSE_PRODUCT_CODE
            or payload.get("installation_id") != installation_setting.value
            or payload.get("activation_identifier") != activation_setting.value
            or payload.get("company_binding") != institution.code
            or payload.get("serial_number") != serial_setting.value
        ):
            raise LicenseArtifactError("Signed artifact does not match this offline activation request.")
        mode = calculate_license_mode(payload)
        if mode == "evaluation":
            raise LicenseArtifactError("Signed artifact is expired or outside its offline validity window.")
    except LicenseArtifactError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    artifact_json = json.dumps(body.artifact, separators=(",", ":"), sort_keys=True)
    await _save_setting(
        db, target_institution_id, current_user, _SETTING_ARTIFACT, artifact_json,
        "Offline signed license snapshot verified using the configured public key.",
    )
    await db.commit()
    return {
        "ok": True,
        "mode": mode,
        "document_id": payload["document_id"],
        "license_model": payload["license_model"],
        "edition": payload.get("edition"),
        "expires_at": payload.get("expires_at"),
    }


def _resolve_target_institution_id(current_user: User, institution_id: int | None) -> int:
    if is_sysadmin(current_user):
        target_institution_id = institution_id or current_user.institution_id
    else:
        if institution_id is not None and institution_id != current_user.institution_id:
            raise HTTPException(status_code=403, detail="Administrators can only manage their own institution license.")
        target_institution_id = current_user.institution_id
    if target_institution_id is None:
        raise HTTPException(status_code=400, detail="An institution must be selected.")
    return target_institution_id


@router.post("/customer/login")
async def customer_login(
    body: CustomerLoginRequest,
    current_user: User = Depends(require_role("admin")),
    db: AsyncSession = Depends(get_db),
    institution_id: int | None = Query(None, ge=1),
    data_environment: str = Depends(get_data_environment),
):
    """Workflow Step 1: Customer signs in with existing PrathamOne account email and password using POST /api/login.
    No OTP. Does not save password; stores session token in secure credential storage.
    """
    if data_environment != "PRODUCTION":
        raise HTTPException(status_code=409, detail="Customer license reactivation is available only for the production institution.")
    target_institution_id = _resolve_target_institution_id(current_user, institution_id)
    institution = await db.get(Institution, target_institution_id)
    if not institution or not institution.is_active:
        raise HTTPException(status_code=404, detail="Active institution not found.")

    authority_url = settings.LICENSE_AUTHORITY_URL.strip().rstrip("/")
    if not authority_url:
        raise HTTPException(status_code=503, detail="License authority URL is not configured.")

    try:
        login_res = await customer_account_login(authority_url, body.email, body.password)
    except LicenseReactivationError as exc:
        # Upstream license-authority credential failure must not return 401 and log out the PrathamOne session.
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    session_token = login_res["session_token"]
    # Store session token in secure credential storage (is_secret=True, redacted from audit logs)
    await _save_setting(
        db, target_institution_id, current_user, _SETTING_CUSTOMER_SESSION_TOKEN, session_token,
        "Customer account session token stored in secure credential storage.",
    )
    await _save_setting(
        db, target_institution_id, current_user, _SETTING_REGISTERED_EMAIL, login_res["email"],
        "Customer account email verified via login.",
    )
    await db.commit()

    return {
        "ok": True,
        "session_token": session_token,
        "email": login_res["email"],
    }


@router.get("/customer/reactivations")
async def customer_reactivations(
    request: Request,
    current_user: User = Depends(require_role("admin")),
    db: AsyncSession = Depends(get_db),
    institution_id: int | None = Query(None, ge=1),
    data_environment: str = Depends(get_data_environment),
):
    """Workflow Step 2: With the authenticated session, call GET /api/license/reactivations to select an eligible license."""
    if data_environment != "PRODUCTION":
        raise HTTPException(status_code=409, detail="Customer license reactivation is available only for the production institution.")
    target_institution_id = _resolve_target_institution_id(current_user, institution_id)

    authority_url = settings.LICENSE_AUTHORITY_URL.strip().rstrip("/")
    if not authority_url:
        raise HTTPException(status_code=503, detail="License authority URL is not configured.")

    session_token = request.headers.get("x-license-session")
    if not session_token:
        token_setting = await _get_setting(db, target_institution_id, _SETTING_CUSTOMER_SESSION_TOKEN)
        session_token = token_setting.value if token_setting else None

    if not session_token:
        raise HTTPException(status_code=400, detail="Sign in with your PrathamOne customer account first.")

    try:
        licenses = await customer_get_reactivations(authority_url, session_token)
    except LicenseReactivationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    return {
        "ok": True,
        "licenses": licenses,
    }


@router.post("/customer/request")
@router.post("/customer/reactivations")
async def customer_reactivation_request(
    body: CustomerReactivationRequest,
    request: Request,
    current_user: User = Depends(require_role("admin")),
    db: AsyncSession = Depends(get_db),
    institution_id: int | None = Query(None, ge=1),
    data_environment: str = Depends(get_data_environment),
):
    """Workflow Steps 3 & 4:
    Reuse or create persistent installation ID, activation ID, and Ed25519 refresh-key pair. Keep private key local.
    POST /api/license/reactivations with license_id, installation_id, activation_identifier, and refresh_public_key.
    """
    if data_environment != "PRODUCTION":
        raise HTTPException(status_code=409, detail="Customer license reactivation is available only for the production institution.")
    target_institution_id = _resolve_target_institution_id(current_user, institution_id)
    institution = await db.get(Institution, target_institution_id)
    if not institution or not institution.is_active:
        raise HTTPException(status_code=404, detail="Active institution not found.")

    authority_url = settings.LICENSE_AUTHORITY_URL.strip().rstrip("/")
    if not authority_url:
        raise HTTPException(status_code=503, detail="License authority URL is not configured.")

    session_token = body.session_token or request.headers.get("x-license-session")
    if not session_token:
        token_setting = await _get_setting(db, target_institution_id, _SETTING_CUSTOMER_SESSION_TOKEN)
        session_token = token_setting.value if token_setting else None

    if not session_token:
        raise HTTPException(status_code=400, detail="Sign in with your PrathamOne customer account first.")

    # Persistent installation identity - private key stays encrypted on installation, never sent to server
    installation_id, activation_identifier, refresh_public_key_b64 = await _prepare_installation_identity(
        db, target_institution_id, current_user,
    )

    try:
        req_res = await customer_create_reactivation_request(
            authority_url=authority_url,
            session_token=session_token,
            license_id=body.license_id,
            installation_id=installation_id,
            activation_identifier=activation_identifier,
            refresh_public_key=refresh_public_key_b64,
            surrender_confirmed=body.surrender_confirmed,
            surrender_reason=body.surrender_reason,
            surrendered_activation_id=body.surrendered_activation_id,
        )
    except LicenseReactivationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    return {
        "ok": True,
        "id": req_res["id"],
        "status": req_res["status"],
        "registered_phone": req_res.get("registered_phone"),
        "message": req_res.get("message"),
        "decision_reason": req_res.get("decision_reason"),
        "auto_approved": req_res.get("auto_approved"),
        "auto_approval_mode": req_res.get("auto_approval_mode"),
    }


@router.get("/customer/request/{request_id}")
@router.get("/customer/reactivations/{request_id}")
async def customer_reactivation_poll(
    request_id: str,
    request: Request,
    current_user: User = Depends(require_role("admin")),
    db: AsyncSession = Depends(get_db),
    institution_id: int | None = Query(None, ge=1),
    data_environment: str = Depends(get_data_environment),
):
    """Workflow Step 5 (polling): Poll GET /api/license/reactivations/<id> while pending."""
    if data_environment != "PRODUCTION":
        raise HTTPException(status_code=409, detail="Customer license reactivation is available only for the production institution.")
    target_institution_id = _resolve_target_institution_id(current_user, institution_id)

    authority_url = settings.LICENSE_AUTHORITY_URL.strip().rstrip("/")
    if not authority_url:
        raise HTTPException(status_code=503, detail="License authority URL is not configured.")

    session_token = request.headers.get("x-license-session")
    if not session_token:
        token_setting = await _get_setting(db, target_institution_id, _SETTING_CUSTOMER_SESSION_TOKEN)
        session_token = token_setting.value if token_setting else None

    if not session_token:
        raise HTTPException(status_code=400, detail="Sign in with your PrathamOne customer account first.")

    try:
        poll_res = await customer_poll_reactivation_status(
            authority_url=authority_url,
            session_token=session_token,
            request_id=request_id,
        )
    except LicenseReactivationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    return {
        "ok": True,
        "id": poll_res["id"],
        "status": poll_res["status"],
        "registered_phone": poll_res.get("registered_phone"),
        "message": poll_res.get("message"),
        "decision_reason": poll_res.get("decision_reason"),
    }


@router.post("/customer/activate")
async def customer_reactivation_activate(
    body: CustomerReactivationActivateRequest,
    current_user: User = Depends(require_role("admin")),
    db: AsyncSession = Depends(get_db),
    institution_id: int | None = Query(None, ge=1),
    data_environment: str = Depends(get_data_environment),
):
    """Workflow Steps 5 & 6:
    POST /api/license/activate with { "reactivation_request_id": "<id>" }.
    Verifies and imports returned artifact using existing Ed25519 verification path.
    """
    return await activate_license(
        body=LicenseActivationRequest(reactivation_request_id=body.reactivation_request_id),
        db=db,
        current_user=current_user,
        institution_id=institution_id,
        data_environment=data_environment,
    )
