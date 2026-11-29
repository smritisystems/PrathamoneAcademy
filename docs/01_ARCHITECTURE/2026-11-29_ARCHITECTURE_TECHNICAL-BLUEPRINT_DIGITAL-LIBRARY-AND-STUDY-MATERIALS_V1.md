---
title: "Digital Library & Study Materials Unified Architectural Blueprint"
module: "01_ARCHITECTURE"
category: "TECHNICAL-BLUEPRINT"
document_type: "SPECIFICATION"
product: "PrathamOne EduOS"
edition: "Coaching Institute Edition"
version: "1.0.0"
doc_version: "1.0"
created_date: "2026-11-29"
updated_date: "2026-11-29"
author: "Jawahar R Mallah"
organization: "Smritisys & AITDL Networks"
status: "Approved"
tags: ["digital-library", "study-materials", "ssot", "pdfjs", "pymupdf", "eduboard", "homework", "desktop-exe", "rule-011"]
entities: ["StudyMaterial", "LibraryCollection", "LibraryCollectionItem", "LibraryResourceScope", "LibraryReadingProgress", "LibraryBookmark", "LibraryAnnotation", "LibraryAccessLog", "InstitutionSetting"]
api_routes: ["/api/v1/study-materials", "/api/v1/library", "/api/v1/student-portal/study-materials"]
related_modules: ["03_ACADEMIC_MANAGEMENT", "04_STUDENT_MANAGEMENT", "05_TEACHER_MANAGEMENT", "08_EXAMINATION", "17_UI_UX_DESIGN"]
---

# PRATHAMONE EduOS — DIGITAL LIBRARY & STUDY MATERIALS ARCHITECTURAL BLUEPRINT

**Product:** PrathamOne EduOS — Coaching Institute Edition  
**Architect:** Jawahar R. Mallah (`Smritisys & AITDL Networks`)  
**Created:** 2026-11-29  
**Governance Alignment:** SSOT (`Rule 001`–`009`), View-First (`Rule 010`), Data Deduplication (`Rule 011`), Release Hygiene (`Rule 012`), Desktop In-Place Upgrade (`Rule 013`), Sleek UI/UX (`Rule 014`), Gate 1 `.pyd` Compilation (`Rule 018`)

---

## 1. Executive Decision: Single Source of Truth Unification

Under **Rule 001**, **Rule 002**, and **Rule 011**, PrathamOne EduOS MUST NOT create a disconnected `books` or parallel `digital_library` master table alongside `study_materials`. Instead, the existing `StudyMaterial` (`study_materials`) entity and `/courses` workspace evolve into the unified **Digital Library & Study Materials** system (`/library`, with `/courses` retained as a backward-compatible alias).

### Verified Gaps Resolved by This Architecture
1. **Multi-Tenant & Demo Scoping Fix (`student_portal.py`):** `GET /api/v1/student-portal/study-materials` previously queried `StudyMaterial` without filtering by `institution_id`, `division_id`, or `is_demo`. Service-layer enforcement locks all student reads to the active tenant, demo/production isolation, and batch enrollment scopes.
2. **Real Multipart Binary Upload & Range Streaming (`study_materials.py`):** Upgrades metadata-only JSON CRUD (`file_url` strings) to full binary upload, SHA-256 content-addressable deduplication, PDF/document extraction, and HTTP `206 Partial Content` streaming.
3. **Desktop In-Place Upgrade Persistence (`Rule 013`):** Binary assets and generated thumbnails are stored strictly under `<PRATHAM_DATA_ROOT>/uploads/library` (mirroring `run_server.py` and `housekeeping_service.py`), preserving all user uploads across installer upgrades and backup archives.
4. **CSP & PWA Compliance (`nginx.conf`, `sw.js`):** Respects `object-src 'none'` by rendering documents through the in-app `pdfjs-dist` `<canvas>` reader (rather than `<embed>`/`<object>`), and respects network-only `/api/*` Service Worker rules by storing pinned offline packs in scoped **IndexedDB** (purged on `prashant-logout`).
5. **Elimination of Mock State:** Replaces hardcoded `COACHING_PROGRAMS` syllabi and non-persisted `Storage Policies` in `Courses.tsx`, plus mock `Examinations.tsx` `papers` cards, with live database-backed Library entities and `institution_settings` (`category='library'`).

---

## 2. Database Schema Classification (`Rule 004`)

| Classification | Entity / Table | Purpose & Key Columns |
| :--- | :--- | :--- |
| **Master** | `StudyMaterial` (`study_materials`, evolved) | Authoritative resource record. Preserves existing FK spine (`institution_id`, `standard_id`, `subject_id`, `subject_mapping_id`, `division_id`) and adds `resource_kind` (`ebook` \| `notes` \| `pyq` \| `video` \| `audio` \| `slides` \| `eduboard_recording`), `canonical_subject_id`, `board_id`, `academic_year_id`, `uploaded_by_user_id`, `sha256_checksum`, `storage_path`, `mime_type`, `original_filename`, `page_count`, `duration_seconds`, `thumbnail_path`, `chapter_tag`, `exam_track`, `tags_json`, `status` (`draft` \| `published` \| `archived`), `allow_download`, `is_demo`, `data_environment`, `search_text`. |
| **Master** | `LibraryCollection` (`library_collections`) | Curated syllabus playlists, chapter packs, and PYQ bundles (`institution_id`, `created_by_user_id`, `academic_year_id`, `standard_id`, `subject_id`, `canonical_subject_id`, `title`, `description`, `collection_type`, `sort_order`, `is_published`, `is_demo`). |
| **Relationship** | `LibraryCollectionItem` (`library_collection_items`) | Orders items inside a collection (`collection_id`, `material_id`, `sequence_order`, `is_required`, `notes`). |
| **Relationship** | `LibraryResourceScope` (`library_resource_scopes`) | **Rule 011** multi-mapping table allowing one uploaded file to serve multiple boards, standards, divisions, academic years, or subject mappings without duplicating DB records or binaries. |
| **Transaction** | `LibraryReadingProgress` (`library_reading_progress`) | Student/user resume & completion telemetry (`institution_id`, `material_id`, `student_id`, `user_id`, `last_page`, `last_position_seconds`, `completion_pct`, `total_time_seconds`, `is_completed`, `last_opened_at`). |
| **Transaction** | `LibraryBookmark` (`library_bookmarks`) | User-owned page/timestamp bookmarks (`material_id`, `user_id`, `student_id`, `page_number`, `timestamp_seconds`, `label`). |
| **Transaction** | `LibraryAnnotation` (`library_annotations`) | Personal study highlights/notes or teacher-shared class annotations tied to `page_number` / `timestamp_seconds` and JSON anchor payload. |
| **Ledger** | `LibraryAccessLog` (`library_access_logs`) | Immutable view, stream, and watermarked download audit events (`institution_id`, `material_id`, `user_id`, `student_id`, `action`, `watermark_token`, `created_at`). |
| **Configuration** | `InstitutionSetting` (`institution_settings`) | `category='library'` persisted policies (`max_upload_mb`, `allow_offline_download`, `enable_pdf_watermark`, `allowed_mime_types`, `enable_student_annotations`). |

---

## 3. Storage, Streaming & Security Architecture

### 3.1 Upgrade-Safe Storage Layout (`PRATHAM_DATA_ROOT`)
```
<PRATHAM_DATA_ROOT>/
├── data/                 # Embedded PostgreSQL cluster (Rule 013 preserved)
├── backups/              # Encrypted archives + uploads manifest
├── logs/
└── uploads/
    └── library/
        ├── sha256/       # Content-addressed binaries: <ab>/<cd>/<sha256>.<ext>
        ├── thumbs/       # Generated WebP cover thumbnails: <sha256>.webp
        └── watermarked/  # Optional ephemeral/cache artifacts (never canonical)
```
- **Deduplication (`Rule 011`):** Compute SHA-256 while streaming uploads to disk; reuse existing blob path when checksum matches while creating tenant-isolated `StudyMaterial` / `LibraryResourceScope` metadata as needed.
- **PDF Intelligence (`PyMuPDF` / `fitz`):** Automatically extract `page_count`, render page-1 thumbnail to WebP (`Pillow`), and extract normalized plain text for full-text search.
- **Dynamic Watermarking:** When `enable_pdf_watermark=true` and requester is a student, stream a dynamically stamped PDF containing `Student Name • Admission No • Batch • Timestamp • Watermark Token` via PyMuPDF without altering the canonical source PDF.
- **HTTP `206` Range Streaming:** Dedicated `/api/v1/library/items/{id}/stream` and `/api/v1/study-materials/{id}/stream` endpoints support `Range: bytes=...` headers for instant seeking in large textbooks, lecture videos, and audio revision tracks.

### 3.2 RBAC & Scope Governance
- **Seeded Permissions (`permissions_seed.py`):**
  - `library:view`, `library:upload`, `library:curate`, `library:manage_scopes`, `library:analytics`, `library:policy`, `library:delete`.
- **Teacher Scope Validation:** Reuse `validate_teacher_scope` discipline from `homework_service.py` so teachers manage materials for their assigned subjects/divisions, while Admin/Principal/Coordinator can curate across batches.
- **Edit Mode (`Rule 010`):** Creating, editing, scope-mapping, collection sequencing, deleting, and changing Storage Policies strictly require active `<EditModeBar scope="academic:study_materials" />`. Learner actions (bookmarks, reading progress, personal highlights, offline pins) remain accessible in Student View Mode scoped strictly to the logged-in learner.

---

## 4. High-Impact Student & Teacher Ecosystem Workflows

### 4.1 Student Workflows
1. **Unified In-App Reader (`pdfjs-dist` + HTML5 Media):** Split/flip/vertical PDF viewer with day/sepia/dark modes, keyword search across PDF pages, outline jump, and cross-session `"Resume from Page 42 / 14:20"`.
2. **Annotations & Bookmarks:** Color-coded page highlights, timestamp bookmarks, and revision flashcards linked back to exact pages.
3. **"Ask Doubt from This Page" -> `ChatRoom` (`BATCH_DOUBT`):** Pre-populates the batch doubt room composer with resource reference, chapter, and page/timestamp citation.
4. **Offline Study Packs (IndexedDB):** Download authorized resources locally into a user/tenant-scoped IndexedDB store for airplane/commute study, wiped cleanly on `prashant-logout`.

### 4.2 Teacher & Exam Workflows
1. **Curated Syllabus Playlists:** Sequence chapter slides -> lecture recording -> worksheet -> PYQ paper with required reading milestones (`library_collections`).
2. **1-Click "Assign as Reading Homework":** Spawns a `HomeworkAssignment` (`assignment_type='reading_assignment'`) linked to `library_item_id`, automatically surfacing reading completion percentages (`>=90%`) in the Homework tracker.
3. **2-Way `EduBoard` Bridge:** Import Library PDF pages straight into `EduBoardWorkspace`, and publish completed annotated class boards directly back to the batch's Digital Library folder.
4. **Cohort Engagement Radar (`Rule 014` 44px Ribbon):** Surface live class read rate, unread students list before exams, and top referenced chapters inside `/library` and linked from `TeacherManagement` / `TeacherProfilePage`.
5. **Live Exam Question Paper Bank:** Connect `Examinations` Question Papers tab directly to `resource_kind='pyq'` Library items instead of hardcoded placeholders.

---

## 5. Phased Implementation Plan

1. **Phase 1 — SSOT Foundation, `PRATHAM_DATA_ROOT` Storage, Upload & Scope Security:**
   - Alembic migration evolving `study_materials` + creating `library_collections`, `library_collection_items`, `library_resource_scopes`, `library_reading_progress`, `library_bookmarks`, `library_annotations`, and `library_access_logs`.
   - Seed `library:*` permissions in `permissions_seed.py` & migrate `institution_settings` defaults for `category='library'`.
   - Implement `library_service.py` (multipart upload, SHA-256 deduplication, PyMuPDF page count/thumbnail/text extraction, HTTP `206` Range streaming, teacher scope validation).
   - Mount `/api/v1/library` router alongside backward-compatible `/api/v1/study-materials` and patch `student_portal.py` tenant/batch/demo isolation.
2. **Phase 2 — Unified `/library` Workspace, In-App `pdfjs-dist` Reader & Teacher Curation:**
   - Build `<LibraryReaderModal />` (`pdfjs-dist` `<canvas>` viewer + media player + bookmarks + progress sync).
   - Upgrade `Courses.tsx` to sleek **Digital Library** (`<=120px` header, `<=44px` KPI ribbon, real file upload, multi-batch mapping drawer, playlist builder, persisted storage policies) and upgrade `StudentDashboard.tsx` `materials` tab + `Examinations.tsx` `papers` tab.
3. **Phase 3 — Watermarking, Full-Text Search, Offline IndexedDB & Cross-Module Bridges:**
   - Dynamic per-student PDF watermarking via PyMuPDF, indexed full-text search API, IndexedDB offline packs cleared on `prashant-logout`, `"Ask Doubt from Page"` -> `ChatRoom`, Homework `"reading_assignment"` sync, and EduBoard 2-way bridge.
   - Verify backup coverage of `<PRATHAM_DATA_ROOT>/uploads/library` and execute Gate 1 Cython `.pyd` release verification (`Rule 017` & `Rule 018`).
