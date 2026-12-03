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
#  * @description Zero-PII multi-branch KPI digest computation, satellite sync ingest, and director rollup aggregation service.
#  */

from datetime import date, datetime, timedelta, timezone
from typing import Any, Dict, List, Optional

from sqlalchemy import and_, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.attendance import Attendance
from app.models.fee import FeeInvoice
from app.models.institution import BranchDigestSnapshot, Institution, InstitutionBranch
from app.models.payment import Payment
from app.models.student import Student
from app.models.user import User
from app.services.housekeeping_service import HousekeepingService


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
