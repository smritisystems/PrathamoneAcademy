# /**
#  * @file        test_track_a_b_rollup_and_pdf.py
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
#  * @created     2026-12-03
#  * @updated     2026-12-03
#  *
#  * @description Tests for Track A Report Card PDF generation and Track B Multi-Branch Director Rollup aggregation.
#  */

from datetime import datetime, timedelta, timezone
import json
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api.v1.endpoints import communication as communication_ep
from app.api.v1.endpoints import institutions as institutions_ep
from app.api.v1.endpoints import students as students_ep
from app.core.database import get_db
from app.core.deps import get_current_active_user
from app.services import branch_rollup_service, report_card_pdf_service
from app.services.report_card_pdf_service import (
    ReportCardPdfService,
    StudentStatementPdfService,
    sanitize_report_card_filename,
    sanitize_statement_filename,
)


def test_report_card_pdf_service_generates_valid_pdf_bytes():
    sample_report = {
        "institution": {
            "name": "Prashant Academy",
            "tagline": "Excellence in Coaching",
            "address": "Borivali West",
            "city": "Mumbai",
            "phone": "+91 9323023007",
        },
        "student": {
            "id": 101,
            "admission_number": "PA-2026-101",
            "full_name": "Aarav Sharma",
            "standard_name": "10th SSC",
            "division_name": "Morning A",
            "roll_number": "12",
            "guardian_name": "Rajesh Sharma",
        },
        "examination": {
            "id": 5,
            "name": "Prelim Examination",
            "exam_type": "Board Prep",
        },
        "subjects": [
            {
                "subject_name": "Mathematics",
                "max_marks": 100,
                "passing_marks": 35,
                "marks_obtained": "94",
                "percentage": 94.0,
                "grade": "A+",
                "status": "PASS",
            },
            {
                "subject_name": "Science",
                "max_marks": 100,
                "passing_marks": 35,
                "marks_obtained": "89",
                "percentage": 89.0,
                "grade": "A",
                "status": "PASS",
            },
        ],
        "summary": {
            "total_max_marks": 200,
            "total_obtained": 183,
            "percentage": 91.5,
            "grade": "A+",
            "result": "PASS",
            "class_rank": "1 / 42",
        },
    }

    pdf_bytes = ReportCardPdfService.generate_report_card_pdf(sample_report)
    assert isinstance(pdf_bytes, bytes)
    assert pdf_bytes.startswith(b"%PDF-")
    assert len(pdf_bytes) > 5000
    assert sanitize_report_card_filename("Aarav Sharma", "Prelim Examination") == "ReportCard_Aarav_Sharma_Prelim_Examination.pdf"


@pytest.mark.asyncio
async def test_branch_rollup_endpoint_returns_consolidated_summary(monkeypatch):
    app = FastAPI()
    app.include_router(institutions_ep.router, prefix="/api/v1/institutions")
    app.dependency_overrides[get_current_active_user] = lambda: SimpleNamespace(
        id=1, institution_id=1, role="admin", is_active=True
    )
    app.dependency_overrides[get_db] = lambda: AsyncMock()

    mock_rollup = {
        "institution_id": 1,
        "local_digest": {"branch_code": "BOR", "branch_name": "Borivali Main"},
        "summary": {
            "total_branches": 2,
            "synced_branches": 2,
            "total_active_students": 420,
            "total_new_admissions_30d": 28,
            "total_fees_collected": 1850000.0,
            "total_fees_pending": 210000.0,
            "avg_attendance_pct": 92.5,
            "total_active_staff": 24,
        },
        "branches": [
            {"branch_code": "BOR", "branch_name": "Borivali Main", "active_students": 260, "status": "live"},
            {"branch_code": "AND", "branch_name": "Andheri Annex", "active_students": 160, "status": "synced"},
        ],
    }

    async def _fake_rollup(db, institution_id):
        return mock_rollup

    async def _fake_upsert(db, institution_id, payload):
        return {"branch_code": payload["branch_code"], "status": "synced"}

    monkeypatch.setattr(branch_rollup_service, "get_director_branch_rollup", _fake_rollup)
    monkeypatch.setattr(branch_rollup_service, "upsert_branch_digest", _fake_upsert)

    client = TestClient(app)
    res = client.get("/api/v1/institutions/1/branch-rollup")
    assert res.status_code == 200
    assert res.json()["summary"]["total_active_students"] == 420

    ing = client.post(
        "/api/v1/institutions/1/branch-rollup/ingest",
        json={
            "branch_code": "THN",
            "branch_name": "Thane West",
            "active_students": 140,
            "total_fees_collected": 640000,
            "total_fees_pending": 95000,
            "today_attendance_pct": 91.0,
            "active_staff": 12,
        },
    )
    assert ing.status_code == 200
    assert ing.json()["snapshot"]["branch_code"] == "THN"


def test_student_statement_pdf_service_generates_valid_pdf_bytes():
    payload = {
        "institution": {"name": "Prashant Academy"},
        "student": {
            "id": 101,
            "full_name": "Aarav Sharma",
            "admission_number": "PA-2026-101",
            "batch_label": "10th SSC · Morning A",
            "guardian_name": "Rajesh Sharma",
            "phone": "+91 9820011223",
        },
        "fees": {
            "total_billed": 45000.0,
            "total_paid": 30000.0,
            "total_pending": 15000.0,
        },
        "attendance": {
            "percentage": 94.5,
            "present_days": 51,
            "total_days": 54,
        },
        "payments": [
            {
                "date": "2026-11-10",
                "method": "UPI",
                "reference": "REC-2026-0091",
                "amount": 15000.0,
            },
        ],
    }

    pdf_bytes = StudentStatementPdfService.generate_statement_pdf(payload)
    assert isinstance(pdf_bytes, bytes)
    assert pdf_bytes.startswith(b"%PDF-")
    assert len(pdf_bytes) > 4000
    assert sanitize_statement_filename("Aarav Sharma") == "StudentStatement_Aarav_Sharma.pdf"


def test_branch_digest_hmac_signing_and_verification():
    body = json.dumps({"branch_code": "THN", "active_students": 120}).encode("utf-8")
    secret = "super-secret-director-key-2026"
    sig = branch_rollup_service.sign_branch_digest_payload(body, secret)

    assert len(sig) == 64
    assert branch_rollup_service.verify_branch_digest_signature(body, secret, sig) is True
    assert branch_rollup_service.verify_branch_digest_signature(body, secret, f"sha256={sig}") is True
    assert branch_rollup_service.verify_branch_digest_signature(body + b" ", secret, sig) is False
    assert branch_rollup_service.verify_branch_digest_signature(body, "wrong-secret", sig) is False


@pytest.mark.asyncio
async def test_branch_rollup_sync_config_and_hmac_webhook_ingest(monkeypatch):
    app = FastAPI()
    app.include_router(institutions_ep.router, prefix="/api/v1/institutions")
    app.include_router(institutions_ep.public_router, prefix="/api/v1/institutions")
    app.dependency_overrides[get_current_active_user] = lambda: SimpleNamespace(
        id=1, institution_id=1, role="admin", is_active=True
    )
    app.dependency_overrides[get_db] = lambda: AsyncMock()

    shared_secret = "campus-sync-secret-99"
    encrypted_token = branch_rollup_service._encrypt_hub_secret(shared_secret, 1)
    assert branch_rollup_service._decrypt_hub_secret(encrypted_token, 1) == shared_secret
    assert branch_rollup_service._decrypt_hub_secret(encrypted_token, 2) == ""

    async def _fake_get_cfg(db, institution_id):
        return {
            "institution_id": institution_id,
            "hub_url": "https://hub.prathamone.local/api/v1/institutions/1/branch-rollup/webhook-ingest",
            "auto_sync_enabled": True,
            "sync_interval_hours": 6,
            "has_hub_secret": True,
            "last_push_at": None,
            "last_push_status": "idle",
            "last_push_error": None,
        }

    async def _fake_update_cfg(db, institution_id, payload, actor_id=None):
        return {
            "institution_id": institution_id,
            "hub_url": payload.get("hub_url", ""),
            "auto_sync_enabled": bool(payload.get("auto_sync_enabled")),
            "sync_interval_hours": int(payload.get("sync_interval_hours") or 6),
            "has_hub_secret": bool(payload.get("hub_sync_secret")),
            "last_push_status": "idle",
        }

    async def _fake_load_settings(db, institution_id):
        return {"branch_rollup.hub_sync_secret": encrypted_token}

    async def _fake_upsert(db, institution_id, payload):
        return {"branch_code": payload["branch_code"], "sync_source": payload["sync_source"], "status": "synced"}

    monkeypatch.setattr(branch_rollup_service, "get_branch_rollup_sync_config", _fake_get_cfg)
    monkeypatch.setattr(branch_rollup_service, "update_branch_rollup_sync_config", _fake_update_cfg)
    monkeypatch.setattr(branch_rollup_service, "_load_rollup_settings_map", _fake_load_settings)
    monkeypatch.setattr(branch_rollup_service, "upsert_branch_digest", _fake_upsert)

    client = TestClient(app)

    cfg_res = client.get("/api/v1/institutions/1/branch-rollup/config")
    assert cfg_res.status_code == 200
    assert cfg_res.json()["sync_interval_hours"] == 6

    upd_res = client.put(
        "/api/v1/institutions/1/branch-rollup/config",
        json={
            "hub_url": "https://hub.prathamone.local/api/v1/institutions/1/branch-rollup/webhook-ingest",
            "hub_sync_secret": shared_secret,
            "auto_sync_enabled": True,
            "sync_interval_hours": 12,
        },
    )
    assert upd_res.status_code == 200
    assert upd_res.json()["has_hub_secret"] is True

    digest_body = json.dumps({
        "branch_code": "KND",
        "branch_name": "Kandivali East",
        "active_students": 95,
        "total_fees_collected": 420000,
        "total_fees_pending": 55000,
        "today_attendance_pct": 93.4,
        "active_staff": 9,
    }).encode("utf-8")

    bad_sig = client.post(
        "/api/v1/institutions/1/branch-rollup/webhook-ingest",
        content=digest_body,
        headers={"Content-Type": "application/json", "X-Branch-Digest-Signature": "deadbeef"},
    )
    assert bad_sig.status_code == 403

    valid_sig = branch_rollup_service.sign_branch_digest_payload(digest_body, shared_secret)
    ok_sig = client.post(
        "/api/v1/institutions/1/branch-rollup/webhook-ingest",
        content=digest_body,
        headers={"Content-Type": "application/json", "X-Branch-Digest-Signature": valid_sig},
    )
    assert ok_sig.status_code == 200
    assert ok_sig.json()["snapshot"]["branch_code"] == "KND"


@pytest.mark.asyncio
async def test_student_statement_pdf_and_shared_doc_endpoints(monkeypatch):
    app = FastAPI()
    app.include_router(students_ep.router, prefix="/api/v1/students")
    app.include_router(communication_ep.router, prefix="/api/v1/communication")
    app.dependency_overrides[get_current_active_user] = lambda: SimpleNamespace(
        id=1, institution_id=1, role="admin", is_active=True
    )

    sample_stmt = {
        "institution_id": 1,
        "institution": {"name": "Prashant Academy"},
        "student": {
            "id": 101,
            "full_name": "Aarav Sharma",
            "admission_number": "PA-2026-101",
            "batch_label": "10th SSC · Morning A",
            "guardian_name": "Rajesh Sharma",
            "phone": "+91 9820011223",
        },
        "fees": {"total_billed": 45000.0, "total_paid": 30000.0, "total_pending": 15000.0},
        "attendance": {"percentage": 94.5, "present_days": 51, "total_days": 54},
        "payments": [{"date": "2026-11-10", "method": "UPI", "reference": "REC-0091", "amount": 15000.0}],
    }

    async def _fake_build_stmt(db, student_id, institution_id=None):
        return sample_stmt

    monkeypatch.setattr(report_card_pdf_service, "build_student_statement_payload", _fake_build_stmt)

    shared_obj = SimpleNamespace(
        token="tok_stu_123",
        document_type="STUDENT_PROFILE",
        record_id=101,
        institution_id=1,
        is_revoked=False,
        expires_at=datetime.now(timezone.utc) + timedelta(days=3),
        view_count=0,
    )

    class _FakeExecRes:
        def scalar_one_or_none(self):
            return shared_obj

    fake_db = AsyncMock()
    fake_db.execute = AsyncMock(return_value=_FakeExecRes())
    fake_db.commit = AsyncMock()
    app.dependency_overrides[get_db] = lambda: fake_db

    client = TestClient(app)

    r_direct = client.get("/api/v1/students/101/statement-pdf")
    assert r_direct.status_code == 200
    assert r_direct.headers["content-type"].startswith("application/pdf")
    assert r_direct.content.startswith(b"%PDF-")

    r_shared = client.get("/api/v1/communication/shared-doc/tok_stu_123/pdf")
    assert r_shared.status_code == 200
    assert r_shared.headers["content-type"].startswith("application/pdf")
    assert r_shared.content.startswith(b"%PDF-")
    assert shared_obj.view_count == 1
