---
title: "PrathamOne EduOS v1.206.0 Implementation Report — Off-Campus Zero-Knowledge Parent Snapshot Relay, Report Card PDFs & Multi-Branch Director Rollup"
module: "19_RELEASES_CHANGELOG"
category: "IMPLEMENTATION-REPORT"
document_type: "REPORT"
product: "PrathamOne EduOS"
edition: "Coaching Institute Edition"
version: "1.0.0"
doc_version: "1.0"
created_date: "2026-12-03"
updated_date: "2026-12-03"
author: "Jawahar R Mallah"
organization: "Smritisys & AITDL Networks"
status: "Approved"
tags: ["v1.206.0", "report-card-pdf", "zero-knowledge-relay", "e2ee", "multi-branch", "director-rollup", "alembic-066"]
entities: ["BranchDigestSnapshot", "InstitutionBranch", "SharedDocumentToken"]
api_routes: ["/api/v1/examinations/{exam_id}/report-card/{student_id}/pdf", "/api/v1/communication/shared-doc/{token}/pdf", "/api/v1/institutions/{institution_id}/branch-rollup", "/api/v1/institutions/{institution_id}/branch-rollup/sync-local", "/api/v1/institutions/{institution_id}/branch-rollup/ingest"]
related_modules: ["08_EXAMINATION", "13_SYSADMIN_SETTINGS", "15_INTEGRATIONS", "16_DATABASE_API", "19_RELEASES_CHANGELOG"]
---

# PrathamOne EduOS v1.206.0 Implementation Report

## 1. Track A Completion — Report Card PDF & Off-Campus Zero-Knowledge Cloud Relay

1. **A4 Examination Report Card PDF Engine:**
   - Added [report_card_pdf_service.py](file:///f:/PrashantAcademy/backend/app/services/report_card_pdf_service.py) using PyMuPDF (`fitz.Story`) to generate clean, standalone A4 Report Card PDFs.
   - Added authenticated download endpoint `GET /api/v1/examinations/{exam_id}/report-card/{student_id}/pdf` in [examinations.py](file:///f:/PrashantAcademy/backend/app/api/v1/endpoints/examinations.py).
   - Extended `GET /api/v1/communication/shared-doc/{token}/pdf` in [communication.py](file:///f:/PrashantAcademy/backend/app/api/v1/endpoints/communication.py) to support `REPORT_CARD` alongside `RECEIPT`.

2. **Client-Side Zero-Knowledge AES-256-GCM Parent Snapshot Relay (`prathamone.com`):**
   - Added [cloudSnapshotRelay.ts](file:///f:/PrashantAcademy/frontend/src/utils/cloudSnapshotRelay.ts) to encrypt fetched Fee Receipt & Report Card PDF blobs locally in the browser using `AES-GCM` (`256-bit` random key + `12-byte` IV).
   - Decryption key `#k=<key>` remains strictly inside the URL fragment and is never transmitted over HTTP; [ShareModal.tsx](file:///f:/PrashantAcademy/frontend/src/components/ShareModal.tsx), [ReportCardModal.tsx](file:///f:/PrashantAcademy/frontend/src/components/ReportCardModal.tsx), and [PaymentReceiptView.tsx](file:///f:/PrashantAcademy/frontend/src/components/PaymentReceiptView.tsx) expose 1-click off-campus parent link generation + WhatsApp sharing.

## 2. Track B Completion — Multi-Branch Director Cloud Rollup

1. **Canonical Snapshot Schema (`branch_digest_snapshots`):**
   - Added `BranchDigestSnapshot` ORM model in [institution.py](file:///f:/PrashantAcademy/backend/app/models/institution.py) and linear Alembic migration [066_branch_digest_snapshots.py](file:///f:/PrashantAcademy/backend/alembic/versions/066_branch_digest_snapshots.py).

2. **Rollup Aggregation Service & API:**
   - Implemented [branch_rollup_service.py](file:///f:/PrashantAcademy/backend/app/services/branch_rollup_service.py) (`compute_local_branch_digest`, `sync_local_branch_digest`, `upsert_branch_digest`, `get_director_branch_rollup`) strictly aggregating counts and financial totals without transferring raw student PII.
   - Added `/api/v1/institutions/{institution_id}/branch-rollup`, `/sync-local`, and `/ingest` endpoints in [institutions.py](file:///f:/PrashantAcademy/backend/app/api/v1/endpoints/institutions.py).
   - Added [BranchRollupPanel.tsx](file:///f:/PrashantAcademy/frontend/src/components/BranchRollupPanel.tsx) inside [Settings.tsx](file:///f:/PrashantAcademy/frontend/src/pages/Settings.tsx) (`Profile -> Branches`) with consolidated KPIs, local sync, digest JSON export, and satellite branch JSON import.
