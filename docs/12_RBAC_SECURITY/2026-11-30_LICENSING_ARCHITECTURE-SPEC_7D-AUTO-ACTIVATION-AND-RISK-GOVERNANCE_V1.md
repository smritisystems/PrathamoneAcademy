---
title: "Architecture Blueprint: 7-Day Optimistic Activation, Automated Risk Governance & Delegated Review"
module: "12_RBAC_SECURITY"
category: "ARCHITECTURE-SPEC"
document_type: "SPEC"
product: "PrathamOne EduOS"
edition: "Coaching Institute Edition"
version: "1.0.0"
doc_version: "1.0"
created_date: "2026-11-30"
updated_date: "2026-11-30"
author: "Jawahar R Mallah"
organization: "Smritisys & AITDL Networks"
status: "Approved"
tags: ["licensing", "provisional-activation", "risk-governance", "auto-approve", "rbac", "security"]
entities: ["License", "LicenseActivation", "LicenseReactivationRequest", "LicenseEvent"]
api_routes: ["/api/license/activate", "/api/license/refresh", "/api/license/resolve-conflict", "/api/admin/license-governance", "/api/partner/license-reviews"]
related_modules: ["16_DATABASE_API", "25_BUSINESS_REQUIREMENTS"]
---

# 7-DAY OPTIMISTIC ACTIVATION, RISK GOVERNANCE & DELEGATED REVIEW BLUEPRINT

**Product:** PrathamOne EduOS  
**Author & System Architect:** Jawahar R. Mallah  
**Organization:** Smritisys & AITDL Networks / PrathamOne Solutions  
**Date:** 2026-11-30  

## 1. Purpose
Establish zero-friction Day-1 activation (`>= 7 days`) for **PrathamOne EduOS** via the **SMRITISYS** licensing control plane, paired with:
1. **Day-7 Silent Timeout Auto-Approval (`AUTO_APPROVED_SILENT_TIMEOUT_7D`)** when telemetry is clean and no authorized reviewer rejects or suspends the activation.
2. **Automated Suspicion Auto-Surrender & Auto-Suspend** with deterministic machine-readable `reason_code`s and transparent UI messaging.
3. **3-Tier Delegated Review Matrix** spanning Internal Admin/Staff (`license.reactivation.review`), Linked Partners (`partner.license.review`), and Verified Customer Owners (`/api/license/resolve-conflict`).

## 2. Deliverables
- Presentation Deck (PPTX): [2026-11-30_LICENSING_ARCHITECTURE-BLUEPRINT_7D-AUTO-ACTIVATION-AND-RISK-GOVERNANCE_V1.pptx](file:///F:/PrashantAcademy/docs/12_RBAC_SECURITY/2026-11-30_LICENSING_ARCHITECTURE-BLUEPRINT_7D-AUTO-ACTIVATION-AND-RISK-GOVERNANCE_V1.pptx)
- Presentation Deck (PDF): [2026-11-30_LICENSING_ARCHITECTURE-BLUEPRINT_7D-AUTO-ACTIVATION-AND-RISK-GOVERNANCE_V1.pdf](file:///F:/PrashantAcademy/docs/12_RBAC_SECURITY/2026-11-30_LICENSING_ARCHITECTURE-BLUEPRINT_7D-AUTO-ACTIVATION-AND-RISK-GOVERNANCE_V1.pdf)
- SMRITISYS D1 Migration: `migrations/0037_provisional_risk_governance.sql` & `schema.sql`
- SMRITISYS Worker API & Cron Sweep: `functions/api/[[path]].js` (`runLicenseGovernanceSweep`, `onScheduled`, `handleAdminLicenseGovernance`, `reviewPartnerLicenses`, `handleCustomerResolveConflict`)
- PrathamOne Desktop Client: [license_service.py](file:///F:/PrashantAcademy/backend/app/services/license_service.py), [license.py](file:///F:/PrashantAcademy/backend/app/api/v1/endpoints/license.py), [LicenseActivationPanel.tsx](file:///F:/PrashantAcademy/frontend/src/components/LicenseActivationPanel.tsx)

## 3. Automated Reason Codes & SLA Windows
- **Minimum License Runway:** `>= 7 days` (`enforceMinimumActiveWindow`)
- **Offline Check-In Tolerance:** `14 days` (`offline_validity_days`) with `24h` background refresh (`LICENSE_REFRESH_INTERVAL`)
- **Stale Replaced Device Auto-Surrender:** `72 hours` inactivity (`AUTO_SURRENDERED_INACTIVE_REPLACED`)
- **Silent Timeout Auto-Approve:** `7 days` (`AUTO_APPROVED_SILENT_TIMEOUT_7D`, guarded by `risk_score < 50` and `status = 'ACTIVE'`)
- **Dual-Seat Abuse Auto-Suspend:** `DUAL_CONCURRENT_SEAT_ABUSE` (`risk_score = 85`)
- **Excessive Hardware Churn Auto-Suspend:** `EXCESSIVE_HARDWARE_CHURN_7D` (`risk_score = 90`, Admin / Super Admin resolution only)
