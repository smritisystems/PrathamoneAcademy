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

from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api.v1.endpoints import institutions as institutions_ep
from app.core.database import get_db
from app.core.deps import get_current_active_user
from app.services import branch_rollup_service
from app.services.report_card_pdf_service import (
    ReportCardPdfService,
    sanitize_report_card_filename,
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
