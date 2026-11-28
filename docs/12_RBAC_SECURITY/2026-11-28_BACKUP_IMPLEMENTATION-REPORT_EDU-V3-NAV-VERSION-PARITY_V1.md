---
title: "Navigation SSOT Sync, Version Parity Telemetry, and .edu v3 Identity-Bound Encrypted Backup & Restore"
module: "12_RBAC_SECURITY"
category: "IMPLEMENTATION-REPORT"
document_type: "REPORT"
product: "PrathamOne EduOS"
edition: "Coaching Institute Edition"
version: "1.0.0"
doc_version: "1.0"
created_date: "2026-11-28"
updated_date: "2026-11-28"
author: "Jawahar R Mallah"
organization: "Smritisys & AITDL Networks"
status: "Approved"
tags: ["edu-v3", "encryption", "backup", "navigation", "ssot", "alembic", "version-parity"]
entities: ["UserNavigationPreference", "InstitutionSetting", "AuditLog"]
api_routes: ["/api/v1/navigation/preferences", "/api/v1/backup/create", "/api/v1/backup/inspect", "/api/v1/backup/restore", "/api/v1/help/system-info", "/health"]
related_modules: ["13_SYSADMIN_SETTINGS", "18_TESTING_QA"]
---

# Navigation SSOT Sync, Version Parity Telemetry & `.edu v3` Encrypted Backup/Restore

## 1. Navigation Menu Pinning SSOT Fix
- Synchronized `CANONICAL_MODULES` in `backend/app/services/navigation_service.py` with `CANONICAL_MODULE_REGISTRY` in `frontend/src/config/modules.ts`, adding `catalogue` (`catalogue_*`), `academic_catalogue`, `fees_payments`, `expenses` (`expenses_*`), `planning` (`planning_*`), `eduboard`, `install`, `video_studio`, and `housekeeping_edu_wizard`.
- Eliminated silent server-side stripping of newer menu keys during `PUT /api/v1/navigation/preferences` in `my_menu_only`, `hybrid`, and `standard` modes.

## 2. Frontend / Backend / Live DB Schema Parity
- Extended `GET /health` (`backend/app/main.py`) with `build_number`, live `db_alembic_version`, and `schema_aligned`.
- Extended `GET /api/v1/help/system-info` (`backend/app/api/v1/endpoints/help.py` & `backend/app/services/help_service.py`) and `frontend/src/components/help/SystemInfoSection.tsx` to compare Frontend Bundle Version, Backend API Version, Live DB `alembic_version`, and Expected Alembic Head with explicit `Aligned` / `Conflict Detected` status.

## 3. Proprietary `.edu v3` Identity-Bound Encrypted Backup & Restore
- **Hard Ban & Zero Temp-File Policy:** All raw `.dump`, `.sql`, and unencrypted `.zip` exports and uploads are blocked across `housekeeping_service.py`, `housekeeping.py`, `backup.py`, `scripts/db_backup.py`, `updater_service.py`, and `installer/prathamone_setup.iss`.
- **RAM Streaming:** `pg_dump -Fc` is captured strictly via `stdout=subprocess.PIPE`, encrypted immediately in RAM with AES-256-GCM, and `pg_restore` reads decrypted bytes strictly via `stdin=subprocess.PIPE`.
- **Binary Envelope & 3 Key Slots (`backend/app/services/edu_backup_crypto.py`):** Magic header `POEDU\x03\x00\x00`, HMAC-SHA256 authenticated `manifest.json` (`format_version: "3.0"`, `app_version`, `alembic_head`, masked `license_hint`, masked `email_hint`), plus Slot 1 (Offline License PBKDF2-HMAC-SHA256 600,000), Slot 2 (Registered Email OTP Recovery), and Slot 3 (Offline SmritiSys X25519 Escrow).
- **Same-or-Higher Semantic Version Gate (`backend/app/api/v1/endpoints/backup.py` & `frontend/src/pages/BackupRestore.tsx`):** Rejects restoring backups from newer app versions with HTTP `409` before decryption, pipes same-version restores directly into `pg_restore`, and auto-runs `alembic upgrade head` for older backups (`target_version > backup_version`).
