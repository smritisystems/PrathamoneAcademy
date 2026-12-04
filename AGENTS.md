# PRATHAMONE EduOS — AI AGENT GOVERNANCE & ENGINEERING DIRECTIVE

**Product:** PrathamOne EduOS  
**Edition:** Coaching Institute Edition  
**Baseline Version:** 1.0.0  
**Product Architect:** Jawahar R Mallah  
**Organization:** Smritisys & AITDL Networks  
**Policy Status:** MANDATORY — ALL REPOSITORY WORKFLOWS & CODING AGENTS  

---

## 1. MISSION & PRODUCT IDENTITY

You are working on **PrathamOne EduOS** (Coaching Institute Edition), an enterprise-grade education operating system built with:
- **Backend:** Python 3.11+, FastAPI, SQLAlchemy (Async), PostgreSQL 16, Alembic
- **Frontend:** React 18, TypeScript, Vite, Tailwind CSS, Lucide Icons
- **Infrastructure:** Docker Compose, Nginx, Healthchecks, Automated Migrations

All code, documents, and interactions must strictly respect product branding:
- Product Name: **PrathamOne EduOS**
- Baseline Version: **1.0.0**
- Organization: **Smritisys & AITDL Networks**
- Product Architect: **Jawahar R Mallah**

---

## 2. MANDATORY SINGLE SOURCE OF TRUTH (SSOT) & ANTI-DUPLICATION POLICY

Before writing any new code, you MUST comply with the 10 Non-Negotiable SSOT Rules:

1. **RULE 001 — Single Source of Truth:** Every business entity has ONE authoritative source. Never maintain duplicate master copies.
2. **RULE 002 — Mandatory Reuse Before Creation:** Before creating any table, column, model, API, service, component, hook, or utility, you MUST search the codebase (`python tools/docs_manager.py search --entity <Name>` or inspect `backend/app/models/`, `services/`, `components/`). Extend or reuse existing functionality.
3. **RULE 003 — No Duplicate Master Tables:** `users` is the canonical person master for teachers, staff, admins, accountants. `students` is the canonical student master.
4. **RULE 004 — Strict Entity Classification:** Explicitly categorize tables into Master, Relationship, Transaction, Ledger, Configuration, Snapshot, or Cache.
5. **RULE 005 — One Person, One Identity:** Link teachers, staff, and payroll to `users.id`.
6. **RULE 006 — One Business Logic Implementation:** Calculations (payroll, fees, tax, attendance) belong in domain services (`backend/app/services/`). Frontend does not duplicate backend calculations for persistence.
7. **RULE 007 — One API Responsibility:** Extend existing REST routers under `/api/v1/` instead of duplicating CRUD endpoints.
8. **RULE 008 — Shared Frontend Components:** Search and reuse `frontend/src/components/common/` before creating new forms, tables, modals, or selectors.
9. **RULE 009 — Centralized Configuration:** Institute settings in `institute_settings`, system configs in `system_settings`, product version in `config.py`.
10. **RULE 010 — Global View-First & Explicit Edit Mode Governance:** View Mode is the default across all application workspaces, pages, forms, and profiles. No user may create, update, or delete records without explicitly activating scoped Edit Mode. Deletions strictly require active Edit Mode, role authorization, modal confirmation, and historical financial ledger immutability enforcement. Navigation and logout automatically reset state to View Mode.
11. **RULE 011 — Mandatory Data Deduplication & Canonical Master Reuse:** All shared entities (subjects, fee categories, academic years, standards) must be registered once in their canonical master table and reused across grades, boards, and curricula via mapping relationships. No shared entity record may be duplicated merely because it appears in multiple standards. Historical ledger snapshots (receipts, issued invoices, exam marks) must be preserved as immutable records and never replaced with dynamic joins.
12. **RULE 012 — Automated Release Hygiene & Production Artifact Whitelisting:** Production distribution payloads (`dist/`, installer packages, and container images) must strictly contain only whitelisted runtime binaries, compiled assets, and production configs as specified in `installer/release_whitelist.json`. Never bundle development documentation, markdown tutorials, raw artwork drafts, video recordings (`.mp4`, `.mov`, `.avi`), test suites, cache files (`.pytest_cache`, `__pycache__`), or local secrets (`.env`). Always run `python scripts/check_release_hygiene.py` prior to releasing or bundling any `.exe` or container image.
13. **RULE 013 — Non-Destructive Desktop In-Place Upgrades & Installer Governance:** When a newer release is installed over an existing installation, the installer must strictly preserve `{app}\data` (PostgreSQL cluster), `{app}\.env`, and institutional assets. Redundant onboarding wizard pages (admin password, institute profile, academic boards) MUST be skipped automatically during an upgrade. The installer must take an automated `pg_dump` backup snapshot prior to file replacement, and launcher startup must auto-execute `alembic upgrade head` for zero-touch schema evolution. Existing clients must be advised to never uninstall before upgrading.
14. **RULE 014 — Global Sleek UI/UX Design System & Anti-Vertical-Bloat Governance:** Viewport efficiency and above-the-fold content priority are non-negotiable across all operational workspaces. Workspaces must never stack more than 2 header layers (Global Header at 48px + Workspace Command Deck at ≤72px; combined ≤120px). Sub-tabs must never inherit out-of-context buttons or filter bars (e.g. `+ Create Batch` appearing on Timetable). Telemetry metrics, KPIs, and live radars must be consolidated into single-surface ribbons (≤44px height). The global design standard mandates Linear/Stripe/Vercel grade aesthetics: global ultra-thin 6px scrollbars (zero Windows native triangle buttons), soft pastel badge tints, monospace numeric/timing chips, and minimalist `—` empty state markers. Never render unstyled raw text slogans in headers or duplicate mock identity headers.
15. **RULE 015 — Operational Data Integrity & Time Schedule Normalization Governance:** All academic schedule records (`timetable_entries`) must strictly conform to operational institutional hours (`06:00` to `22:00`). No migration, fixture, or user input may commit midnight (`00:xx`) or chronologically inverted time slots. Dynamic matrix and calendar generators must validate slot bounds, prevent irregular period anchoring, and enforce strict ascending order.
16. **RULE 016 — Software Licensing, Anti-Tamper Binary Integrity & Tenant-Neutral Release Governance:** Physical hardware-bound licenses (`PRATHAM-*`) must never fall back to stored DB `installation_id` values on hardware mismatch (preventing PostgreSQL `data/` cloning bypasses). `TRAINING` mode must enforce bounded sandbox claims (`max_students=50`, `max_staff=20`, `seats=10`). Release builds must embed a runtime SHA-256 `.pyd` manifest inside `prathamone_backend.exe`, reject unknown-hardware collisions, keep code tenant-neutral (`PrathamOne EduOS`), and stream-scan every binary (including `>50 MB` executables) during ADR-009 Gate 4.

Full specifications:
- [docs/25_BUSINESS_REQUIREMENTS/2026-11-06_GLOBAL_POLICY_SINGLE-SOURCE-OF-TRUTH-GOVERNANCE_V1.md](file:///f:/PrashantAcademy/docs/25_BUSINESS_REQUIREMENTS/2026-11-06_GLOBAL_POLICY_SINGLE-SOURCE-OF-TRUTH-GOVERNANCE_V1.md)
- [docs/25_BUSINESS_REQUIREMENTS/2026-11-09_GLOBAL_POLICY_DATA-DEDUPLICATION-AND-MAPPING-GOVERNANCE_V1.md](file:///f:/PrashantAcademy/docs/25_BUSINESS_REQUIREMENTS/2026-11-09_GLOBAL_POLICY_DATA-DEDUPLICATION-AND-MAPPING-GOVERNANCE_V1.md)
- [docs/25_BUSINESS_REQUIREMENTS/2026-11-21_GLOBAL_POLICY_IN-PLACE-UPGRADES-AND-DESKTOP-INSTALLER-GOVERNANCE_V1.md](file:///f:/PrashantAcademy/docs/25_BUSINESS_REQUIREMENTS/2026-11-21_GLOBAL_POLICY_IN-PLACE-UPGRADES-AND-DESKTOP-INSTALLER-GOVERNANCE_V1.md)
- [docs/25_BUSINESS_REQUIREMENTS/2026-11-22_GLOBAL_POLICY_SLEEK-UI-UX-AND-ACADEMIC-DATA-INTEGRITY-GOVERNANCE_V1.md](file:///f:/PrashantAcademy/docs/25_BUSINESS_REQUIREMENTS/2026-11-22_GLOBAL_POLICY_SLEEK-UI-UX-AND-ACADEMIC-DATA-INTEGRITY-GOVERNANCE_V1.md)
- [docs/25_BUSINESS_REQUIREMENTS/2026-11-25_GLOBAL_POLICY_SOFTWARE-LICENSING-ANTI-TAMPER-AND-TENANT-NEUTRAL-RELEASE-GOVERNANCE_V1.md](file:///f:/PrashantAcademy/docs/25_BUSINESS_REQUIREMENTS/2026-11-25_GLOBAL_POLICY_SOFTWARE-LICENSING-ANTI-TAMPER-AND-TENANT-NEUTRAL-RELEASE-GOVERNANCE_V1.md)

---

## 3. MANDATORY DOCUMENTATION GENERATION & INDEXING ENGINE

Whenever you generate an implementation plan, architectural review, forensic audit, feature report, or user guide:

### 3.1 Storage Location
Save the document in the appropriate numbered directory under `docs/`:
```
docs/
├── 00_PRODUCT_OVERVIEW/
├── 01_ARCHITECTURE/
├── 02_INSTALLATION_DEPLOYMENT/
├── 03_ACADEMIC_MANAGEMENT/
├── 04_STUDENT_MANAGEMENT/
├── 05_TEACHER_MANAGEMENT/
├── 06_TEACHER_PAYROLL/
├── 07_ATTENDANCE/
├── 08_EXAMINATION/
├── 09_FEES_PAYMENTS/
├── 10_FINANCE_ACCOUNTING/
├── 11_REPORTS_EXPORTS/
├── 12_RBAC_SECURITY/
├── 13_SYSADMIN_SETTINGS/
├── 14_PRINTING_DOCUMENTS/
├── 15_INTEGRATIONS/
├── 16_DATABASE_API/
├── 17_UI_UX_DESIGN/
├── 18_TESTING_QA/
├── 19_RELEASES_CHANGELOG/
├── 20_AUDITS_COMPLIANCE/
├── 21_TROUBLESHOOTING/
├── 22_USER_MANUALS/
├── 23_DEVELOPMENT_GUIDES/
├── 24_AI_AGENT_KNOWLEDGE/
├── 25_BUSINESS_REQUIREMENTS/
├── 26_ARCHIVED/
└── assets/ (screenshots, diagrams, attachments)
```

### 3.2 Naming Standard
Adhere strictly to:
```
YYYY-MM-DD_MODULE_DOCUMENT-TYPE_DESCRIPTION_VERSION.ext
```
*Example:* `docs/06_TEACHER_PAYROLL/2026-11-06_TEACHER-PAYROLL_IMPLEMENTATION-REPORT_V1.md`

### 3.3 Required YAML Frontmatter
All Markdown documentation must include:
```markdown
---
title: "Document Title"
module: "06_TEACHER_PAYROLL"
category: "IMPLEMENTATION-REPORT"
document_type: "REPORT"
product: "PrathamOne EduOS"
edition: "Coaching Institute Edition"
version: "1.0.0"
doc_version: "1.0"
created_date: "2026-11-06"
updated_date: "2026-11-06"
author: "Jawahar R Mallah"
organization: "Smritisys & AITDL Networks"
status: "Approved"
tags: ["tag1", "tag2"]
entities: ["EntityName"]
api_routes: ["/api/v1/..."]
related_modules: ["..."]
---
```

### 3.4 CLI Documentation Tool Execution
After creating or modifying documentation, you MUST run:
```bash
python tools/docs_manager.py reindex
python tools/docs_manager.py validate
```

---

## 4. CORPORATE ATTRIBUTION & HEADER ENFORCEMENT

Every source code file (`.py`, `.ts`, `.tsx`, `.js`, `.jsx`, `.css`) must contain the corporate header:
```python
# /**
#  * @file        <filename>
#  * @project     PrathamOne EduOS Coaching Institute Management System
#  * @module      <module>
#  *
#  * @author      Jawahar R. Mallah
#  * @organization Smritisys & AITDL Networks
#  * @client      Prashant Academy Coaching Institute
#  * @copyright   Copyright (c) 2026 PrathamOne EduOS
#  * @license     Proprietary
#  *
#  * @version     1.0.0
#  * @created     2026-11-06
#  * @updated     2026-11-06
#  *
#  * @description <description>
#  */
```
Run `python scripts/manage_headers.py check` before completing your work. It must report 100% compliance.

---

## 5. DUAL-TARGET DEPLOYMENT & UNIFIED RELEASE VERIFICATION (RULE 017)

**PrathamOne EduOS** ships both Hosted Cloud deployments and compiled Windows Desktop EXE installers from a single unified codebase and synchronized `VERSION`:

1. **`APP_RUNTIME_TARGET` (`backend/app/core/config.py`):**
   - Automatically defaults to `"desktop"` when frozen/compiled (`prathamone_backend.exe`) and `"hosted"` otherwise (overrideable via `APP_RUNTIME_TARGET` env var).
   - Hardware-locked offline machine trials (`30-day` anchor + hardware node lock) execute **only** in `desktop` mode; `hosted` mode enforces tenant subscription artifacts.
   - Both targets share identical `Cache-Control: no-store` `/api/*` headers, `423` telemetry exemptions (`/api/v1/navigation/*`), and read-only analytics access (`/api/v1/fees/overview`, `/api/v1/fees/student-monthly-pivot`, `/api/v1/fees/matrix`).
2. **Mandatory Dual-Target Release Checks (`installer/verify_market_readiness.py`):**
   - Before every release tag or installer upload, verify **both** deployment targets from the unified `VERSION`:
     - `python installer/verify_market_readiness.py --target hosted` (validates `APP_RUNTIME_TARGET=hosted`, frontend `dist/` bundle hygiene, zero `423` leaks on telemetry/fee analytics, and `<500ms` `/api/v1/fees/matrix` latency)
     - `python installer/verify_market_readiness.py --target desktop` (validates `manage_headers.py check`, `verify_release_policy.py --strict`, Authenticode signatures on all 4 binaries, compiled `.exe` `POST -> GET` parity, and embedded PostgreSQL port `5433` isolation)

---

## 6. RELEASE BUILD, ZERO-SKIP ASSESSMENT & PROVENANCE GOVERNANCE POLICY (RULE 018)

### Permanent Zero-Skip Release Build & Cryptographic Provenance Policy

1. **Zero `--skip-gate1`, `--skip-gate2`, `--skip-tests`, or `--skip-frontend` on Release Builds:**
   - Whenever building a production release payload or Windows desktop installer (`build_staging/build_release.py`), **NEVER** pass `--skip-gate1`, `--skip-gate2`, `--skip-tests`, or `--skip-frontend`. Any bypass flag passed in `--archive-release` / `--mode production` is hard-blocked (non-zero exit).
   - Always execute the full canonical command:
     ```bash
     python build_staging/build_release.py --archive-release
     ```
2. **Gate 0 — Version, Schema & Clean Git Parity (`scripts/assess_release_readiness.py --gate 0`):**
   - Synchronized version parity required across `VERSION` (when present), `package.json`, `frontend/package.json`, `installer/installer_config.json` (when present), `backend/app/core/config.py`, `installer/prathamone_setup.iss`, `installer/src/*.cs`, and `backend/app/release_manifest.json`.
   - Linear single Alembic head verified via AST DAG scan (`064_system_version_history` or current linear head).
   - Production builds reject dirty workspaces (`git status --porcelain` uncommitted edits or untracked source files).
3. **Gate 1 — Cryptographic Provenance (`build_provenance.json`):**
   - Generate deterministic `build_provenance.json` capturing `git_commit_sha`, `source_fingerprints` (all `.py`, `.cs`, `.iss`, and frontend sources), `compiled_binary_fingerprints` (`.pyd`, `prathamone_backend.exe`, `PrathamOneLauncher.exe` / `PrathamOne.exe`, `StopPrathamOne.exe` with binary + source SHA-256), `python_version_and_abi`, `toolchain_versions` (Cython, Nuitka/PyInstaller, `csc.exe`, Node/Vite, `ISCC.exe`), `frontend_lockfile_sha256`, `build_timestamp_utc`, `build_configuration`, and `payload_inventory`.
   - Never rely exclusively on file timestamps: reject any compiled binary whose recorded `source_sha256` disagrees with the current workspace source SHA-256.
4. **Gate 2 — Complete Finalized Payload Verification (`integrity_manifest.json` + `integrity_manifest.sha256`):**
   - Validate the entire finalized `release_payload/` directory against canonical rules and `build_provenance.json`, explicitly failing on missing files, unexpected/stray files, byte-for-byte SHA-256 mismatches, stale artifacts, uncompiled `.py` files inside protected `backend/app/` or entrypoint paths, missing `.pyd` extensions, missing runtime/datastore/WebView2/frontend dependencies, or invalid directory structure.
   - **No Self-Referential Checksum:** `integrity_manifest.json` must NEVER contain its own checksum; store its standalone SHA-256 digest in `integrity_manifest.sha256` and `build_provenance.json`.
5. **Gate 3 — Mandatory Zero-Skip Test Execution Matrix (`release_assessment_report.json`):**
   - Record every mandatory suite (`manage_headers.py check`, `docs_manager.py validate`, `verify_release_policy.py --strict`, Alembic linear head, backend `pytest` including `test_system_integrity.py` & `test_housekeeping.py`, frontend `npx tsc --noEmit`, `npm run build:hygiene`, `Footer.test.tsx`, `Housekeeping.test.tsx`, and C# 5 `PrathamOneLauncher.cs` static UTF-8/`&&` mnemonic guards) with explicit state `{PASS, FAIL, BLOCKED, NOT TESTED}`.
   - Every suite must evaluate to `PASS` with zero skips (`-k` exclusions, `pytest.mark.skip`), zero timeouts, zero unavailable tools, and zero warning conversions.
6. **Gate 4 — Smoke Probes & Archive Provenance Bundle:**
   - Execute compiled payload smoke probes (`prathamone_backend.exe --integrity-check` and `--discover-backups`) before `ISCC.exe` compiles `PrathamOne_EduOS_Setup.exe`, run Gate 4 (`verify_build.py` + `verify_release_policy.py --strict --post-build`), and archive `build_provenance.json`, `integrity_manifest.json`, `integrity_manifest.sha256`, and `release_assessment_report.json` inside `dist/Released/`.
7. Also see [CLAUDE.md](file:///f:/PrashantAcademy/CLAUDE.md) and [GEMINI.md](file:///f:/PrashantAcademy/GEMINI.md) for synchronized agent enforcement.

---

## 7. PUBLIC WEBSITE AUTO-SEO & SEARCH EXCLUSION GOVERNANCE (RULE 019)

1. **Mandatory Auto-SEO Synchronization (`prathameduos/webone`):**
   - Whenever any HTML page (`public/**/*.html`), content catalog, or static generator under `F:\Github\webone\public-website` is created, edited, or updated, agents MUST run `npm run seo:sync` (`node scripts/generate-seo.mjs`) so `canonical`, `robots`, OpenGraph, Twitter Cards, Schema.org `@graph` JSON-LD, `sitemap.xml`, and `sitemap-videos.xml` stay automatically synchronized.
   - `npm test` enforces `node scripts/generate-seo.mjs --check && node scripts/verify-seo.mjs`, and `npm run predeploy:production` runs `npm run seo:sync && node scripts/verify-seo.mjs`.
2. **Search Engine & SEO Name Exclusion Rule:**
   - Never expose `Jawahar`, `Jawahar R Mallah`, `Jawahar R. Mallah`, `Jawahar Ramkripal Mallah`, or `Ramkripal Mallah` in any public-website HTML text, meta tags, Schema.org JSON-LD, `llms.txt`, `sitemap*.xml`, `robots.txt`, or public JS assets (`public-website/public/`).
   - Use **SmritiSys & AITDL Networks** (or founder **Pushpa M** where applicable) for public web & SEO attribution; `robots.txt` disallows `/brochures/`.
   - Full policy: [docs/25_BUSINESS_REQUIREMENTS/2026-12-03_GLOBAL_POLICY_AUTO-SEO-AND-SEARCH-EXCLUSION-GOVERNANCE_V1.md](file:///f:/PrashantAcademy/docs/25_BUSINESS_REQUIREMENTS/2026-12-03_GLOBAL_POLICY_AUTO-SEO-AND-SEARCH-EXCLUSION-GOVERNANCE_V1.md).




