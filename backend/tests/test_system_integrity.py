# /**
#  * @file        test_system_integrity.py
#  * @project     PrathamOne Academy Coaching Institute Management System
#  * @module      backend.tests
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
#  * @description Comprehensive pytest verification for System Integrity & Recovery diagnostics, repair modes (migrate, rebuild_indexes, rebuild_masters, cleanup_locks), dynamic _bootstrap_health parity, and Housekeeping RBAC endpoints.
#  */

from datetime import date
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch
import pytest
from sqlalchemy import delete, func, select

from app.core.config import settings
from app.models.board import Board
from app.models.student import Student
from app.models.subject import CanonicalSubject
from app.models.user import Permission, Role, User
from app.models.version_history import SystemVersionHistory
from app.core.security import get_password_hash
from app.services.system_integrity_service import SystemIntegrityService
import run_server


@pytest.mark.asyncio
async def test_bootstrap_health_reports_live_version_and_alembic_head():
    payload = run_server._get_bootstrap_health_payload(Path(run_server.BACKEND_DIR))
    expected_heads, _, _ = SystemIntegrityService.get_alembic_script_info(Path(run_server.BACKEND_DIR))
    assert payload["status"] == "healthy"
    assert payload["product"] == "PrathamOne EduOS"
    assert payload["version"] == settings.VERSION
    assert payload["version"] != "1.182.0"
    assert payload["alembic_head"] != "057_repair_teacher_assignments"
    if expected_heads:
        assert payload["alembic_head"] == expected_heads[0]


@pytest.mark.asyncio
async def test_diagnose_all_detects_stale_lock_and_frontend_mismatch(db, test_institution, tmp_path):
    data_root = tmp_path / "data_root"
    (data_root / "data").mkdir(parents=True)
    (data_root / "backups").mkdir(parents=True)
    (data_root / "data" / "PG_VERSION").write_text("16\n", encoding="utf-8")
    # Write unmistakably dead PID into postmaster.pid
    (data_root / "data" / "postmaster.pid").write_text("99999999\nC:/Program Files\n123\n5433\n", encoding="utf-8")

    exit_code, report = await SystemIntegrityService.diagnose_all(
        db=db,
        data_root=data_root,
        frontend_version_override="0.0.1-stale",
    )

    assert exit_code == 0
    assert report["db_reachable"] is True
    assert report["target_version"] == settings.VERSION
    conflict_codes = {c["code"] for c in report["conflicts"]}
    assert "STALE_VAULT_LOCK" in conflict_codes
    assert "FRONTEND_BACKEND_VERSION_MISMATCH" in conflict_codes
    assert any(layer["id"] == "backend" and layer["version"] == settings.VERSION for layer in report["layers"])


@pytest.mark.asyncio
async def test_repair_cleanup_locks_removes_verified_stale_pid(tmp_path):
    data_root = tmp_path / "data_root"
    pid_file = data_root / "data" / "postmaster.pid"
    pid_file.parent.mkdir(parents=True)
    pid_file.write_text("99999999\n/tmp/data\n12345\n5433\n", encoding="utf-8")

    result = await SystemIntegrityService.repair(
        "cleanup_locks",
        data_root=data_root,
        actor="pytest",
    )
    assert result["status"] == "success"
    assert result["mode"] == "cleanup_locks"
    assert result["details"]["stale_lock_removed"] is True
    assert not pid_file.exists()


@pytest.mark.asyncio
async def test_repair_rebuild_masters_is_non_destructive_and_preserves_live_records(db, test_institution):
    # Ensure a live student record & a deliberately disabled custom board setting exist before repair
    student = Student(
        institution_id=test_institution.id,
        admission_number="INT-LIVE-001",
        first_name="Aarav",
        last_name="Patel",
        date_of_birth=date(2012, 6, 15),
        gender="male",
        admission_date=date(2025, 4, 1),
    )
    db.add(student)
    board = Board(
        institution_id=test_institution.id,
        name="ICSE Disabled Custom",
        code="ICSE",
        description="Custom board status test",
        is_active=False,
    )
    db.add(board)
    await db.commit()

    # Delete a canonical subject and permission rows to simulate drift
    await db.execute(delete(CanonicalSubject).where(CanonicalSubject.institution_id == test_institution.id))
    await db.execute(delete(Permission))
    await db.commit()

    mock_snap = {"filename": "POeduOS_pre_repair_masters.edu", "sha256": "abc123", "size_bytes": 1024}
    with patch(
        "app.services.system_integrity_service.HousekeepingService.create_backup",
        new=AsyncMock(return_value=mock_snap),
    ) as mock_bk:
        user = User(
            username="integrity_admin",
            email="integrity_admin@test.com",
            hashed_password=get_password_hash("testpassword123"),
            first_name="Integrity",
            last_name="Admin",
            role="admin",
            institution_id=test_institution.id,
        )
        db.add(user)
        await db.commit()

        result = await SystemIntegrityService.repair(
            "rebuild_masters",
            db=db,
            user=user,
            institution_id=test_institution.id,
        )

    assert mock_bk.await_count == 1
    assert result["pre_repair_backup"]["captured"] is True
    assert result["pre_repair_backup"]["filename"] == "POeduOS_pre_repair_masters.edu"
    assert result["details"]["canonical_subjects_inserted"] > 0

    # Assert permissions rebuilt cleanly
    perm_count = (await db.execute(select(func.count(Permission.id)))).scalar_one()
    assert perm_count > 0

    # Assert live student & custom Board.is_active=False remained 100% untouched
    kept_student = (
        await db.execute(select(Student).where(Student.admission_number == "INT-LIVE-001"))
    ).scalar_one_or_none()
    assert kept_student is not None
    assert kept_student.first_name == "Aarav"

    kept_board = (
        await db.execute(select(Board).where(Board.institution_id == test_institution.id, Board.code == "ICSE"))
    ).scalar_one()
    assert kept_board.is_active is False


@pytest.mark.asyncio
async def test_repair_rebuild_indexes_uses_autocommit_and_captures_pre_backup(db, test_institution):
    executed_sql = []

    class DummyConn:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            return False

        async def execute(self, stmt):
            executed_sql.append(str(stmt))

    dummy_engine = MagicMock()
    dummy_engine.connect.return_value = DummyConn()
    dummy_engine.dispose = AsyncMock()

    user = User(
        username="integrity_idx_admin",
        email="idx_admin@test.com",
        hashed_password=get_password_hash("testpassword123"),
        first_name="Idx",
        last_name="Admin",
        role="admin",
        institution_id=test_institution.id,
    )
    db.add(user)
    await db.commit()

    mock_snap = {"filename": "POeduOS_pre_repair_indexes.edu", "sha256": "def456", "size_bytes": 2048}
    with patch(
        "app.services.system_integrity_service.HousekeepingService.create_backup",
        new=AsyncMock(return_value=mock_snap),
    ) as mock_bk, patch(
        "app.services.system_integrity_service.create_async_engine",
        return_value=dummy_engine,
    ) as mock_engine_ctor:
        result = await SystemIntegrityService.repair(
            "rebuild_indexes",
            db=db,
            user=user,
            db_url_override="postgresql+asyncpg://postgres:postgres@127.0.0.1:5433/prashant_academy",
            institution_id=test_institution.id,
        )

    assert mock_bk.await_count == 1
    assert mock_engine_ctor.call_args.kwargs["isolation_level"] == "AUTOCOMMIT"
    assert any("REINDEX DATABASE" in sql for sql in executed_sql)
    assert any("VACUUM (ANALYZE)" in sql for sql in executed_sql)
    assert result["pre_repair_backup"]["filename"] == "POeduOS_pre_repair_indexes.edu"


@pytest.mark.asyncio
async def test_repair_migrate_runs_alembic_upgrade_head(db, test_institution, tmp_path):
    user = User(
        username="integrity_mig_admin",
        email="mig_admin@test.com",
        hashed_password=get_password_hash("testpassword123"),
        first_name="Mig",
        last_name="Admin",
        role="admin",
        institution_id=test_institution.id,
    )
    db.add(user)
    await db.commit()

    expected_heads, _, _ = SystemIntegrityService.get_alembic_script_info(Path(run_server.BACKEND_DIR))
    mock_snap = {"filename": "POeduOS_pre_repair_migrate.edu", "sha256": "mig123", "size_bytes": 2048}
    with patch(
        "app.services.system_integrity_service.HousekeepingService.create_backup",
        new=AsyncMock(return_value=mock_snap),
    ) as mock_bk, patch("alembic.command.upgrade") as mock_upgrade, patch.object(
        SystemIntegrityService,
        "_inspect_live_db",
        new=AsyncMock(return_value={"current_revisions": expected_heads}),
    ):
        result = await SystemIntegrityService.repair(
            "migrate",
            db=db,
            user=user,
            data_root=tmp_path,
            backend_dir=Path(run_server.BACKEND_DIR),
            institution_id=test_institution.id,
        )

    assert mock_bk.await_count == 1
    assert mock_upgrade.call_count == 1
    assert mock_upgrade.call_args.args[1] == "head"
    assert result["status"] == "success"
    assert (tmp_path / ".bootstrap_complete").is_file()


@pytest.mark.asyncio
async def test_housekeeping_integrity_api_rbac_and_validation(client, db, test_institution):
    role_admin = (await db.execute(select(Role).where(Role.name == "admin"))).scalar_one_or_none()
    role_teacher = (await db.execute(select(Role).where(Role.name == "teacher"))).scalar_one_or_none()

    admin_u = User(
        username="hk_int_admin",
        email="hk_int_admin@test.com",
        hashed_password=get_password_hash("testpassword"),
        first_name="Admin",
        last_name="User",
        role="admin",
        role_id=role_admin.id if role_admin else None,
        institution_id=test_institution.id,
    )
    teacher_u = User(
        username="hk_int_teacher",
        email="hk_int_teacher@test.com",
        hashed_password=get_password_hash("testpassword"),
        first_name="Teacher",
        last_name="User",
        role="teacher",
        role_id=role_teacher.id if role_teacher else None,
        institution_id=test_institution.id,
    )
    db.add_all([admin_u, teacher_u])
    await db.commit()

    admin_tok = (
        await client.post("/api/v1/auth/login", data={"username": "hk_int_admin", "password": "testpassword"})
    ).json()["access_token"]
    teacher_tok = (
        await client.post("/api/v1/auth/login", data={"username": "hk_int_teacher", "password": "testpassword"})
    ).json()["access_token"]

    res_teacher = await client.get(
        "/api/v1/housekeeping/integrity",
        headers={"Authorization": f"Bearer {teacher_tok}"},
    )
    assert res_teacher.status_code == 403

    res_admin = await client.get(
        f"/api/v1/housekeeping/integrity?frontend_version={settings.VERSION}",
        headers={"Authorization": f"Bearer {admin_tok}"},
    )
    assert res_admin.status_code == 200
    body = res_admin.json()
    assert body["target_version"] == settings.VERSION
    assert any(layer["id"] == "frontend" and layer["version"] == settings.VERSION for layer in body["layers"])

    res_bad = await client.post(
        "/api/v1/housekeeping/integrity/repair",
        json={"mode": "drop_everything"},
        headers={"Authorization": f"Bearer {admin_tok}"},
    )
    assert res_bad.status_code == 400

    res_hist = await client.get(
        "/api/v1/housekeeping/version-history",
        headers={"Authorization": f"Bearer {admin_tok}"},
    )
    assert res_hist.status_code == 200
    assert "items" in res_hist.json()


@pytest.mark.asyncio
async def test_system_version_history_auto_recording_and_about_matrix(db, test_institution):
    # Ensure table exists in test DB session before testing (Alembic 064 parity)
    conn = await db.connection()
    await conn.run_sync(SystemVersionHistory.__table__.create, checkfirst=True)
    await db.execute(delete(SystemVersionHistory))
    await db.commit()

    # 1. Empty table -> first auto-record becomes INSTALL
    first = await SystemIntegrityService.record_version_event(
        event_type="UPGRADE",
        actor="startup",
        notes="Initial installation record",
        db=db,
        only_if_advanced=True,
        schema_revision_override="063_default_india_network",
    )
    assert first is not None
    assert first["event_type"] == "INSTALL"
    assert first["runtime_target"] in ("desktop", "hosted")
    assert "PostgreSQL" not in (first["vault_engine_version"] or "")

    # 2. Same version & schema -> deduplicated (no-op)
    dup = await SystemIntegrityService.record_version_event(
        event_type="UPGRADE",
        actor="startup",
        db=db,
        only_if_advanced=True,
        schema_revision_override="063_default_india_network",
    )
    assert dup is None

    # 3. Advanced schema revision -> inserts UPGRADE entry cleanly
    upgraded = await SystemIntegrityService.record_version_event(
        event_type="UPGRADE",
        actor="startup",
        notes="Schema advanced to 064",
        db=db,
        only_if_advanced=True,
        schema_revision_override="064_system_version_history",
    )
    assert upgraded is not None
    assert upgraded["event_type"] == "UPGRADE"
    assert upgraded["schema_revision"] == "064_system_version_history"

    # 4. Diagnose report carries white-labeled about_matrix & version_history
    _code, report = await SystemIntegrityService.diagnose_all(
        db=db,
        frontend_version_override=settings.VERSION,
    )
    assert len(report["about_matrix"]) == 4
    for row in report["about_matrix"]:
        assert "postgresql" not in row["value"].lower()
        assert "pg_version" not in row["value"].lower()
    assert len(report["version_history"]) >= 2
    assert report["version_history"][0]["schema_label"] == "R064"
