---
title: "PrathamOne EduOS v1.204.0 Release Notes — Campus Wi-Fi LAN QR Onboarding, Plan Entitlement Matrix, and Report Card Parent Sharing"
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
tags: ["v1.204.0", "campus-wifi", "lan-qr", "local-ca", "module-entitlements", "report-card", "whatsapp-sharing"]
entities: ["HelpSystemInfo", "SharedDocumentToken", "License"]
api_routes: ["/api/v1/help/lan-access", "/api/v1/help/lan-ca-cert", "/api/v1/communication/share-document"]
related_modules: ["02_INSTALLATION_DEPLOYMENT", "08_EXAMINATION", "12_RBAC_SECURITY", "15_INTEGRATIONS", "19_RELEASES_CHANGELOG"]
---

# PrathamOne EduOS v1.204.0 Implementation Report

## 1. Summary of Enhancements

1. **5-Min Campus Wi-Fi & Multi-Device LAN QR Onboarding (`/install`)**
   - Added authenticated discovery endpoint `GET /api/v1/help/lan-access` in [help.py](file:///f:/PrashantAcademy/backend/app/api/v1/endpoints/help.py) and `get_lan_access_details()` in [help_service.py](file:///f:/PrashantAcademy/backend/app/services/help_service.py) mapped to `core` inside `license._ROUTE_MODULES`.
   - Desktop mode automatically discovers active RFC1918 LAN IPv4 addresses and local network aliases without exposing loopback/cloud internal infrastructure details in hosted mode.
   - Added authenticated Local Root CA trust certificate download `GET /api/v1/help/lan-ca-cert` (`Smritisys_AITDL_Local_CA.cer`) for 1-tap HTTPS onboarding on reception laptops, faculty tablets, and phones over coaching Wi-Fi.
   - Added interactive QR onboarding card (`campus-lan-qr-card`) inside [InstallApp.tsx](file:///f:/PrashantAcademy/frontend/src/pages/InstallApp.tsx) powered by `qrcode`.

2. **In-App Commercial Plan & Module Entitlement Matrix**
   - Added live Core + Module Pack status matrix (`plan-module-matrix`), Pro-Rata Upgrade Guarantee notice, and direct Campus Wi-Fi setup shortcut inside [LicenseActivationPanel.tsx](file:///f:/PrashantAcademy/frontend/src/components/LicenseActivationPanel.tsx).

3. **Examination Report Card Parent WhatsApp & Secure Link Sharing**
   - Wired universal `ShareModal` (`documentType="REPORT_CARD"`) with guardian contact pre-fill into [ReportCardModal.tsx](file:///f:/PrashantAcademy/frontend/src/components/ReportCardModal.tsx).

4. **Hosted Target Pre-Release Hygiene Alignment**
   - Updated `verify_hosted` inside [verify_market_readiness.py](file:///f:/PrashantAcademy/installer/verify_market_readiness.py) to execute `npm run build:hygiene` instead of unpruned `npm run build`.
