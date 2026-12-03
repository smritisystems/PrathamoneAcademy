---
title: "PrathamOne EduOS v1.207.0 Implementation Report — Unattended Director Hub Auto-Sync, Student Statement PDF & E2EE Student Relay"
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
tags: ["v1.207.0", "student-statement-pdf", "zero-knowledge-relay", "branch-rollup", "hmac-sha256", "auto-sync", "commercial-skus"]
entities: ["BranchDigestSnapshot", "InstitutionSetting", "SharedDocumentToken", "Student"]
api_routes: ["/api/v1/students/{student_id}/statement-pdf", "/api/v1/communication/shared-doc/{token}/pdf", "/api/v1/institutions/{institution_id}/branch-rollup/config", "/api/v1/institutions/{institution_id}/branch-rollup/push-hub", "/api/v1/institutions/{institution_id}/branch-rollup/webhook-ingest"]
related_modules: ["04_STUDENT_MANAGEMENT", "13_SYSADMIN_SETTINGS", "15_INTEGRATIONS", "16_DATABASE_API", "19_RELEASES_CHANGELOG"]
---

# PrathamOne EduOS v1.207.0 Implementation Report

## 1. Track A+ Completion — Student Statement PDF & Off-Campus E2EE Relay

1. **Consolidated Student Statement A4 PDF (`report_card_pdf_service.py`):**
   - Implemented `StudentStatementPdfService.generate_statement_pdf`, `sanitize_statement_filename`, and async `build_student_statement_payload` in [report_card_pdf_service.py](file:///f:/PrashantAcademy/backend/app/services/report_card_pdf_service.py) using PyMuPDF (`fitz.Story`) and `io.BytesIO()`.
   - Added authenticated download route `GET /api/v1/students/{student_id}/statement-pdf` in [students.py](file:///f:/PrashantAcademy/backend/app/api/v1/endpoints/students.py).
   - Extended `GET /api/v1/communication/shared-doc/{token}/pdf` in [communication.py](file:///f:/PrashantAcademy/backend/app/api/v1/endpoints/communication.py) to serve `STUDENT_PROFILE` and `FEE_STATEMENT` PDFs.

2. **Student Workspace & Off-Campus AES-256-GCM Relay:**
   - Added `studentsApi.downloadStatementPdf` in [endpoints.ts](file:///f:/PrashantAcademy/frontend/src/api/endpoints.ts).
   - Wired **Statement PDF** action and `<ShareModal onFetchPdfBlob cloudFilename onDownload />` in [StudentDetail.tsx](file:///f:/PrashantAcademy/frontend/src/pages/StudentDetail.tsx), enabling 1-click zero-knowledge parent PDF links alongside Fee Receipts and Report Cards.

## 2. Track B+ Completion — Unattended Multi-Branch Director Hub Auto-Sync

1. **Encrypted Hub Sync Settings & HMAC-SHA256 Signing (`branch_rollup_service.py`):**
   - Added variable-length AES-GCM sealing (`_encrypt_hub_secret` / `_decrypt_hub_secret`), canonical `sign_branch_digest_payload` / `verify_branch_digest_signature`, `get_branch_rollup_sync_config`, `update_branch_rollup_sync_config`, `push_local_branch_digest_to_hub`, and background scheduler `run_branch_rollup_auto_sync_daemon` (`main.py` startup).
   - Settings reuse canonical `InstitutionSetting` (`category="branch_rollup"`, keys prefixed `"branch_rollup.*"`).

2. **Branch Rollup Hub API & UI (`institutions.py`, `BranchRollupPanel.tsx`):**
   - Added `GET / PUT /{institution_id}/branch-rollup/config`, `POST /{institution_id}/branch-rollup/push-hub`, and `@public_router.post("/{institution_id}/branch-rollup/webhook-ingest")` verifying `X-Branch-Digest-Signature`.
   - Added collapsible **Hub Auto-Sync** settings panel and **Push Live to Hub** button in [BranchRollupPanel.tsx](file:///f:/PrashantAcademy/frontend/src/components/BranchRollupPanel.tsx).

## 3. Commercial Control Plane & Release Verification

1. **Production SKU Catalog Live (`smritisys-website`):**
   - Resolved dependency advisory (`ws` override), merged PR #18 (`9515060`), and completed production D1 migration `0038_prathamone_commercial_editions.sql` via `deploy-d1-operations.yml` (`47032188483`).
