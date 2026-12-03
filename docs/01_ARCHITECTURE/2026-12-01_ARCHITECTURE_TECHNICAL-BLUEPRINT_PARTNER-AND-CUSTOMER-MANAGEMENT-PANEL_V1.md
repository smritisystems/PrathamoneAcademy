---
title: "Partner & Customer Management Panel — Deep Research Analysis & Architectural Blueprint"
module: "01_ARCHITECTURE"
category: "TECHNICAL-BLUEPRINT"
document_type: "BLUEPRINT"
product: "PrathamOne EduOS"
edition: "Coaching Institute Edition"
version: "1.201.1"
doc_version: "1.0"
created_date: "2026-12-01"
updated_date: "2026-12-01"
author: "Jawahar R Mallah"
organization: "Smritisys & AITDL Networks"
status: "Proposed"
tags: ["partner-panel", "customer-panel", "control-plane", "licensing", "channel-partner", "district-distributor", "pincode-exclusivity", "ssot", "architecture"]
entities: ["Organization", "PartnerTerritory", "DealRegistration", "PartnerCommission", "PartnerPayoutBatch", "License", "LicenseActivation", "LicenseReactivationRequest", "Institution"]
api_routes: ["/api/partner/territories", "/api/partner/commissions", "/api/distributor/network", "/api/customer/health", "/api/site/v1/enquiries", "/api/v1/license/status", "/api/v1/license/customer/reactivations"]
related_modules: ["12_RBAC_SECURITY", "13_SYSADMIN_SETTINGS", "15_INTEGRATIONS", "16_DATABASE_API", "20_AUDITS_COMPLIANCE", "25_BUSINESS_REQUIREMENTS"]
---

# Partner & Customer Management Panel — Deep Research Analysis & Architectural Blueprint

**Product:** PrathamOne EduOS (`v1.201.1`, Coaching Institute Edition)  
**Author & System Architect:** Jawahar R. Mallah (System Architect & Principal Systems Engineer)  
**Executive Sponsor:** Pushpa M (Founder & Managing Director)  
**Organization:** SmritiSys & AITDL Networks  
**Contact Desk:** `+91 9323 023 007` · `contact@prathamone.com` · `https://prathamone.com/`  
**Date:** 2026-12-01  
**Status:** Proposed Engineering & Commercial Blueprint (SSOT Rules 001–018 Compliant)

---

## 1. Executive Summary

Deep forensic analysis across all three repositories powering the PrathamOne EduOS ecosystem—the **Product Application** (`F:\PrashantAcademy`), the **Public Website & Intake Funnel** (`F:\Github\webone\public-website`), and the **Control Plane Foundation** (`F:\SMRITI\websites\smritisys-ui`)—reveals a critical structural finding:

> **The cryptographic licensing core and foundational D1 schema already exist inside `smritisys-ui`, while the product runtime (`PrathamOne EduOS`) already validates Ed25519 artifacts (`smritisys.com`). However, the commercial, geographic, commission, and self-service layers required to operate a scale-ready Partner, District Distributor, and Customer Management Panel remain disconnected across static HTML notices, missing territory schemas, and unimplemented commission ledgers.**

In strict compliance with **Rule 001 (Single Source of Truth)** and **Rule 002 (Mandatory Reuse Before Creation)**, this blueprint proposes a **Unified Three-Plane Architecture ("Federation over Duplication")** that:
1. Preserves PrathamOne EduOS's **Zero-Server-Access Guarantee** and **DPDP Act 2023 posture** (zero student, fee, or lead PII ever leaves the campus host PC).
2. Upgrades `prathamone.com` (`webone`) from dead static portal notices into an authenticated SSO gateway + PIN-aware lead webhook bridge.
3. Extends `smritisys-ui` (`smritisys.com`) with **PIN-Code / District Exclusivity Governance**, **Automated 35% + 10%–15% Bonus + 7% District Override Commission Math**, **30-Day Deal-Lock Arbitration**, **Non-PII Customer Fleet Telemetry**, and **4 Dedicated Role Panels** using existing D1 canonical tables.

---

## 2. Deep Research Findings: Current System Inventory (As-Is)

### 2.1 Layer 1 — Product Runtime (`F:\PrashantAcademy` · PrathamOne EduOS `v1.201.1`)
- **Dual-Target Runtime (`backend/app/core/config.py`):** Unified codebase supports `APP_RUNTIME_TARGET` (`desktop` on frozen EXE builds vs `hosted` for SaaS/cloud) with identical `VERSION` (`1.201.1`) and build stamp.
- **Cryptographic Licensing (`backend/app/services/license_service.py`, `backend/app/api/v1/endpoints/license.py`):**
  - Authority URL pinned to `https://smritisys.com`, product code `prathamone-eduos`, enforcement stage `enforced`, trusted Ed25519 key ID `smritisys-ed25519-2026-11`.
  - **Node-Locking (`Rule 016`):** Strict physical hardware binding (`PRATHAM-*`) via `backend/app/core/hardware.py` (WMI + Windows Registry fallback, fails closed if >=3 components resolve empty, zero DB-clone fallback).
  - **Lease Mechanics:** AES-256-GCM encrypted per-install Ed25519 refresh keypair, `24h` online refresh cadence, `14-day` default offline validity (`7-day` legacy/subscription grace), clock-rollback checkpointing (`5 min` tolerance, `15 min` writes).
  - **Trial & Non-Destructive Evaluation:** 30-day offline machine trial (`100` students, `25` staff, `10` seats); bounded `TRAINING` sandbox (`50` students, `20` staff, `10` seats); Evaluation Mode locks write operations on `billing`, `inventory_transactions`, `accounting`, and `payroll` without blocking read/export/backup.
  - **Self-Service Customer Reactivation:** Endpoints `/api/v1/license/customer/login`, `/reactivations`, `/request`, `/activate`, `/offline-request`, `/offline-import` already communicate with `smritisys.com`.
- **Canonical Institute Schema (`backend/app/models/institution.py`):** `Institution` and `InstitutionBranch` capture `code` (`company_binding`), `district`, `state`, `pincode`, `gstin`, `pan`, `institute_type`, but have **zero partner attribution metadata**.

### 2.2 Layer 2 — Storefront & Intake Gateway (`F:\Github\webone\public-website` · `prathamone.com`)
- **Cloudflare Worker + D1 (`src/index.ts`, `migrations/0001`–`0003`):**
  - Live routes: `GET /api/site/v1/config`, `POST /api/site/v1/enquiries` (`website_enquiries`), `POST /api/site/v1/support-requests` (`public_website_support_requests`), `/downloads/windows`, `/downloads/v/*`.
  - Commercial editions published on `/pricing/`:
    - **Starter Campus (<=250 students):** INR 14,999/year or INR 29,999 perpetual (single PC).
    - **Professional Institute (Unlimited):** INR 24,999/year or INR 49,999 perpetual (33 modules, campus LAN multi-user).
    - **Enterprise Network:** Custom multi-branch pricing.
- **Commercial Channel Policy (`scripts/generate_partner_collateral.py`):**
  - **PIN-Code Channel Partner (1 per 6-digit PIN Code):** `35%` upfront (1–5 deals/qtr), `+10%` retroactive target bonus (`45%` total, 6–10 deals/qtr), `+15%` retroactive bonus (`50%` total, 11+ deals/qtr), `15%–20%` Year-2+ renewal trail.
  - **Exclusive District Distributor (1 per Administrative District):** `40%–50%` direct closure margin in open PINs, `7%` Master Override on every district PIN partner closure (`57%` max payout cap; `43%–58%` SmritiSys net retained margin).
  - **Governance Rules:** Physical Campus PIN Attribution, 90-Day / 2 Paid Institutes quarterly anti-hoarding minimum (45-day ramp-up), 30-Day Registered Deal Lock (+15-day demo extension), 24-Hour Inbound Lead Routing SLA, Bi-weekly upfront settlement (1st & 16th) + Section 194H TDS / GST invoicing.

### 2.3 Layer 3 — Authority & Control Plane (`F:\SMRITI\websites\smritisys-ui` · `smritisys.com`)
- **Cloudflare Pages + D1 (`schema.sql`, migrations `0002`–`0036`) + `license-signer` Worker:**
  - Already registers `PrathamOne EduOS` (`prathamone-eduos`, edition `coaching-institute`, rollout stage `enforced`, 7-day grace).
  - Mature multi-org identity model: `Account -> organization_members -> workspace -> roles -> permissions`, `/api/organization-context`, `/api/partner/*`, `/api/licenses/*`, `/api/admin/*`, `license_events` with SQLite `BEFORE UPDATE/DELETE` immutability triggers.
  - Existing skeleton tables in `schema.sql`: `partner_accounts`, `partner_commissions`, `referrals`, `orders`, `amc_contracts`, `deal_registrations`, `follow_up_tasks`, `license_code_inventory`, `license_reactivation_requests`.

---

## 3. Evidence-Based Gap Analysis (7 Blockers Preventing Live Operations)

| ID | Gap Area | Current Evidence Observed | Operational & Revenue Impact |
| :--- | :--- | :--- | :--- |
| **G1** | **Broken Portal Login on `prathamone.com`** | `/partners/login/` & `/customers/login/` POST to static paths (`src/index.ts` returns `404`), displaying "private beta / early access" notices. | Partners and institute directors hitting `prathamone.com` cannot sign in or self-serve licenses, manuals, or payouts. |
| **G2** | **Zero Territory Exclusivity Schema** | `organizations` has nullable `pincode`/`state`, and `partner_customer_links` lacks geography. No unique constraints per PIN or District exist. | Impossible to enforce **1 Partner per PIN Code**, **1 Distributor per District**, or automatic **90-day / 2-deal anti-hoarding release**. |
| **G3** | **Unwired Commission & Payout Ledger** | `partner_accounts` & `partner_commissions` have zero routes in `functions/api/[[path]].js`; zero math for 35% + 10%/15% retroactive bonus or 7% override. | Requires manual spreadsheets, delaying 7-day payouts and risking GST / Sec 194H TDS errors. |
| **G4** | **Unrouted Web Enquiries & Weak Deal Locks** | `website_enquiries` lacks `pincode`/`district`/`partner_id`; `deal_registrations` (`0030`) lacks `lock_expires_at`, `pincode`, and phone-hash conflict checks. | High-intent leads from `prathamone.com` sit idle instead of routing inside the 24h SLA; partner lead disputes occur. |
| **G5** | **Generic Control-Plane UX (`SMRITI Retail OS` Framing)** | `distributor.html` describes wholesale POS/godown workflows; `portal.html` lacks campus SKU cards (`Starter <=250` / `Pro`), `.edu v3` backup status, offline `.req/.lic` wizard, and 48h node-transfer cooldown UI. | Coaching directors and education channel partners see irrelevant retail copy instead of EduOS lifecycle workflows. |
| **G6** | **Key Entropy & Custody Hardening Pending** | Nov 14 audit identified 24-char (`96-bit`) fallback key truncation, empty live public verification keys during recovery, and manual signer checks. | Must standardize `192-bit` (`48-char`) activation credentials, verify `LICENSE_SIGNER` binding, and publish verification keys before commercial scale. |
| **G7** | **Zero Non-PII Campus Health Ping** | No optional anonymized campus health snapshot (build version, last `.edu v3` vault hash/timestamp, seat usage vs cap) syncs on license refresh. | Proactive renewal alerts (T-30 / T-14 / T-7) and stale-backup risk warnings cannot surface in Customer or Partner panels. |

---

## 4. Proposed Architecture: "Federation Over Duplication" (SSOT Compliant)

Per **Rule 001–002**, we **DO NOT** build a parallel backend database inside `PrashantAcademy` or a second identity database inside `webone`. Instead:

1. **Product Domain (`PrathamOne EduOS` on Windows Campus PC):** Remains 100% sovereign for students, leads, batches, fees, payroll, exams, and `.edu v3` encrypted backups. Sends **zero PII** upstream—only signed installation/license claims, hardware fingerprint hash (`PRATHAM-*`), non-PII campus health pings, and optional partner referral code at onboarding.
2. **Intake & Brand Gateway (`prathamone.com` Worker):** Collects PIN-aware demo/partner applications (`website_enquiries`), signs payloads with `HMAC-SHA256`, dispatches them to `smritisys.com` (`/api/intake/webone`), and redirects `/partners/login/` and `/customers/login/` seamlessly into authenticated branded workspace routes (`portal.prathamone.com` / `smritisys.com/partner.html?brand=prathamone`).
3. **Control Plane (`smritisys.com` Pages + D1 + `license-signer`):** Serves as the **Single Source of Truth** for Identity, Organizations, PIN/District Territories, Deal Locks, Ed25519 License Inventory & Activations, Commission Ledgers, Payout Batches, Releases, and Support SLAs.

---

## 5. Canonical SSOT Database Extensions (Zero Duplicate Masters)

All extensions build directly upon `smritisys-ui`'s existing D1 tables:

- **`partner_territories` (New Relationship + Rule Table):**
  - `id`, `partner_organization_id (FK -> organizations.id)`, `territory_level ('pincode' | 'district')`, `pincode TEXT`, `district TEXT NOT NULL`, `state TEXT NOT NULL`, `parent_distributor_org_id (FK -> organizations.id)`, `status ('pending' | 'active' | 'probation' | 'released')`, `ramp_ends_at TEXT` (+45 days), `min_quarterly_deals INTEGER DEFAULT 2`, `charter_signed_at TEXT`.
  - **Exclusivity Partial Unique Indexes:**
    - `CREATE UNIQUE INDEX uq_active_pincode ON partner_territories(pincode) WHERE territory_level='pincode' AND status IN ('active','probation');`
    - `CREATE UNIQUE INDEX uq_active_district ON partner_territories(lower(state), lower(district)) WHERE territory_level='district' AND status IN ('active','probation');`
- **`deal_registrations` (Extension to Migration `0030`):**
  - Add columns: `campus_pincode TEXT`, `campus_district TEXT`, `campus_state TEXT`, `director_phone_hash TEXT`, `lock_expires_at TEXT` (`+30d`), `demo_logged_at TEXT` (`+15d`), `routed_enquiry_id TEXT`, `sla_due_at TEXT` (`+24h`), `conflict_flag INTEGER DEFAULT 0`.
- **`partner_commissions` + `partner_payout_batches` (Ledger Extension):**
  - `commission_type ('upfront_35' | 'qtr_bonus_10' | 'qtr_bonus_15' | 'district_override_7' | 'renewal_trail')`, `quarter_code TEXT` (`2026-Q4`), `net_software_value REAL`, `rate_pct REAL`, `gross_commission REAL`, `tds_sec_194h REAL`, `gst_amount REAL`, `net_payable REAL`, `batch_id (FK -> partner_payout_batches.id)`, `utr_reference TEXT`.
  - Protected with SQLite `BEFORE UPDATE` / `BEFORE DELETE` immutability triggers matching `license_events` and **Rule 011**.
- **`customer_health_snapshots` (Snapshot Table — Zero Student PII):**
  - `license_id`, `installation_id`, `app_version` (e.g., `1.201.1`), `runtime_target` (`desktop` | `hosted`), `active_branches INTEGER`, `seat_utilization_pct REAL`, `last_backup_at TEXT`, `backup_age_hours INTEGER`, `last_refresh_at TEXT`.

---

## 6. Proposed Multi-Workspace Panel Design (Four Role-Scoped Experiences)

All panels adopt **Rule 014 Sleek Linear/Stripe Aesthetics** (`48px` header + `<=72px` command deck, monospace numeric KPIs, `—` empty states) and **Rule 010 View-First Locks**:

1. **Panel A — PIN-Code Channel Partner Workspace:**
   - **KPI Ribbon:** Locked PIN Codes, Active 30-Day Deal Locks, Quarter Closures (`X / 6` for +10% Bonus), Realized vs Accrued Payout (`INR`).
   - **Modules:** *My PIN Territory & Inbound 24h SLA Inbox*, *Deal Registration Lock & Collision Check*, *Assigned Serial Inventory & Password-Gated Reveal*, *Commission Slab Thermometer (35% -> 45% -> 50%) & Bi-Weekly TDS Statements*, *Partner Enablement & `PA001-DEMO` Sandbox Kit*.
2. **Panel B — District Distributor Master Workspace:**
   - **KPI Ribbon:** Assigned District (`1:1`), Covered vs Open PINs (`>=50%` Charter Meter), Direct Closures (`40%–50%`), Master Override Earned (`7%`).
   - **Modules:** *District PIN Heatgrid*, *Sub-Partner Recruitment & KYC Invites*, *Direct Deal Pipeline (Unassigned PINs)*, *7% Override Ledger & District Quarterly Target Console*, *Escalated Lead Rescue (Missed 24h SLA)*.
3. **Panel C — Coaching Institute Customer Panel:**
   - **KPI Ribbon:** Active Edition (`Starter <=250` / `Pro Unlimited`), Lease Status & Expiry (`14d` offline grace), Bound Windows Host (`PRATHAM-*`), `.edu v3` Vault Freshness (`<36h`).
   - **Modules:** *Licenses & Machine Binding (Guided 48h Hardware Transfer / Offline `.req`/`.lic` Upload & Signed Key Download)*, *Campus Edition & Branch Entitlements*, *Release Center with `SHA-256` Verifier & In-Place Upgrade Rule 013 Reminder*, *GST Invoices, Renewals & AMC Desk*, *Direct Engineering Support Tickets*.
4. **Panel D — SmritiSys HQ Command & Revenue Operations (`admin.html` v2):**
   - **Queues:** *Territory Charter & PIN/District Lock Approval*, *Deal Collision Arbiter*, *Ed25519 Serial Batch Minting (`48-char` 192-bit keys)*, *Quarterly Target Bonus & Bi-Weekly 1st/16th Payout Runner (Sec 194H TDS / GST Export)*, *Customer Reactivation & Cooldown Override Queue*, *Auto-Expiry Watchdog (90-Day Quota & 24h SLA Escalator)*.

---

## 7. Security, Privacy & Regulatory Compliance Boundaries (DPDP Act 2023)

- **Zero Student/Fee PII Upstream:** Neither `prathamone.com` nor `smritisys.com` may ever query or store student names, parent mobile numbers, batch marks, fee receipts, or institute CRM leads.
- **Immutable Audit Trails:** Both `license_events` and `partner_commissions` use database `BEFORE UPDATE/DELETE` triggers plus View-First confirmation workflows (`Rule 010`, `Rule 011`).
- **48-Hour Hardware Surrender Protection:** Existing `0033`/`0035` reactivation cooldown policy stays server-enforced inside `smritisys-ui` (`ADMIN_OVERRIDE` audited by IP & person ID).

---

## 8. 4-Phase Implementation Roadmap

| Phase | Target Horizon | Key Deliverables | Repositories Touched |
| :--- | :--- | :--- | :--- |
| **Phase 1: Territory & Auth Bridge** | Weeks 1–2 | Add `pincode`/`district` fields to `website_enquiries`, HMAC bridge `webone -> smritisys`, live SSO routing on `/partners/login/` & `/customers/login/`, upgrade activation keys to 48-char (192-bit). | `webone`, `smritisys-ui` |
| **Phase 2: Partner Territory & Deal Engine** | Weeks 3–4 | Ship `partner_territories` unique indexes, `deal_registrations` 30d lock + 24h SLA router, PIN Heatgrid for District Distributors, and HQ Collision Arbiter. | `smritisys-ui` |
| **Phase 3: Commission Ledger & Customer Telemetry** | Weeks 5–6 | Wire `/api/partner/commissions` & bi-weekly payout batches (`35%` + `10%/15%` + `7%` override + TDS), ship non-PII `customer_health_snapshots` ping on `/license/refresh`. | `smritisys-ui`, `PrashantAcademy` |
| **Phase 4: Coaching Customer Self-Service UX** | Weeks 7–8 | Upgrade `portal.html` & `partner.html` with PrathamOne EduOS campus cards, offline `.req`/`.lic` self-service exchange, `.edu v3` vault freshness badge & GST billing center. | `smritisys-ui`, `PrashantAcademy`, `webone` |
