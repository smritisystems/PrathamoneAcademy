# /**
#  * @file        branch_rollup_service.py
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
#  * @created     2026-12-03
#  * @updated     2026-12-03
#  *
#  * @description Zero-PII multi-branch KPI digest computation, satellite sync ingest, HMAC-signed Director Hub auto-push, and rollup aggregation service.
#  */

import asyncio
import base64
import hashlib
import hmac
import json
import logging
import os
from datetime import date, datetime, timedelta, timezone
from typing import Any, Dict, List, Optional

import httpx
from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from sqlalchemy import and_, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.models.attendance import Attendance
from app.models.fee import FeeInvoice
from app.models.institution import BranchDigestSnapshot, Institution, InstitutionBranch
from app.models.payment import Payment
from app.models.settings import InstitutionSetting
from app.models.student import Student
from app.models.user import User
from app.services.housekeeping_service import HousekeepingService

logger = logging.getLogger(__name__)
_BRANCH_ROLLUP_CATEGORY = "branch_rollup"
_HUB_SECRET_PREFIX = "bhs1."


def _round_money(val: Any) -> float:
    try:
        return round(float(val or 0.0), 2)
    except (TypeError, ValueError):
        return 0.0


async def compute_local_branch_digest(db: AsyncSession, institution_id: int) -> Dict[str, Any]:
    """Compute aggregate operational & fee KPIs for this branch without exposing raw student PII."""
    inst = await db.get(Institution, institution_id)
    branches_res = await db.execute(
        select(InstitutionBranch)
        .where(InstitutionBranch.institution_id == institution_id, InstitutionBranch.is_active == True)
        .order_by(InstitutionBranch.is_main_branch.desc(), InstitutionBranch.id.asc())
    )
    branches = list(branches_res.scalars().all())
    main_branch = next((b for b in branches if b.is_main_branch), branches[0] if branches else None)

    branch_code = (main_branch.branch_code if main_branch else (inst.code if inst else f"INST-{institution_id}")).strip().upper()
    branch_name = main_branch.branch_name if main_branch else (inst.name if inst else f"Campus #{institution_id}")
    city = main_branch.city if main_branch else (inst.city if inst else None)

    today_dt = date.today()
    thirty_days_ago = today_dt - timedelta(days=30)

    active_students = int(
        (
            await db.execute(
                select(func.count(Student.id)).where(
                    Student.institution_id == institution_id,
                    Student.is_active == True,
                    Student.is_demo == False,
                )
            )
        ).scalar_one()
        or 0
    )

    new_admissions_30d = int(
        (
            await db.execute(
                select(func.count(Student.id)).where(
                    Student.institution_id == institution_id,
                    Student.is_demo == False,
                    Student.admission_date >= thirty_days_ago,
                )
            )
        ).scalar_one()
        or 0
    )

    total_fees_collected = _round_money(
        (
            await db.execute(
                select(func.coalesce(func.sum(Payment.amount), 0))
                .select_from(Payment)
                .join(Student, Payment.student_id == Student.id)
                .where(
                    Student.institution_id == institution_id,
                    Student.is_demo == False,
                    Payment.is_demo == False,
                    Payment.status.in_(["posted", "completed", "approved"]),
                )
            )
        ).scalar_one()
    )

    total_fees_pending = _round_money(
        (
            await db.execute(
                select(func.coalesce(func.sum(FeeInvoice.outstanding_amount), 0))
                .select_from(FeeInvoice)
                .join(Student, FeeInvoice.student_id == Student.id)
                .where(
                    Student.institution_id == institution_id,
                    Student.is_demo == False,
                    FeeInvoice.outstanding_amount > 0,
                )
            )
        ).scalar_one()
    )

    att_total = int(
        (
            await db.execute(
                select(func.count(Attendance.id))
                .select_from(Attendance)
                .join(Student, Attendance.student_id == Student.id)
                .where(
                    Student.institution_id == institution_id,
                    Student.is_demo == False,
                    Attendance.date == today_dt,
                )
            )
        ).scalar_one()
        or 0
    )
    att_present = int(
        (
            await db.execute(
                select(func.count(Attendance.id))
                .select_from(Attendance)
                .join(Student, Attendance.student_id == Student.id)
                .where(
                    Student.institution_id == institution_id,
                    Student.is_demo == False,
                    Attendance.date == today_dt,
                    Attendance.status.in_(["present", "late", "PRESENT", "LATE"]),
                )
            )
        ).scalar_one()
        or 0
    )
    today_attendance_pct = round((att_present / att_total) * 100.0, 1) if att_total > 0 else 0.0

    active_staff = int(
        (
            await db.execute(
                select(func.count(User.id)).where(
                    User.institution_id == institution_id,
                    User.is_active == True,
                )
            )
        ).scalar_one()
        or 0
    )

    backups = HousekeepingService.list_backups()
    latest_bk = backups[0] if backups else None
    last_backup_at = str(latest_bk.get("created_at")) if latest_bk and latest_bk.get("created_at") else None

    return {
        "institution_id": institution_id,
        "branch_id": main_branch.id if main_branch else None,
        "branch_code": branch_code,
        "branch_name": branch_name,
        "city": city,
        "sync_source": "local_compute",
        "as_of_date": today_dt.isoformat(),
        "active_students": active_students,
        "new_admissions_30d": new_admissions_30d,
        "total_fees_collected": total_fees_collected,
        "total_fees_pending": total_fees_pending,
        "today_attendance_pct": today_attendance_pct,
        "active_staff": active_staff,
        "last_backup_at": last_backup_at,
    }


def _serialize_digest(row: BranchDigestSnapshot) -> Dict[str, Any]:
    now_utc = datetime.now(timezone.utc)
    synced_at = row.synced_at
    if synced_at and synced_at.tzinfo is None:
        synced_at = synced_at.replace(tzinfo=timezone.utc)
    stale = True if not synced_at else (now_utc - synced_at) > timedelta(hours=24)
    return {
        "id": row.id,
        "institution_id": row.institution_id,
        "branch_id": row.branch_id,
        "branch_code": row.branch_code,
        "branch_name": row.branch_name,
        "city": row.city,
        "sync_source": row.sync_source,
        "as_of_date": row.as_of_date,
        "active_students": row.active_students,
        "new_admissions_30d": row.new_admissions_30d,
        "total_fees_collected": _round_money(row.total_fees_collected),
        "total_fees_pending": _round_money(row.total_fees_pending),
        "today_attendance_pct": round(float(row.today_attendance_pct or 0.0), 1),
        "active_staff": row.active_staff,
        "last_backup_at": row.last_backup_at,
        "synced_at": synced_at.isoformat() if synced_at else None,
        "status": "stale" if stale else "synced",
    }


async def upsert_branch_digest(
    db: AsyncSession,
    institution_id: int,
    payload: Dict[str, Any],
) -> Dict[str, Any]:
    """Store or update an aggregate branch KPI snapshot from local computation or a satellite center."""
    branch_code = str(payload.get("branch_code") or "").strip().upper()
    if not branch_code:
        raise ValueError("branch_code is required for branch digest sync.")

    branch_res = await db.execute(
        select(InstitutionBranch).where(
            and_(
                InstitutionBranch.institution_id == institution_id,
                InstitutionBranch.branch_code == branch_code,
            )
        )
    )
    matched_branch = branch_res.scalar_one_or_none()

    existing_res = await db.execute(
        select(BranchDigestSnapshot).where(
            and_(
                BranchDigestSnapshot.institution_id == institution_id,
                BranchDigestSnapshot.branch_code == branch_code,
            )
        )
    )
    snap = existing_res.scalar_one_or_none()
    now_utc = datetime.now(timezone.utc)

    if snap is None:
        snap = BranchDigestSnapshot(
            institution_id=institution_id,
            branch_id=matched_branch.id if matched_branch else payload.get("branch_id"),
            branch_code=branch_code,
            branch_name=str(payload.get("branch_name") or (matched_branch.branch_name if matched_branch else branch_code))[:150],
            city=(str(payload.get("city") or (matched_branch.city if matched_branch else ""))[:100] or None),
            sync_source=str(payload.get("sync_source") or "remote_digest")[:30],
            as_of_date=str(payload.get("as_of_date") or date.today().isoformat())[:20],
            active_students=max(0, int(payload.get("active_students") or 0)),
            new_admissions_30d=max(0, int(payload.get("new_admissions_30d") or 0)),
            total_fees_collected=max(0.0, _round_money(payload.get("total_fees_collected"))),
            total_fees_pending=max(0.0, _round_money(payload.get("total_fees_pending"))),
            today_attendance_pct=min(100.0, max(0.0, float(payload.get("today_attendance_pct") or 0.0))),
            active_staff=max(0, int(payload.get("active_staff") or 0)),
            last_backup_at=(str(payload["last_backup_at"])[:64] if payload.get("last_backup_at") else None),
            synced_at=now_utc,
        )
        db.add(snap)
    else:
        if matched_branch:
            snap.branch_id = matched_branch.id
        snap.branch_name = str(payload.get("branch_name") or snap.branch_name)[:150]
        if payload.get("city") is not None:
            snap.city = str(payload.get("city") or "")[:100] or None
        snap.sync_source = str(payload.get("sync_source") or snap.sync_source)[:30]
        snap.as_of_date = str(payload.get("as_of_date") or date.today().isoformat())[:20]
        snap.active_students = max(0, int(payload.get("active_students") or 0))
        snap.new_admissions_30d = max(0, int(payload.get("new_admissions_30d") or 0))
        snap.total_fees_collected = max(0.0, _round_money(payload.get("total_fees_collected")))
        snap.total_fees_pending = max(0.0, _round_money(payload.get("total_fees_pending")))
        snap.today_attendance_pct = min(100.0, max(0.0, float(payload.get("today_attendance_pct") or 0.0)))
        snap.active_staff = max(0, int(payload.get("active_staff") or 0))
        snap.last_backup_at = str(payload["last_backup_at"])[:64] if payload.get("last_backup_at") else snap.last_backup_at
        snap.synced_at = now_utc

    await db.commit()
    await db.refresh(snap)
    return _serialize_digest(snap)


async def sync_local_branch_digest(db: AsyncSession, institution_id: int) -> Dict[str, Any]:
    """Compute live KPIs on the current server and store its snapshot into branch_digest_snapshots."""
    digest = await compute_local_branch_digest(db, institution_id)
    return await upsert_branch_digest(db, institution_id, digest)


async def get_director_branch_rollup(db: AsyncSession, institution_id: int) -> Dict[str, Any]:
    """Aggregate configured branches and synced satellite branch digests for Director visibility."""
    # Ensure this branch's own live digest is computed cleanly
    local_digest = await compute_local_branch_digest(db, institution_id)

    branches_res = await db.execute(
        select(InstitutionBranch)
        .where(InstitutionBranch.institution_id == institution_id, InstitutionBranch.is_active == True)
        .order_by(InstitutionBranch.is_main_branch.desc(), InstitutionBranch.id.asc())
    )
    configured_branches = list(branches_res.scalars().all())

    snaps_res = await db.execute(
        select(BranchDigestSnapshot)
        .where(BranchDigestSnapshot.institution_id == institution_id)
        .order_by(BranchDigestSnapshot.branch_code.asc())
    )
    snap_by_code = {s.branch_code.upper(): _serialize_digest(s) for s in snaps_res.scalars().all()}

    # Overlay live compute for main branch if matching code
    local_code = local_digest["branch_code"].upper()
    if local_code not in snap_by_code:
        snap_by_code[local_code] = {
            **local_digest,
            "synced_at": datetime.now(timezone.utc).isoformat(),
            "status": "live",
        }
    else:
        # Preserve freshness of local compute without extra write on GET
        if snap_by_code[local_code].get("sync_source") == "local_compute":
            snap_by_code[local_code] = {
                **local_digest,
                "id": snap_by_code[local_code].get("id"),
                "synced_at": datetime.now(timezone.utc).isoformat(),
                "status": "live",
            }

    # Include any configured branches not yet synced so director sees sync_pending clearly
    for br in configured_branches:
        b_code = br.branch_code.upper()
        if b_code not in snap_by_code:
            snap_by_code[b_code] = {
                "id": None,
                "institution_id": institution_id,
                "branch_id": br.id,
                "branch_code": b_code,
                "branch_name": br.branch_name,
                "city": br.city,
                "sync_source": "awaiting_digest",
                "as_of_date": date.today().isoformat(),
                "active_students": 0,
                "new_admissions_30d": 0,
                "total_fees_collected": 0.0,
                "total_fees_pending": 0.0,
                "today_attendance_pct": 0.0,
                "active_staff": 0,
                "last_backup_at": None,
                "synced_at": None,
                "status": "pending_sync",
            }

    rows: List[Dict[str, Any]] = list(snap_by_code.values())
    synced_rows = [r for r in rows if r["status"] in ("live", "synced")]
    att_values = [r["today_attendance_pct"] for r in synced_rows if r["active_students"] > 0]

    return {
        "institution_id": institution_id,
        "local_digest": local_digest,
        "summary": {
            "total_branches": len(rows),
            "synced_branches": len(synced_rows),
            "total_active_students": sum(r["active_students"] for r in rows),
            "total_new_admissions_30d": sum(r["new_admissions_30d"] for r in rows),
            "total_fees_collected": _round_money(sum(r["total_fees_collected"] for r in rows)),
            "total_fees_pending": _round_money(sum(r["total_fees_pending"] for r in rows)),
            "avg_attendance_pct": round(sum(att_values) / len(att_values), 1) if att_values else 0.0,
            "total_active_staff": sum(r["active_staff"] for r in rows),
        },
        "branches": rows,
    }


def sign_branch_digest_payload(payload_bytes: bytes, secret: str) -> str:
    """Create canonical HMAC-SHA256 hex signature over a branch KPI digest body."""
    return hmac.new(secret.encode("utf-8"), payload_bytes, hashlib.sha256).hexdigest()


def verify_branch_digest_signature(payload_bytes: bytes, secret: str, signature: str) -> bool:
    """Verify HMAC-SHA256 branch digest signature using constant-time comparison."""
    if not secret or not signature:
        return False
    expected = sign_branch_digest_payload(payload_bytes, secret)
    cleaned_sig = signature.strip().lower().removeprefix("sha256=")
    return hmac.compare_digest(expected.lower(), cleaned_sig)


async def _upsert_rollup_setting(
    db: AsyncSession,
    institution_id: int,
    key: str,
    value: Optional[str],
    *,
    data_type: str = "string",
    is_secret: bool = False,
    actor_id: Optional[int] = None,
) -> None:
    res = await db.execute(
        select(InstitutionSetting).where(
            and_(
                InstitutionSetting.institution_id == institution_id,
                InstitutionSetting.key == key,
            )
        )
    )
    row = res.scalar_one_or_none()
    if row is None:
        row = InstitutionSetting(
            institution_id=institution_id,
            category=_BRANCH_ROLLUP_CATEGORY,
            key=key,
            value=value,
            data_type=data_type,
            is_secret=is_secret,
            scope="institute",
            updated_by_id=actor_id,
        )
        db.add(row)
    else:
        row.category = _BRANCH_ROLLUP_CATEGORY
        row.value = value
        row.data_type = data_type
        row.is_secret = is_secret
        if actor_id is not None:
            row.updated_by_id = actor_id


async def _load_rollup_settings_map(db: AsyncSession, institution_id: int) -> Dict[str, str]:
    rows = (
        await db.execute(
            select(InstitutionSetting).where(
                and_(
                    InstitutionSetting.institution_id == institution_id,
                    InstitutionSetting.category == _BRANCH_ROLLUP_CATEGORY,
                )
            )
        )
    ).scalars().all()
    return {r.key: (r.value or "") for r in rows}


def _derive_hub_wrapping_key(institution_id: int) -> tuple[bytes, bytes]:
    kek = hashlib.sha256(
        b"prathamone-branch-hub-secret-v1:" + str(settings.SECRET_KEY).encode("utf-8")
    ).digest()
    aad = f"prathamone-branch-hub:{institution_id}".encode("ascii")
    return kek, aad


def _encrypt_hub_secret(secret_text: str, institution_id: int) -> str:
    raw = str(secret_text or "").strip()
    if not raw:
        return ""
    kek, aad = _derive_hub_wrapping_key(institution_id)
    nonce = os.urandom(12)
    ciphertext = AESGCM(kek).encrypt(nonce, raw.encode("utf-8"), aad)
    encoded = base64.urlsafe_b64encode(nonce + ciphertext).rstrip(b"=").decode("ascii")
    return f"{_HUB_SECRET_PREFIX}{encoded}"


def _decrypt_hub_secret(encrypted_val: str, institution_id: int) -> str:
    if not encrypted_val or not encrypted_val.startswith(_HUB_SECRET_PREFIX):
        return ""
    try:
        token = encrypted_val[len(_HUB_SECRET_PREFIX):]
        padded = token + "=" * ((4 - len(token) % 4) % 4)
        blob = base64.urlsafe_b64decode(padded.encode("ascii"))
        if len(blob) < 28:
            return ""
        kek, aad = _derive_hub_wrapping_key(institution_id)
        return AESGCM(kek).decrypt(blob[:12], blob[12:], aad).decode("utf-8")
    except (ValueError, InvalidTag, UnicodeDecodeError):
        return ""


async def get_branch_rollup_sync_config(db: AsyncSession, institution_id: int) -> Dict[str, Any]:
    """Return masked Director Cloud Hub & Auto-Sync configuration for an institution."""
    cfg = await _load_rollup_settings_map(db, institution_id)
    try:
        interval = min(24, max(1, int(cfg.get("branch_rollup.sync_interval_hours") or 6)))
    except ValueError:
        interval = 6
    return {
        "institution_id": institution_id,
        "hub_url": cfg.get("branch_rollup.hub_url", "").strip(),
        "auto_sync_enabled": cfg.get("branch_rollup.auto_sync_enabled", "false").lower() == "true",
        "sync_interval_hours": interval,
        "has_hub_secret": bool(_decrypt_hub_secret(cfg.get("branch_rollup.hub_sync_secret", ""), institution_id)),
        "last_push_at": cfg.get("branch_rollup.last_push_at") or None,
        "last_push_status": cfg.get("branch_rollup.last_push_status") or "never",
        "last_push_error": cfg.get("branch_rollup.last_push_error") or None,
    }


async def update_branch_rollup_sync_config(
    db: AsyncSession,
    institution_id: int,
    payload: Dict[str, Any],
    *,
    actor_id: Optional[int] = None,
) -> Dict[str, Any]:
    """Persist Director Hub URL, encrypted shared HMAC secret, and auto-sync cadence."""
    if "hub_url" in payload and payload["hub_url"] is not None:
        raw_url = str(payload["hub_url"]).strip()
        if raw_url and not raw_url.startswith(("https://", "http://127.0.0.1", "http://localhost")):
            raise ValueError("Director Hub URL must use https:// (or local test loopback).")
        await _upsert_rollup_setting(db, institution_id, "branch_rollup.hub_url", raw_url, actor_id=actor_id)

    if "auto_sync_enabled" in payload and payload["auto_sync_enabled"] is not None:
        enabled_val = "true" if bool(payload["auto_sync_enabled"]) else "false"
        await _upsert_rollup_setting(
            db, institution_id, "branch_rollup.auto_sync_enabled", enabled_val, data_type="boolean", actor_id=actor_id
        )

    if "sync_interval_hours" in payload and payload["sync_interval_hours"] is not None:
        interval_val = min(24, max(1, int(payload["sync_interval_hours"])))
        await _upsert_rollup_setting(
            db, institution_id, "branch_rollup.sync_interval_hours", str(interval_val), data_type="integer", actor_id=actor_id
        )

    if "hub_sync_secret" in payload and payload["hub_sync_secret"]:
        sealed = _encrypt_hub_secret(str(payload["hub_sync_secret"]), institution_id)
        await _upsert_rollup_setting(
            db, institution_id, "branch_rollup.hub_sync_secret", sealed, is_secret=True, actor_id=actor_id
        )

    await db.commit()
    return await get_branch_rollup_sync_config(db, institution_id)


async def push_local_branch_digest_to_hub(db: AsyncSession, institution_id: int) -> Dict[str, Any]:
    """Compute local Zero-PII KPI digest, sign with HMAC-SHA256, and push to the configured Director Hub."""
    cfg = await _load_rollup_settings_map(db, institution_id)
    hub_url = cfg.get("branch_rollup.hub_url", "").strip()
    secret = _decrypt_hub_secret(cfg.get("branch_rollup.hub_sync_secret", ""), institution_id)

    if not hub_url:
        raise ValueError("Director Hub URL is not configured for this branch.")
    if not secret:
        raise ValueError("Director Hub Sync Secret is not configured for this branch.")

    digest = await sync_local_branch_digest(db, institution_id)
    body_dict = {
        "branch_code": digest["branch_code"],
        "branch_name": digest["branch_name"],
        "city": digest.get("city"),
        "as_of_date": digest["as_of_date"],
        "active_students": digest["active_students"],
        "new_admissions_30d": digest["new_admissions_30d"],
        "total_fees_collected": digest["total_fees_collected"],
        "total_fees_pending": digest["total_fees_pending"],
        "today_attendance_pct": digest["today_attendance_pct"],
        "active_staff": digest["active_staff"],
        "last_backup_at": digest.get("last_backup_at"),
    }
    raw_bytes = json.dumps(body_dict, sort_keys=True, separators=(",", ":")).encode("utf-8")
    signature = sign_branch_digest_payload(raw_bytes, secret)
    now_iso = datetime.now(timezone.utc).isoformat()

    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            resp = await client.post(
                hub_url,
                content=raw_bytes,
                headers={
                    "Content-Type": "application/json",
                    "X-Branch-Digest-Signature": f"sha256={signature}",
                },
            )
        if resp.status_code >= 400:
            err_msg = f"Hub responded HTTP {resp.status_code}: {resp.text[:240]}"
            await _upsert_rollup_setting(db, institution_id, "branch_rollup.last_push_at", now_iso)
            await _upsert_rollup_setting(db, institution_id, "branch_rollup.last_push_status", "failed")
            await _upsert_rollup_setting(db, institution_id, "branch_rollup.last_push_error", err_msg)
            await db.commit()
            raise RuntimeError(err_msg)

        await _upsert_rollup_setting(db, institution_id, "branch_rollup.last_push_at", now_iso)
        await _upsert_rollup_setting(db, institution_id, "branch_rollup.last_push_status", "success")
        await _upsert_rollup_setting(db, institution_id, "branch_rollup.last_push_error", "")
        await db.commit()
        return {
            "status": "success",
            "pushed_at": now_iso,
            "branch_code": digest["branch_code"],
            "hub_status_code": resp.status_code,
        }
    except httpx.HTTPError as exc:
        err_msg = f"Network error pushing branch digest: {exc}"
        await _upsert_rollup_setting(db, institution_id, "branch_rollup.last_push_at", now_iso)
        await _upsert_rollup_setting(db, institution_id, "branch_rollup.last_push_status", "failed")
        await _upsert_rollup_setting(db, institution_id, "branch_rollup.last_push_error", err_msg[:240])
        await db.commit()
        raise RuntimeError(err_msg) from exc


async def run_branch_rollup_auto_sync_daemon() -> None:
    """Periodic background scheduler that auto-pushes Zero-PII branch KPI digests when enabled."""
    await asyncio.sleep(120)
    while True:
        try:
            from app.core.database import AsyncSessionLocal

            async with AsyncSessionLocal() as db:
                inst_ids = (
                    await db.execute(select(Institution.id).where(Institution.is_active == True))
                ).scalars().all()
                now_utc = datetime.now(timezone.utc)
                for inst_id in inst_ids:
                    try:
                        cfg = await get_branch_rollup_sync_config(db, inst_id)
                        if not cfg["auto_sync_enabled"] or not cfg["hub_url"] or not cfg["has_hub_secret"]:
                            continue
                        last_at_str = cfg.get("last_push_at")
                        due = True
                        if last_at_str:
                            try:
                                last_dt = datetime.fromisoformat(last_at_str.replace("Z", "+00:00"))
                                if last_dt.tzinfo is None:
                                    last_dt = last_dt.replace(tzinfo=timezone.utc)
                                due = (now_utc - last_dt) >= timedelta(hours=int(cfg["sync_interval_hours"]))
                            except ValueError:
                                due = True
                        if due:
                            await push_local_branch_digest_to_hub(db, inst_id)
                    except Exception as inst_exc:
                        logger.warning("[BRANCH ROLLUP SYNC] Inst %s push skipped/failed: %s", inst_id, inst_exc)
        except Exception as exc:
            logger.error("[BRANCH ROLLUP SYNC] Daemon cycle error: %s", exc)
        await asyncio.sleep(1800)
