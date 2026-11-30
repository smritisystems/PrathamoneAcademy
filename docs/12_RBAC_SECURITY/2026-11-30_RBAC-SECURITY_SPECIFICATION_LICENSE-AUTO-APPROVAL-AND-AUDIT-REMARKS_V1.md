---
title: "License Auto-Approval & Audit Remarks Standard Process"
module: "12_RBAC_SECURITY"
category: "SPECIFICATION"
document_type: "SPECIFICATION"
product: "PrathamOne EduOS"
edition: "Coaching Institute Edition"
version: "1.0.0"
doc_version: "1.0"
created_date: "2026-11-30"
updated_date: "2026-11-30"
author: "Jawahar R Mallah"
organization: "Smritisys & AITDL Networks"
status: "Approved"
tags: ["licensing", "auto-approval", "remarks", "audit", "smritisys", "rule-016"]
entities: ["License", "LicenseActivation", "LicenseReactivationRequest", "LicenseEvent"]
api_routes: ["/api/v1/license/activate", "/api/v1/license/customer/request", "/api/v1/license/customer/reactivations", "/api/license/activate", "/api/license/reactivations"]
related_modules: ["02_INSTALLATION_DEPLOYMENT", "20_AUDITS_COMPLIANCE", "22_USER_MANUALS", "25_BUSINESS_REQUIREMENTS"]
---

# LICENSE AUTO-APPROVAL & AUDIT REMARKS STANDARD PROCESS

**Product:** PrathamOne EduOS (`prathamone-eduos`) & SMRITISYS Licensing Control Plane  
**Author:** Jawahar R Mallah  
**Organization:** Smritisys & AITDL Networks  
**Status:** Approved Governance Specification  

---

## 1. ARCHITECTURAL PRINCIPLE (RULE 016 ALIGNMENT)

1. **Authority-Side Decision Ownership:** All license approval decisions (`AUTO_APPROVED`, `PENDING_REVIEW`, `REJECTED`), seat accounting, cooldown enforcement, and Ed25519 artifact signing execute strictly on the **SMRITISYS Control Plane** (`https://smritisys.com`). Client installations (`PrathamOne EduOS`) never self-approve without a signed Ed25519 artifact.
2. **Audit Remarks Mandatory for Every Decision:** Every automated or manual activation/reactivation event must persist a non-empty structured `decision_reason` / `approval_remark`, `rule_code`, and `actor` (`SYSTEM_POLICY` for automated rules or reviewer identity for support approvals) in the authority's `license_events` and `audit_logs` tables, and return the remark in API responses.
3. **Fail-Closed Lifecycle Enforcement:** Licenses in `SUSPENDED`, `REVOKED`, `DRAFT`, or `EXPIRED` states must **never** be auto-approved under any credential channel.

---

## 2. STANDARD AUTO-APPROVAL & REMARKS MATRIX

| # | Channel & Scenario | Eligibility Conditions on Authority | Outcome | Standard System Remark (`decision_reason` / `approval_remark`) |
|---|---|---|---|---|
| 1 | **New Serial No + Activation Key** (`POST /api/license/activate`) | Code exists, SHA-256 activation key matches, status is `available`, registration valid & org matches, license becomes `ACTIVE` | **AUTO-APPROVED** | `Auto-approved [RULE_INITIAL_SERIAL_CLAIM]: Initial serial {serial} claimed for {company_binding} on {installation_id}.` |
| 2 | **Serial No + Key Re-Claim** (`POST /api/license/activate`) | Code status `claimed`, matches same `company_binding`, `installation_id`, and `activation_identifier`, license `ACTIVE` | **AUTO-APPROVED** | `Auto-approved [RULE_IDEMPOTENT_SERIAL_RECLAIM]: Existing installation {installation_id} re-verified for serial {serial}.` |
| 3 | **Registered Email OTP** (`POST /api/license/activate` via `email_challenge_id`) | Challenge verified, unconsumed & unexpired, `registered_email` matches, `active_seats < seats`, license `ACTIVE` | **AUTO-APPROVED** | `Auto-approved [RULE_REGISTERED_EMAIL_OTP]: Verified email {email} activated installation {installation_id} (seat {n}/{seats}).` |
| 4 | **Customer Account Email+Password — Same Hardware** (`POST /api/license/reactivations`) | Authenticated customer session, license `ACTIVE`, active row exists with same `installation_id` | **AUTO-APPROVED** | `Auto-approved [RULE_SAME_HARDWARE_REINSTALL]: Same installation_id hardware reinstall ({installation_id}).` |
| 5 | **Customer Account Email+Password — Free Seat Available** (`POST /api/license/reactivations`) | Authenticated customer session, license `ACTIVE`, `active_seats < seats`, no active transfer cooldown | **AUTO-APPROVED** | `Auto-approved [RULE_AVAILABLE_SEAT]: Allocated available seat ({n}/{seats}) for installation {installation_id}.` |
| 6 | **Customer Account Email+Password — Online Deactivation Transfer** (`POST /api/license/reactivations`) | `active_seats < seats`, prior activation explicitly released via signed `/api/license/manage` (`deactivate`), `surrender_confirmed=true` | **AUTO-APPROVED** | `Auto-approved [RULE_SELF_DEACTIVATION]: Verified self-service device deactivation of {released_device}; activated {installation_id}.` |
| 7 | **Customer Account Email+Password — Emergency Hardware Replacement** (`POST /api/license/reactivations`) | `active_seats >= seats`, no active 30-day cooldown, `< 1` emergency auto-replacement in past 365 days, target replacement activation selected | **AUTO-APPROVED** | `Auto-approved [RULE_EMERGENCY_REPLACEMENT_365D]: Revoked prior seat {old_installation_id}; activated {installation_id}.` |
| 8 | **Seats Full & Cooldown / Annual Swap Cap Reached** | `active_seats >= seats` with active 30-day cooldown or annual auto-replace limit reached | **PENDING REVIEW** | `Pending support verification [RULE_MANUAL_REVIEW_REQUIRED]: Active seat limit or transfer cooldown requires ownership check.` |
| 9 | **Suspended / Expired / Revoked License** | License `status != 'ACTIVE'` or expired | **REJECTED / HELD** | `Rejected [RULE_INACTIVE_LICENSE]: License status is {license_status}; administrative reinstatement or renewal required.` |

---

## 3. CLIENT-SIDE INTEGRATION & DISPLAY CONTRACT (`PrathamOne EduOS`)

1. **Authority Response Fields:**
   - `POST /api/license/reactivations` and `GET /api/license/reactivations/{id}` return `decision_reason` (and `auto_approval_mode`, `auto_approved`) alongside `status` and `message`.
   - `POST /api/license/activate` returns `approval_remark` and `approval_mode` (when activated via serial/key, registered email OTP, legacy key, or approved reactivation request).
2. **PrathamOne Backend (`backend/app/api/v1/endpoints/license.py` & `license_service.py`):**
   - Forwards `decision_reason` / `approval_remark` / `auto_approved` to the frontend and records the authoritative remark in `institution_settings` audit descriptions (without altering or forging authority decisions).
3. **PrathamOne UI (`CustomerLicenseReactivation.tsx`, `InitialLaunchActivationModal.tsx`, `LicenseActivationPanel.tsx`):**
   - Displays the returned `approval_remark` / `decision_reason` in confirmation toasts and completion feedback whenever an activation or reactivation succeeds.

---

## 4. SECURITY & ABUSE GUARDRAILS

- Every auto-approval that activates a **new** `installation_id` triggers an automated email notification to `registered_email` containing the serial number and installation context.
- Same-hardware reinstalls never consume an extra seat and remain exempt from 30-day transfer cooldowns.
- All audit logs store redacted-safe identifiers (`serial_number`, `installation_id`, `rule_code`, `decision_reason`, `actor`) with zero secret credentials (`activation_key`, passwords, session tokens, private keys).
