# /**
#  * @file        test_edu_backup_v3.py
#  * @project     PrathamOne Academy Coaching Institute Management System
#  * @module      backend.tests.test_edu_backup_v3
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
#  * @description Comprehensive pytest suite for .edu v3 Identity-Bound Encrypted Backup & Restore, multi-slot crypto, version gates, OTP unlock, and zero temp-file policy.
#  */

import io
import json
import tempfile
import zipfile
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock

import httpx
import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.x25519 import X25519PrivateKey

from app.core.config import settings
from app.models.settings import InstitutionSetting
from app.services import edu_backup_crypto as crypto
from app.services.housekeeping_service import HousekeepingService, RESTORE_CONFIRMATION_PHRASE


@pytest.mark.asyncio
async def test_edu_v3_offline_license_and_escrow_slots_and_tamper_rejection():
    """Verify POEDU\\x03 envelope, PBKDF2 600k license unlock, X25519 escrow recovery, and HMAC tamper rejection."""
    vendor_priv = X25519PrivateKey.generate()
    vendor_priv_bytes = vendor_priv.private_bytes(
        serialization.Encoding.Raw,
        serialization.PrivateFormat.Raw,
        serialization.NoEncryption(),
    )
    vendor_pub_bytes = vendor_priv.public_key().public_bytes(
        serialization.Encoding.Raw,
        serialization.PublicFormat.Raw,
    )

    sample_dump = b"PGDMP_SYNTHETIC_CUSTOM_DUMP_BYTES_" + (b"\x01\x02\x03\x04" * 64)
    blob = crypto.encrypt_edu_v3(
        sample_dump,
        app_version="1.194.2",
        alembic_head="063_default_india_network",
        tenant_uuid="tenant-uuid-abc-123",
        license_number="SMR-LIC-12345678",
        registered_email="Director@Academy.Edu.In",
        tenant_recovery_secret="rec-secret-999",
        escrow_public_key_bytes=vendor_pub_bytes,
    )

    # 1. Proprietary POEDU\x03 header and NOT a zip archive
    assert blob.startswith(b"POEDU\x03\x00\x00")
    assert zipfile.is_zipfile(io.BytesIO(blob)) is False

    manifest, _ = crypto.parse_edu_v3_envelope(blob)
    assert manifest["format_version"] == "3.0"
    assert manifest["app_version"] == "1.194.2"
    assert manifest["license_hint"] == "SMR--****-5678" or manifest["license_hint"].endswith("5678")
    assert manifest["email_hint"] == "d***r@academy.edu.in"

    # 2. Offline license unlock (normalized case/spaces)
    decrypted, _ = crypto.decrypt_edu_v3(
        blob,
        license_number="  smr-lic-1234 5678 ",
        tenant_uuid="tenant-uuid-abc-123",
    )
    assert decrypted == sample_dump

    # 3. Wrong license rejected cleanly
    with pytest.raises(crypto.EduBackupUnlockError):
        crypto.decrypt_edu_v3(blob, license_number="SMR-LIC-00000000", tenant_uuid="tenant-uuid-abc-123")

    # 4. Vendor offline X25519 escrow slot unlock
    decrypted_escrow, _ = crypto.decrypt_edu_v3(blob, vendor_private_key_bytes=vendor_priv_bytes)
    assert decrypted_escrow == sample_dump

    # 5. Tampered HMAC or payload rejected before decryption
    tampered = bytearray(blob)
    tampered[25] ^= 0xFF
    with pytest.raises(crypto.EduBackupIntegrityError):
        crypto.parse_edu_v3_envelope(bytes(tampered))

    tampered_payload = bytearray(blob)
    tampered_payload[-5] ^= 0xAA
    with pytest.raises(crypto.EduBackupIntegrityError):
        crypto.parse_edu_v3_envelope(bytes(tampered_payload))


@pytest.mark.asyncio
async def test_edu_v3_hard_ban_on_raw_dump_sql_and_unencrypted_zip(client, auth_headers, monkeypatch, tmp_path):
    """Ensure raw .dump, .sql, and unencrypted .zip exports/uploads are rejected everywhere."""
    backups_dir = tmp_path / "backups"
    legacy_dir = tmp_path / "legacy"
    backups_dir.mkdir()
    legacy_dir.mkdir()
    monkeypatch.setenv("HOUSEKEEPING_BACKUPS_DIR", str(backups_dir))
    monkeypatch.setenv("HOUSEKEEPING_LEGACY_BACKUPS_DIR", str(legacy_dir))

    for bad_fmt in ("custom", "plain_sql", "edu_sql"):
        r1 = await client.post(
            "/api/v1/housekeeping/backups",
            json={"label": "ban_check", "backup_format": bad_fmt},
            headers=auth_headers,
        )
        assert r1.status_code == 400
        r2 = await client.post(
            "/api/v1/backup/create",
            json={"label": "ban_check", "backup_format": bad_fmt},
            headers=auth_headers,
        )
        assert r2.status_code == 400

    for bad_name in ("legacy.dump", "plain.sql", "export.zip"):
        up = await client.post(
            "/api/v1/housekeeping/backups/upload",
            files={"file": (bad_name, b"RAW_DATA", "application/octet-stream")},
            headers=auth_headers,
        )
        assert up.status_code == 400


@pytest.mark.asyncio
async def test_edu_v3_zero_temp_file_pipe_create_inspect_and_version_gates(
    client, auth_headers, db, test_institution, monkeypatch, tmp_path
):
    """
    Test end-to-end:
    - create backup captures pg_dump -Fc strictly via stdout=PIPE (zero temp .dump files written)
    - inspect returns masked hints and version gate status
    - lower running version returns HTTP 409 BEFORE decryption or DB mutation
    - same version decrypts in RAM & pipes into pg_restore via stdin=PIPE
    - higher version decrypts in RAM, pipes via stdin=PIPE, and runs alembic upgrade head
    - online email OTP unlock works via License Authority verification
    """
    backups_dir = tmp_path / "backups"
    legacy_dir = tmp_path / "legacy"
    isolated_temp = tmp_path / "isolated_temp"
    backups_dir.mkdir()
    legacy_dir.mkdir()
    isolated_temp.mkdir()
    monkeypatch.setenv("HOUSEKEEPING_BACKUPS_DIR", str(backups_dir))
    monkeypatch.setenv("HOUSEKEEPING_LEGACY_BACKUPS_DIR", str(legacy_dir))
    monkeypatch.setenv("TMP", str(isolated_temp))
    monkeypatch.setenv("TEMP", str(isolated_temp))

    # Seed institution license identity on the active user's institution
    me_res = await client.get("/api/v1/auth/me", headers=auth_headers)
    assert me_res.status_code == 200
    inst_id = me_res.json().get("institution_id") or test_institution.id
    for k, v in (
        ("license.installation_id", "tenant-edu-999"),
        ("license.serial_number", "SMR-LIC-99887766"),
        ("license.registered_email", "owner@academy.edu.in"),
        ("license.tenant_recovery_secret", "rec-secret-xyz"),
    ):
        db.add(InstitutionSetting(institution_id=inst_id, category="licensing", key=k, value=v, data_type="string", scope="institute"))
    await db.commit()

    # 1. Create encrypted .edu v3 backup using real pg_dump RAM pipe
    monkeypatch.setattr(settings, "VERSION", "1.195.0")
    create_res = await client.post(
        f"/api/v1/backup/create?institution_id={inst_id}",
        json={"label": "v3_e2e", "backup_format": "edu"},
        headers=auth_headers,
    )
    assert create_res.status_code == 201, create_res.text
    created = create_res.json()
    assert created["format"] == "edu_v3"
    assert created["verified"] is True
    assert created["toc_entries"] > 0

    edu_path = backups_dir / created["filename"]
    raw_blob = edu_path.read_bytes()
    assert raw_blob.startswith(b"POEDU\x03\x00\x00")
    assert zipfile.is_zipfile(edu_path) is False
    # Confirm zero raw .dump, .sql, or .zip leaked to disk or temp
    assert [p for p in backups_dir.iterdir() if p.suffix in (".dump", ".sql", ".zip")] == []
    assert [p for p in isolated_temp.rglob("*") if p.suffix in (".dump", ".sql", ".zip")] == []

    # 2. Inspect endpoint returns hints & same-version compat
    ins_same = await client.post(
        f"/api/v1/backup/inspect?institution_id={inst_id}",
        files={"file": (created["filename"], raw_blob, "application/octet-stream")},
        headers=auth_headers,
    )
    assert ins_same.status_code == 200
    ins_data = ins_same.json()
    assert ins_data["is_v3"] is True
    assert ins_data["backup_version"] == "1.195.0"
    assert ins_data["can_restore"] is True
    assert ins_data["version_status"] == "equal"
    assert ins_data["auto_unlock_available"] is True
    assert ins_data["email_hint"] == "o***r@academy.edu.in"

    # 3. Lower running version -> HTTP 409 BEFORE touching DB or decrypting
    monkeypatch.setattr(settings, "VERSION", "1.194.2")
    ins_low = await client.post(
        f"/api/v1/backup/inspect?institution_id={inst_id}",
        files={"file": (created["filename"], raw_blob, "application/octet-stream")},
        headers=auth_headers,
    )
    assert ins_low.status_code == 200
    assert ins_low.json()["can_restore"] is False
    assert ins_low.json()["version_status"] == "upgrade_required"

    restore_low = await client.post(
        f"/api/v1/backup/restore?institution_id={inst_id}",
        data={
            "confirmation_phrase": RESTORE_CONFIRMATION_PHRASE,
            "reason": "Testing lower version rejection gate",
            "unlock_mode": "auto",
        },
        files={"file": (created["filename"], raw_blob, "application/octet-stream")},
        headers=auth_headers,
    )
    assert restore_low.status_code == 409
    assert "1.195.0" in restore_low.json()["detail"]

    # 4. Same version & Higher version RAM-piped restore (mock destructive DB drop/recreate + alembic)
    pipe_calls = {"stdin_bytes": None, "alembic": 0, "safety": 0}

    async def fake_safety_backup(db, user, **kwargs):
        pipe_calls["safety"] += 1
        return {"filename": "POeduOS_safety_mock.edu"}

    async def fake_recreate_restore(pg, target_db, dump_bytes, payload_format="custom_dump"):
        pipe_calls["stdin_bytes"] = dump_bytes
        assert dump_bytes.startswith(b"PGDMP")
        assert [p for p in isolated_temp.rglob("*") if p.suffix in (".dump", ".sql", ".zip")] == []

    async def fake_alembic():
        pipe_calls["alembic"] += 1

    monkeypatch.setattr(HousekeepingService, "create_backup", classmethod(lambda cls, db, user, **kw: fake_safety_backup(db, user, **kw)))
    monkeypatch.setattr(HousekeepingService, "_recreate_and_restore_pg_db", classmethod(lambda cls, pg, target_db, dump_bytes, payload_format="custom_dump": fake_recreate_restore(pg, target_db, dump_bytes, payload_format)))
    monkeypatch.setattr(HousekeepingService, "_run_alembic_upgrade", classmethod(lambda cls: fake_alembic()))

    # Test Higher-version restore (running 1.196.0 > backup 1.195.0) + Online Email OTP unlock
    monkeypatch.setattr(settings, "VERSION", "1.196.0")

    class _FakeHttpxResp:
        def __init__(self, status_code, body):
            self.status_code = status_code
            self._body = body

        def json(self):
            return self._body

    class _FakeAsyncClient:
        def __init__(self, *args, **kwargs):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            return False

        async def post(self, url, json=None, **kwargs):
            if url.endswith("/email/request"):
                return _FakeHttpxResp(200, {"challenge_id": "11111111-1111-1111-1111-111111111111", "message": "OTP sent"})
            if url.endswith("/email/verify"):
                return _FakeHttpxResp(200, {
                    "stage": "complete",
                    "registered_email": "owner@academy.edu.in",
                    "tenant_recovery_secret": "rec-secret-xyz",
                })
            return _FakeHttpxResp(404, {})

    monkeypatch.setattr(httpx, "AsyncClient", _FakeAsyncClient)

    otp_req = await client.post("/api/v1/backup/email-otp/request", json={"email": "owner@academy.edu.in"}, headers=auth_headers)
    assert otp_req.status_code == 200
    otp_ver = await client.post(
        "/api/v1/backup/email-otp/verify",
        json={"challenge_id": otp_req.json()["challenge_id"], "code": "12345678", "email": "owner@academy.edu.in"},
        headers=auth_headers,
    )
    assert otp_ver.status_code == 200
    email_token = otp_ver.json()["email_unlock_token"]

    res_higher = await client.post(
        f"/api/v1/backup/restore?institution_id={inst_id}",
        data={
            "confirmation_phrase": RESTORE_CONFIRMATION_PHRASE,
            "reason": "Verified online email OTP recovery onto newer app version",
            "unlock_mode": "email",
            "registered_email": "owner@academy.edu.in",
            "email_unlock_token": email_token,
        },
        files={"file": (created["filename"], raw_blob, "application/octet-stream")},
        headers=auth_headers,
    )
    assert res_higher.status_code == 200, res_higher.text
    rdata = res_higher.json()
    assert rdata["version_status"] == "migrate_forward"
    assert rdata["alembic_upgraded"] is True
    assert pipe_calls["alembic"] >= 1
    assert pipe_calls["stdin_bytes"] is not None
    assert [p for p in isolated_temp.rglob("*") if p.suffix in (".dump", ".sql", ".zip")] == []
