# /**
#  * @file        test_digital_library.py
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
#  * @updated     2026-11-30
#  *
#  * @description Comprehensive integration tests for unified Digital Library (SHA-256 dedup, PyMuPDF thumbnails/watermarking, HTTP 206 streaming, Rule 011 multi-scopes, Student Portal isolation, playlists, progress/bookmarks/notes, persisted policies, and Reading Homework bridge).
#  */

from datetime import date
import json
from pathlib import Path
import uuid

import fitz
import pytest

from app.core.security import get_password_hash
from app.models.division import Division
from app.models.enrollment import StudentEnrollment
from app.models.standard import Standard
from app.models.student import Student
from app.models.subject import CanonicalSubject, Subject, SubjectMapping
from app.models.user import Role, User


def _build_sample_pdf_bytes(text: str = "Electrostatics Chapter 1 Gauss Law Physics Notes") -> bytes:
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((72, 96), text, fontsize=14)
    page2 = doc.new_page()
    page2.insert_text((72, 96), "Page 2 Solved Numericals and PYQs", fontsize=12)
    return doc.tobytes()


async def _create_student_with_token(
    client,
    db,
    institution_id: int,
    standard_id: int,
    division_id: int,
    academic_year_id: int,
    is_demo: bool = False,
):
    from sqlalchemy import select

    suffix = uuid.uuid4().hex[:6]
    role_row = (await db.execute(select(Role).where(Role.name == "student"))).scalar_one()
    student = Student(
        institution_id=institution_id,
        admission_number=f"LIB-{suffix}",
        first_name="Aarav",
        last_name=f"Learner_{suffix}",
        date_of_birth=date(2009, 5, 10),
        gender="Male",
        admission_date=date.today(),
        is_active=True,
        is_demo=is_demo,
        data_environment="TRAINING" if is_demo else "PRODUCTION",
    )
    db.add(student)
    await db.flush()

    db.add(
        StudentEnrollment(
            student_id=student.id,
            academic_year_id=academic_year_id,
            standard_id=standard_id,
            division_id=division_id,
            enrollment_date=date.today(),
            status="active",
            is_demo=is_demo,
            data_environment="TRAINING" if is_demo else "PRODUCTION",
        )
    )

    user = User(
        institution_id=institution_id,
        username=f"stu_{suffix}",
        email=f"stu_{suffix}@test.com",
        hashed_password=get_password_hash("testpassword"),
        first_name="Aarav",
        last_name="Learner",
        role="student",
        role_id=role_row.id,
        student_id=student.id,
        is_active=True,
    )
    db.add(user)
    await db.commit()

    login = await client.post(
        "/api/v1/auth/login",
        data={"username": user.username, "password": "testpassword"},
    )
    assert login.status_code == 200
    return student, {"Authorization": f"Bearer {login.json()['access_token']}"}


@pytest.mark.asyncio
async def test_library_upload_dedup_streaming_watermark_and_scope_isolation(
    client, db, auth_headers, test_institution, test_academic_year, tmp_path, monkeypatch
):
    monkeypatch.setenv("LIBRARY_UPLOAD_ROOT", str(tmp_path / "lib_store"))
    inst_id = test_institution.id

    std1 = Standard(institution_id=inst_id, name="Class XII", level=12, is_active=True)
    std2 = Standard(institution_id=inst_id, name="Class XI", level=11, is_active=True)
    db.add_all([std1, std2])
    await db.flush()

    div_a = Division(standard_id=std1.id, name="Batch Alpha", code="ALPHA", is_active=True)
    div_b = Division(standard_id=std1.id, name="Batch Beta", code="BETA", is_active=True)
    subj = Subject(standard_id=std1.id, name="Physics", code="PHY", is_active=True)
    db.add_all([div_a, div_b, subj])
    await db.commit()

    pdf_bytes = _build_sample_pdf_bytes()

    # 1. Upload primary PDF scoped to Batch Alpha initially
    up1 = await client.post(
        "/api/v1/library/items/upload",
        headers=auth_headers,
        params={"institution_id": inst_id},
        files={"file": ("gauss_law.pdf", pdf_bytes, "application/pdf")},
        data={
            "title": "Gauss Law Handbook",
            "standard_id": str(std1.id),
            "subject_id": str(subj.id),
            "division_id": str(div_a.id),
            "resource_kind": "ebook",
            "chapter_tag": "Ch.1 Electrostatics",
            "exam_track": "JEE Main",
        },
    )
    assert up1.status_code == 201, up1.text
    item1 = up1.json()["item"]
    assert item1["page_count"] == 2
    assert item1["thumbnail_url"] == f"/api/v1/library/items/{item1['id']}/thumbnail"
    assert item1["sha256_checksum"]

    # 2. Upload identical bytes into Class XI -> blob deduplicated on disk
    up2 = await client.post(
        "/api/v1/library/items/upload",
        headers=auth_headers,
        params={"institution_id": inst_id},
        files={"file": ("gauss_copy.pdf", pdf_bytes, "application/pdf")},
        data={
            "title": "Gauss Bridge XI",
            "standard_id": str(std2.id),
            "subject_id": str(subj.id),
            "resource_kind": "notes",
        },
    )
    assert up2.status_code == 201
    item2 = up2.json()["item"]
    assert item2["sha256_checksum"] == item1["sha256_checksum"]

    sha = item1["sha256_checksum"]
    blob_path = Path(tmp_path / "lib_store" / "sha256" / sha[:2] / sha[2:4] / f"{sha}.pdf")
    assert blob_path.is_file()

    # 3. Verify thumbnail and HTTP 206 Partial Content streaming
    thumb_res = await client.get(item1["thumbnail_url"], headers=auth_headers, params={"institution_id": inst_id})
    assert thumb_res.status_code == 200
    assert thumb_res.headers["content-type"] == "image/webp"

    range_res = await client.get(
        item1["stream_url"],
        headers={**auth_headers, "Range": "bytes=0-127"},
        params={"institution_id": inst_id},
    )
    assert range_res.status_code == 206
    assert range_res.headers["content-range"].startswith("bytes 0-127/")
    assert len(range_res.content) == 128

    # 4. Student enrolled in Batch Beta should NOT see Batch Alpha-only item yet
    student_b, stu_b_headers = await _create_student_with_token(
        client, db, inst_id, std1.id, div_b.id, test_academic_year.id, is_demo=False
    )
    portal_before = await client.get("/api/v1/student-portal/study-materials", headers=stu_b_headers)
    assert portal_before.status_code == 200
    assert all(m["id"] != item1["id"] for m in portal_before.json()["materials"])

    # 5. Map item1 to Batch Beta via Rule 011 multi-scope endpoint -> now visible + watermarked download works!
    scope_res = await client.put(
        f"/api/v1/library/items/{item1['id']}/scopes",
        headers=auth_headers,
        params={"institution_id": inst_id},
        json=[{"standard_id": std1.id, "division_id": div_b.id}],
    )
    assert scope_res.status_code == 200

    portal_after = await client.get("/api/v1/student-portal/study-materials", headers=stu_b_headers)
    assert portal_after.status_code == 200
    assert any(m["id"] == item1["id"] for m in portal_after.json()["materials"])

    dl_res = await client.get(
        f"/api/v1/library/items/{item1['id']}/stream",
        headers=stu_b_headers,
        params={"download": "true"},
    )
    assert dl_res.status_code == 200
    assert dl_res.headers.get("x-watermark-token")
    assert dl_res.content.startswith(b"%PDF")

    # 6. Progress + bookmark + note + full-text keyword search
    prog_res = await client.post(
        f"/api/v1/library/items/{item1['id']}/progress",
        headers=stu_b_headers,
        json={"last_page": 2, "completion_pct": 100.0, "delta_time_seconds": 45},
    )
    assert prog_res.status_code == 200
    assert prog_res.json()["progress"]["is_completed"] is True

    search_res = await client.get(
        "/api/v1/library/items",
        headers=stu_b_headers,
        params={"search": "Numerical"},
    )
    assert search_res.status_code == 200
    assert any(it["id"] == item1["id"] for it in search_res.json()["items"])

    bm_res = await client.post(
        f"/api/v1/library/items/{item1['id']}/bookmarks",
        headers=stu_b_headers,
        json={"page_number": 2, "label": "Important PYQ"},
    )
    assert bm_res.status_code == 201

    ann_res = await client.post(
        f"/api/v1/library/items/{item1['id']}/annotations",
        headers=stu_b_headers,
        json={"page_number": 1, "color": "amber", "note_text": "Revise flux formula"},
    )
    assert ann_res.status_code == 201

    detail_res = await client.get(f"/api/v1/library/items/{item1['id']}", headers=stu_b_headers)
    assert detail_res.status_code == 200
    assert len(detail_res.json()["bookmarks"]) == 1
    assert len(detail_res.json()["annotations"]) == 1

    # 7. Delete item2 -> blob still exists for item1; delete item1 -> blob cleaned up cleanly
    del2 = await client.delete(f"/api/v1/library/items/{item2['id']}", headers=auth_headers, params={"institution_id": inst_id})
    assert del2.status_code == 200
    assert blob_path.is_file()

    del1 = await client.delete(f"/api/v1/library/items/{item1['id']}", headers=auth_headers, params={"institution_id": inst_id})
    assert del1.status_code == 200
    assert not blob_path.is_file()


@pytest.mark.asyncio
async def test_library_collections_policies_engagement_and_homework_bridge(
    client, db, auth_headers, test_institution, test_academic_year, tmp_path, monkeypatch
):
    monkeypatch.setenv("LIBRARY_UPLOAD_ROOT", str(tmp_path / "lib_store2"))
    inst_id = test_institution.id

    std = Standard(institution_id=inst_id, name="Std XII Science", level=12, is_active=True)
    db.add(std)
    await db.flush()
    div = Division(standard_id=std.id, name="Morning Batch", code="MORN", is_active=True)
    subj = Subject(standard_id=std.id, name="Chemistry", code="CHEM", is_active=True)
    db.add_all([div, subj])
    await db.commit()

    stu2, stu2_headers = await _create_student_with_token(client, db, inst_id, std.id, div.id, test_academic_year.id, is_demo=False)

    # Create external/link resource item
    cr = await client.post(
        "/api/v1/library/items",
        headers=auth_headers,
        params={"institution_id": inst_id},
        json={
            "standard_id": std.id,
            "subject_id": subj.id,
            "division_id": div.id,
            "title": "Organic Mechanisms Lecture",
            "file_type": "Video",
            "resource_kind": "video",
            "file_url": "https://cdn.example.com/chem/organic.mp4",
            "chapter_tag": "Aldehydes & Ketones",
        },
    )
    assert cr.status_code == 201
    item_id = cr.json()["item"]["id"]

    # Create playlist collection + add item
    col_res = await client.post(
        "/api/v1/library/collections",
        headers=auth_headers,
        params={"institution_id": inst_id},
        json={
            "title": "Organic Chemistry Sprint",
            "collection_type": "playlist",
            "standard_id": std.id,
            "subject_id": subj.id,
        },
    )
    assert col_res.status_code == 201
    col_id = col_res.json()["id"]

    add_ci = await client.post(
        f"/api/v1/library/collections/{col_id}/items",
        headers=auth_headers,
        params={"institution_id": inst_id},
        json={"material_id": item_id, "sequence_order": 1, "is_required": True},
    )
    assert add_ci.status_code == 201

    cols_list = await client.get("/api/v1/library/collections", headers=auth_headers, params={"institution_id": inst_id})
    assert cols_list.status_code == 200
    assert cols_list.json()["collections"][0]["item_count"] == 1

    # Persist policies in SSOT institution_settings
    pol_put = await client.put(
        "/api/v1/library/policies",
        headers=auth_headers,
        params={"institution_id": inst_id},
        json={"max_upload_mb": 75, "allow_offline_download": False, "enable_pdf_watermark": True},
    )
    assert pol_put.status_code == 200
    assert pol_put.json()["policies"]["max_upload_mb"] == 75
    assert pol_put.json()["policies"]["allow_offline_download"] is False

    pol_get = await client.get("/api/v1/library/policies", headers=auth_headers, params={"institution_id": inst_id})
    assert pol_get.status_code == 200
    assert pol_get.json()["policies"]["max_upload_mb"] == 75

    # Cohort analytics & engagement
    eng = await client.get(f"/api/v1/library/items/{item_id}/engagement", headers=auth_headers, params={"institution_id": inst_id})
    assert eng.status_code == 200
    assert eng.json()["total_target_students"] == 1
    assert eng.json()["unread_count"] == 1

    # 1-click Assign as Reading Homework bridge
    hw = await client.post(
        f"/api/v1/library/items/{item_id}/assign-homework",
        headers=auth_headers,
        params={"institution_id": inst_id},
        json={"standard_id": std.id, "division_id": div.id, "estimated_duration_minutes": 45},
    )
    assert hw.status_code == 201, hw.text
    assert hw.json()["assignment_code"].startswith("HW-")
    assignment_id = hw.json()["assignment_id"]

    # Completing reading progress auto-marks the linked reading_assignment Homework as submitted
    comp_res = await client.post(
        f"/api/v1/library/items/{item_id}/progress",
        headers=stu2_headers,
        json={"last_page": 1, "completion_pct": 100.0, "is_completed": True},
    )
    assert comp_res.status_code == 200
    assert comp_res.json()["progress"]["is_completed"] is True

    from sqlalchemy import select
    from app.models.homework import StudentHomeworkRecord

    rec_row = (
        await db.execute(
            select(StudentHomeworkRecord).where(
                StudentHomeworkRecord.assignment_id == assignment_id,
                StudentHomeworkRecord.student_id == stu2.id,
            )
        )
    ).scalar_one()
    assert rec_row.submission_status == "submitted"


@pytest.mark.asyncio
async def test_library_upload_canonical_only_subject_and_fk_validation(
    client, db, auth_headers, test_institution, test_academic_year, tmp_path, monkeypatch
):
    """
    Regression test for Desktop EXE 500 bug:
    - Consolidated `/api/v1/subjects/` returns canonical_subjects.id as `id` when no legacy Subject row exists.
    - Uploading/linking/filtering/updating/creating collections with a canonical-only subject_id OR explicit
      canonical_subject_id must succeed with 201/200 (never ForeignKeyViolationError 500), and invalid FKs must
      return clean 4xx without leaving orphan files on disk.
    """
    from sqlalchemy import func, select, text

    monkeypatch.setenv("LIBRARY_UPLOAD_ROOT", str(tmp_path / "lib_canon_store"))
    inst_id = test_institution.id
    suffix = uuid.uuid4().hex[:6]

    std8 = Standard(institution_id=inst_id, name=f"Standard 8 {suffix}", level=8, is_active=True)
    std10 = Standard(institution_id=inst_id, name=f"Standard 10 Demo {suffix}", level=10, is_active=True)
    db.add_all([std8, std10])
    await db.flush()

    div8 = Division(standard_id=std8.id, name="A", code=f"STD8A_{suffix}", is_active=True)
    demo_subj = Subject(standard_id=std10.id, name=f"Mathematics Demo {suffix}", code=f"MDEMO_{suffix}", is_active=True)
    db.add_all([div8, demo_subj])
    await db.flush()

    # Ensure new canonical_subjects IDs exceed any existing subjects.id (reproduces Desktop EXE where English=6 has no subjects row)
    max_subj_id = (await db.execute(select(func.coalesce(func.max(Subject.id), 0)))).scalar() or 0
    await db.execute(
        text("SELECT setval(pg_get_serial_sequence('canonical_subjects', 'id'), :next_val, true)"),
        {"next_val": int(max_subj_id) + 50},
    )

    canon_math = CanonicalSubject(
        institution_id=inst_id,
        name=f"LibCanonMath {suffix}",
        code=f"LCMATH_{suffix}",
        category="Core",
        is_active=True,
    )
    canon_eng = CanonicalSubject(
        institution_id=inst_id,
        name=f"LibCanonEnglish {suffix}",
        code=f"LCENG_{suffix}",
        category="Languages",
        is_active=True,
    )
    db.add_all([canon_math, canon_eng])
    await db.flush()

    # Desktop SubjectMapping has legacy_subject_id=None
    sm_eng = SubjectMapping(
        canonical_subject_id=canon_eng.id,
        standard_id=std8.id,
        display_name=canon_eng.name,
        legacy_subject_id=None,
        is_active=True,
    )
    sm_math = SubjectMapping(
        canonical_subject_id=canon_math.id,
        standard_id=std8.id,
        display_name=canon_math.name,
        legacy_subject_id=None,
        is_active=True,
    )
    db.add_all([sm_eng, sm_math])
    await db.commit()

    pdf_bytes = _build_sample_pdf_bytes("Class 8 English Textbook Unit 1")

    # 1. Exact Desktop EXE bug reproduction: caller sends canonical ID inside `subject_id` where no Subject row exists
    up_res = await client.post(
        "/api/v1/library/items/upload",
        headers=auth_headers,
        params={"institution_id": inst_id},
        files={"file": ("english_textbook.pdf", pdf_bytes, "application/pdf")},
        data={
            "title": "Class 8 English Textbook",
            "standard_id": str(std8.id),
            "subject_id": str(canon_eng.id),
            "resource_kind": "ebook",
            "file_type": "Notes",
        },
    )
    assert up_res.status_code == 201, up_res.text
    item = up_res.json()["item"]
    assert item["subject_id"] is None
    assert item["canonical_subject_id"] == canon_eng.id
    assert item["subject_mapping_id"] == sm_eng.id
    assert item["subject_name"] == canon_eng.name

    # 2. Filtering via subject_id=<canon_eng.id> in repository AND student-portal must find and name it canon_eng.name
    list_res = await client.get(
        "/api/v1/library/items",
        headers=auth_headers,
        params={"institution_id": inst_id, "subject_id": canon_eng.id},
    )
    assert list_res.status_code == 200
    assert any(it["id"] == item["id"] for it in list_res.json()["items"])

    _stu, stu_headers = await _create_student_with_token(
        client, db, inst_id, std8.id, div8.id, test_academic_year.id, is_demo=False
    )
    portal_res = await client.get(
        "/api/v1/student-portal/study-materials",
        headers=stu_headers,
        params={"subject_id": canon_eng.id},
    )
    assert portal_res.status_code == 200
    matched_portal = next((m for m in portal_res.json()["materials"] if m["id"] == item["id"]), None)
    assert matched_portal is not None
    assert matched_portal["subject_name"] == canon_eng.name

    # 3. ID collision safety: explicit canonical_subject_id + colliding subject_id from another standard must not attach demo_subj
    up_math = await client.post(
        "/api/v1/library/items/upload",
        headers=auth_headers,
        params={"institution_id": inst_id},
        files={"file": ("math8.pdf", _build_sample_pdf_bytes("Std 8 Mathematics"), "application/pdf")},
        data={
            "title": "Class 8 Math Workbook",
            "standard_id": str(std8.id),
            "subject_id": str(demo_subj.id),
            "canonical_subject_id": str(canon_math.id),
            "resource_kind": "notes",
        },
    )
    assert up_math.status_code == 201, up_math.text
    math_item = up_math.json()["item"]
    assert math_item["canonical_subject_id"] == canon_math.id
    assert math_item["subject_mapping_id"] == sm_math.id
    assert math_item["subject_id"] is None
    assert math_item["subject_name"] == canon_math.name

    # 4. Link item, update item, playlist collection, and legacy /study-materials alias with canonical-only ID
    link_res = await client.post(
        "/api/v1/library/items",
        headers=auth_headers,
        params={"institution_id": inst_id},
        json={
            "standard_id": std8.id,
            "subject_id": canon_eng.id,
            "title": "Grammar Video Guide",
            "file_url": "https://cdn.example.com/grammar.mp4",
            "resource_kind": "video",
        },
    )
    assert link_res.status_code == 201, link_res.text
    assert link_res.json()["item"]["canonical_subject_id"] == canon_eng.id

    col_res = await client.post(
        "/api/v1/library/collections",
        headers=auth_headers,
        params={"institution_id": inst_id},
        json={"title": "Class 8 English Pack", "standard_id": std8.id, "subject_id": canon_eng.id},
    )
    assert col_res.status_code == 201, col_res.text

    upd_res = await client.put(
        f"/api/v1/library/items/{link_res.json()['item']['id']}",
        headers=auth_headers,
        params={"institution_id": inst_id},
        json={"canonical_subject_id": canon_math.id},
    )
    assert upd_res.status_code == 200
    assert upd_res.json()["item"]["canonical_subject_id"] == canon_math.id
    assert upd_res.json()["item"]["subject_id"] is None

    # 5. Invalid subject_id must return 404 (not 500) and leave ZERO orphan blobs on disk
    bad_bytes = _build_sample_pdf_bytes("Should Not Persist Orphan Blob")
    import hashlib

    bad_sha = hashlib.sha256(bad_bytes).hexdigest()
    bad_res = await client.post(
        "/api/v1/library/items/upload",
        headers=auth_headers,
        params={"institution_id": inst_id},
        files={"file": ("orphan_test.pdf", bad_bytes, "application/pdf")},
        data={
            "title": "Invalid Subject Test",
            "standard_id": str(std8.id),
            "subject_id": "99999999",
        },
    )
    assert bad_res.status_code == 404
    orphan_blob = Path(tmp_path / "lib_canon_store" / "sha256" / bad_sha[:2] / bad_sha[2:4] / f"{bad_sha}.pdf")
    assert not orphan_blob.exists()
