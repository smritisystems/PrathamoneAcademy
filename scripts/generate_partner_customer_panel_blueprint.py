# /**
#  * @file        generate_partner_customer_panel_blueprint.py
#  * @project     PrathamOne Academy Coaching Institute Management System
#  * @module      scripts
#  *
#  * @author      Jawahar R. Mallah
#  * @organization Smritisys & AITDL Networks
#  * @client      Prashant Academy Coaching Institute
#  * @copyright   Copyright (c) 2026 PrathamOne EduOS
#  * @license     Proprietary
#  *
#  * @version     1.201.0
#  * @created     2026-12-01
#  * @updated     2026-12-03
#  *
#  * @description Generates PrathamOne EduOS Partner & Customer Management Panel Architectural Blueprint
#  */

from __future__ import annotations

import sys
from pathlib import Path

import fitz
from playwright.sync_api import sync_playwright
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.opc.package import Part
from pptx.opc.packuri import PackURI
from pptx.util import Inches, Pt

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from generate_prathamone_collateral import (  # noqa: E402
    AMBER_BG,
    BG_LIGHT,
    BORDER,
    COMMERCIAL_DIR,
    EMERALD,
    EMERALD_BG,
    FONT_BODY,
    INK,
    MUTED,
    NAVY,
    NAVY_SOFT,
    OFFICIAL_LOGO_SVG,
    OFFICIAL_MARK_SVG,
    ORANGE,
    ORANGE_DEEP,
    PRODUCT_VERSION,
    WHITE,
    _add_svg_picture,
    _card,
    _chrome,
    _feature_card,
    _file_b64_uri,
    _rasterize_svg,
    _rect,
    _tb,
)


BLUEPRINT_PDF_NAME = f"PrathamOne_EduOS_Partner_Customer_Panel_Blueprint_{PRODUCT_VERSION}.pdf"
BLUEPRINT_PPTX_NAME = f"PrathamOne_EduOS_Partner_Customer_Panel_Blueprint_Deck_{PRODUCT_VERSION}.pptx"


def build_blueprint_pdf_html() -> str:
    """Constructs the 6-page A4 Architectural Blueprint PDF HTML."""
    logo_uri = _file_b64_uri(OFFICIAL_LOGO_SVG, "image/svg+xml")

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<title>PrathamOne EduOS {PRODUCT_VERSION} &mdash; Partner &amp; Customer Management Panel Blueprint</title>
<style>
  @page {{
    size: A4 portrait;
    margin: 21mm 14mm 20mm 14mm;
  }}
  * {{ box-sizing: border-box; }}
  body {{
    font-family: "Segoe UI", -apple-system, BlinkMacSystemFont, sans-serif;
    color: #262740;
    background: #ffffff;
    margin: 0;
    padding: 0;
    font-size: 9pt;
    line-height: 1.44;
    -webkit-print-color-adjust: exact;
    print-color-adjust: exact;
  }}
  .page {{ page-break-after: always; break-after: page; }}
  .page:last-child {{ page-break-after: auto; break-after: auto; }}
  .eyebrow {{ margin: 0 0 4px; color: #eb8b3a; font-size: 7.8pt; font-weight: 800; letter-spacing: 0.12em; text-transform: uppercase; }}
  h1 {{ margin: 0 0 7px; color: #1a1a50; font-size: 20pt; line-height: 1.15; letter-spacing: -0.02em; }}
  h2 {{ margin: 0 0 7px; color: #1a1a50; font-size: 14.2pt; line-height: 1.2; }}
  h3 {{ margin: 0 0 4px; color: #1a1a50; font-size: 10pt; }}
  p {{ margin: 0 0 6px; }}
  .muted {{ color: #60627a; }}
  code {{ font-family: Consolas, "Courier New", monospace; font-size: 7.8pt; background: #f2f3fa; padding: 1px 4px; border-radius: 3px; color: #1a1a50; }}
  h2 code, h3 code {{ font-size: 0.86em; }}
  .wire-bar code {{ background: rgba(255,255,255,0.18); color: #ffffff; }}
  .hero {{
    background: linear-gradient(135deg, #1a1a50 0%, #101039 100%);
    color: #ffffff;
    border-radius: 10px;
    padding: 20px 22px;
    margin-bottom: 12px;
    border-bottom: 4px solid #eb8b3a;
  }}
  .hero h1 {{ color: #ffffff; }}
  .hero p {{ color: #d8daee; font-size: 9.4pt; }}
  .logo-pill {{ display: inline-block; background: #ffffff; padding: 7px 13px; border-radius: 7px; margin-bottom: 10px; }}
  .logo-pill img {{ height: 30px; width: auto; display: block; }}
  .pill-row {{ display: flex; flex-wrap: wrap; gap: 6px; margin-top: 8px; }}
  .pill {{ padding: 3.5px 9px; border-radius: 999px; font-size: 7.5pt; font-weight: 700; background: rgba(255,255,255,0.12); color: #ffffff; border: 1px solid rgba(255,255,255,0.22); }}
  .pill.accent {{ background: #eb8b3a; border-color: #eb8b3a; }}
  .stat-row {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 8px; margin: 10px 0; }}
  .stat-box {{ background: #f8f8fc; border: 1px solid #e1e2ec; border-top: 3px solid #1a1a50; border-radius: 7px; padding: 8px; text-align: center; }}
  .stat-num {{ display: block; font-size: 13.5pt; font-weight: 800; color: #1a1a50; }}
  .stat-label {{ display: block; font-size: 7.2pt; color: #60627a; font-weight: 600; margin-top: 2px; }}
  .grid-2 {{ display: grid; grid-template-columns: 1fr 1fr; gap: 10px; margin-bottom: 10px; }}
  .grid-3 {{ display: grid; grid-template-columns: repeat(3, 1fr); gap: 9px; margin-bottom: 10px; }}
  .card {{ background: #f8f8fc; border: 1px solid #e1e2ec; border-radius: 8px; padding: 10px 12px; }}
  .card.white {{ background: #ffffff; }}
  .card.navy-left {{ border-left: 3.5px solid #1a1a50; }}
  .card.accent-left {{ border-left: 3.5px solid #eb8b3a; }}
  .card.green-left {{ border-left: 3.5px solid #32896e; background: #f4fbf8; }}
  .card-tag {{ font-size: 7.2pt; font-weight: 800; color: #eb8b3a; letter-spacing: 0.08em; text-transform: uppercase; margin-bottom: 3px; }}
  table {{ width: 100%; border-collapse: collapse; margin: 7px 0 10px; font-size: 8pt; }}
  th {{ background: #1a1a50; color: #ffffff; text-align: left; padding: 6px 7px; font-weight: 700; }}
  td {{ padding: 5.5px 7px; border-bottom: 1px solid #e1e2ec; vertical-align: top; }}
  tr:nth-child(even) td {{ background: #fafafe; }}
  .col-win {{ background: #f4fbf8 !important; color: #164e3f; font-weight: 700; }}
  .callout {{ background: #fff7ed; border: 1px solid #f7c99d; border-left: 4px solid #eb8b3a; border-radius: 7px; padding: 8px 11px; font-size: 8.1pt; margin: 8px 0; }}
  .callout.green {{ background: #f4fbf8; border-color: #a7dfd0; border-left-color: #32896e; }}
  .author-box {{ background: #ffffff; border: 1.5px solid #1a1a50; border-radius: 9px; padding: 10px 12px; margin-top: 8px; }}
  .monogram {{ display: inline-grid; place-items: center; width: 22px; height: 22px; border-radius: 50%; background: #1a1a50; color: #ffffff; font-weight: 800; font-size: 7.5pt; border: 1.5px solid #eb8b3a; margin-right: 6px; }}
  ul.compact {{ margin: 4px 0 0; padding-left: 14px; }}
  ul.compact li {{ margin-bottom: 2.5px; font-size: 8pt; }}
  .plane-box {{ border: 1.5px solid #1a1a50; border-radius: 8px; padding: 9px 11px; background: #ffffff; }}
  .wire-bar {{ background: #1a1a50; color: #ffffff; padding: 5px 9px; border-radius: 5px 5px 0 0; font-size: 7.5pt; font-weight: 700; display: flex; justify-content: space-between; }}
  .wire-body {{ border: 1px solid #e1e2ec; border-top: 0; border-radius: 0 0 6px 6px; padding: 8px 10px; background: #fafafe; }}
  .kpi-strip {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 6px; margin-bottom: 7px; }}
  .kpi-chip {{ background: #ffffff; border: 1px solid #e1e2ec; border-radius: 5px; padding: 5px 6px; }}
  .kpi-chip strong {{ display: block; color: #1a1a50; font-size: 8.8pt; font-family: Consolas, monospace; }}
  .kpi-chip span {{ display: block; color: #60627a; font-size: 6.8pt; }}
</style>
</head>
<body>

<!-- PAGE 1: EXECUTIVE RESEARCH BRIEF & 3-REPO INVENTORY -->
<section class="page">
  <div class="hero">
    <div class="logo-pill"><img src="{logo_uri}" alt="PrathamOne EduOS" /></div>
    <p class="eyebrow" style="color:#f6ba86;">Architectural Research &amp; System Blueprint &middot; {PRODUCT_VERSION}</p>
    <h1>Unified Partner &amp; Customer Management Panel Blueprint.</h1>
    <p>A forensic multi-repository study and SSOT-compliant implementation architecture unifying PIN-Code Channel Partners, District Distributors, and Coaching Institute Customers across <strong>PrathamOne EduOS</strong>, <strong>prathamone.com</strong>, and <strong>smritisys.com</strong>.</p>
    <div class="pill-row">
      <span class="pill accent">Federation Over Duplication</span>
      <span class="pill">Zero Student PII Upstream</span>
      <span class="pill">PIN &amp; District Exclusivity</span>
      <span class="pill">35% + 10&ndash;15% Auto-Ledger</span>
    </div>
  </div>

  <div class="stat-row">
    <div class="stat-box"><span class="stat-num">3 Repos</span><span class="stat-label">Deep Codebase Audit</span></div>
    <div class="stat-box"><span class="stat-num">7 Gaps</span><span class="stat-label">Critical Blockers Mapped</span></div>
    <div class="stat-box"><span class="stat-num">4 Panels</span><span class="stat-label">Role-Scoped Workspaces</span></div>
    <div class="stat-box"><span class="stat-num">SSOT 01&ndash;18</span><span class="stat-label">100% Policy Compliant</span></div>
  </div>

  <p class="eyebrow" style="margin-top:6px;">01 &middot; Empirical Inventory Across Existing Codebases</p>
  <div class="grid-3">
    <div class="card white navy-left">
      <div class="card-tag">Layer 1 &middot; PrashantAcademy</div>
      <h3>EduOS Product (`v1.201.1`)</h3>
      <ul class="compact">
        <li>FastAPI + PostgreSQL (`desktop` &amp; `hosted` parity per Rule 017).</li>
        <li>Ed25519 license verifier pinned to <code>smritisys.com</code> (<code>PRATHAM-*</code> node-lock).</li>
        <li>Self-service reactivation &amp; offline `.req`/`.lic` routes in `license.py`.</li>
        <li>Zero partner attribution fields on `Institution` model.</li>
      </ul>
    </div>
    <div class="card white accent-left">
      <div class="card-tag">Layer 2 &middot; webone Worker</div>
      <h3>prathamone.com Funnel</h3>
      <ul class="compact">
        <li>Cloudflare Worker + D1 handles enquiries, support &amp; `.exe` downloads.</li>
        <li>`/partners/login/` &amp; `/customers/login/` are static notices (POST 404).</li>
        <li>`website_enquiries` lacks PIN Code, District &amp; partner routing columns.</li>
        <li>Publishes Starter (`&#8377;14,999`) &amp; Pro (`&#8377;24,999`) SKUs.</li>
      </ul>
    </div>
    <div class="card white green-left">
      <div class="card-tag">Layer 3 &middot; smritisys-ui</div>
      <h3>smritisys.com Control Plane</h3>
      <ul class="compact">
        <li>Pages + D1 (36 migrations) + isolated `license-signer` Ed25519 Worker.</li>
        <li>Has `organizations`, `partner_memberships`, `deal_registrations`, `licenses`, immutable `license_events`.</li>
        <li>`partner_commissions` is a dead table; zero PIN/District exclusivity.</li>
        <li>Generic Retail OS framing across `partner.html` &amp; `portal.html`.</li>
      </ul>
    </div>
  </div>

  <div class="author-box">
    <div class="card-tag">Blueprint Governance &amp; Author Attribution</div>
    <p style="font-size:7.9pt;color:#60627a;margin-bottom:6px;">Issued under SmritiSys &amp; AITDL Networks Architecture Board &middot; Edition {PRODUCT_VERSION} &middot; Aligned to Rules 001&ndash;018 &amp; DPDP Act 2023</p>
    <div class="grid-2" style="margin-bottom:0;">
      <div class="card white">
        <p style="margin-bottom:2px;"><span class="monogram">JM</span><strong>Jawahar R. Mallah</strong></p>
        <p style="font-size:7.6pt;color:#eb8b3a;font-weight:700;margin-bottom:2px;">Author &amp; Principal Systems Architect</p>
        <p style="font-size:7.6pt;color:#474963;margin:0;">Authored multi-repo gap analysis, SSOT D1 schema extensions, Ed25519 signing contracts &amp; commission ledger design.</p>
      </div>
      <div class="card white">
        <p style="margin-bottom:2px;"><span class="monogram">PM</span><strong>Pushpa M</strong></p>
        <p style="font-size:7.6pt;color:#eb8b3a;font-weight:700;margin-bottom:2px;">Founder &amp; Managing Director, SmritiSys &amp; AITDL Networks</p>
        <p style="font-size:7.6pt;color:#474963;margin:0;">Executive Sponsor approving 35%+10&ndash;15% partner payout policies, PIN/District charters &amp; rollout governance.</p>
      </div>
    </div>
  </div>
</section>

<!-- PAGE 2: 7 EVIDENCE GAPS & FEDERATED ARCHITECTURE -->
<section class="page">
  <p class="eyebrow">02 &middot; Evidence-Based Gap Analysis</p>
  <h2>Seven Structural Gaps Blocking Commercial Channel Scale.</h2>
  <p class="muted">Observed directly across `backend/app/api/v1/endpoints/license.py`, `webone/src/index.ts`, and `smritisys-ui/functions/api/[[path]].js`.</p>

  <table>
    <thead>
      <tr>
        <th style="width:7%;">ID</th>
        <th style="width:23%;">Gap &amp; Finding</th>
        <th style="width:36%;">Repository Evidence Observed</th>
        <th style="width:34%;">Proposed Architectural Resolution</th>
      </tr>
    </thead>
    <tbody>
      <tr>
        <td><strong>G1</strong></td>
        <td><strong>Dead Login Portals</strong></td>
        <td>`webone` `/partners/login/` &amp; `/customers/login/` POST forms hit Worker `404` (`src/index.ts`).</td>
        <td class="col-win">Replace static notices with federated SSO bridge into `smritisys.com` org sessions.</td>
      </tr>
      <tr>
        <td><strong>G2</strong></td>
        <td><strong>Zero Territory Lock</strong></td>
        <td>`organizations` &amp; `partner_customer_links` have no unique `pincode` or `district` enforcement.</td>
        <td class="col-win">Add `partner_territories` with partial unique SQLite indexes (1:1 PIN &amp; District).</td>
      </tr>
      <tr>
        <td><strong>G3</strong></td>
        <td><strong>Unwired Payout Math</strong></td>
        <td>`partner_accounts` &amp; `partner_commissions` have 0 API routes; no 35%+10%/15% or 7% logic.</td>
        <td class="col-win">Ship immutable `partner_commissions` + bi-weekly `partner_payout_batches` runner.</td>
      </tr>
      <tr>
        <td><strong>G4</strong></td>
        <td><strong>Unrouted Leads</strong></td>
        <td>`website_enquiries` lacks PIN/District; `deal_registrations` (`0030`) has no 30d expiry or phone dedup.</td>
        <td class="col-win">HMAC bridge `webone -&gt; smritisys` + auto-assign PIN Partner + 24h SLA escalation.</td>
      </tr>
      <tr>
        <td><strong>G5</strong></td>
        <td><strong>Generic Retail UX</strong></td>
        <td>`distributor.html` describes POS/godowns; `portal.html` misses `.edu v3` &amp; campus telemetry.</td>
        <td class="col-win">Ship 4 dedicated Coaching EduOS workspace skins honoring Rule 014 &amp; Rule 010.</td>
      </tr>
      <tr>
        <td><strong>G6</strong></td>
        <td><strong>Key Entropy &amp; Signing</strong></td>
        <td>Nov 14 audit flagged 96-bit (24-char) key truncation &amp; signer verification checklist items.</td>
        <td class="col-win">Enforce 192-bit (48-char) activation credentials &amp; verify `LICENSE_SIGNER` binding.</td>
      </tr>
      <tr>
        <td><strong>G7</strong></td>
        <td><strong>Blind Fleet Health</strong></td>
        <td>License refresh sends no non-PII backup age, app version, or seat ratio snapshot upstream.</td>
        <td class="col-win">Append anonymized `customer_health_snapshots` on 24h refresh (0 student PII).</td>
      </tr>
    </tbody>
  </table>

  <p class="eyebrow" style="margin-top:8px;">03 &middot; Proposed Topology: &ldquo;Federation Over Duplication&rdquo; (SSOT Rule 001 &amp; 002)</p>
  <div class="grid-3">
    <div class="plane-box" style="border-top:4px solid #32896e;">
      <div class="card-tag" style="color:#32896e;">Plane A &middot; Windows Campus PC</div>
      <h3>PrathamOne EduOS</h3>
      <p style="font-size:7.9pt;">100% sovereign custodian for Students, CRM Leads, Receipts, Payroll &amp; `.edu v3` Vaults. Sends only signed license refresh (`PRATHAM-*`), `.req` offline files, and non-PII health ping (`v1.201.1`, seat %, backup age).</p>
    </div>
    <div class="plane-box" style="border-top:4px solid #eb8b3a;">
      <div class="card-tag">Plane B &middot; Cloudflare Edge</div>
      <h3>prathamone.com (`webone`)</h3>
      <p style="font-size:7.9pt;">Public marketing, pricing, SHA-256 downloads, PIN-aware enquiry/partner capture (`website_enquiries`), HMAC-SHA256 dispatch webhook to `smritisys.com`, and seamless SSO entry buttons.</p>
    </div>
    <div class="plane-box" style="border-top:4px solid #1a1a50;">
      <div class="card-tag" style="color:#1a1a50;">Plane C &middot; Authority &amp; Finance</div>
      <h3>smritisys.com Control Plane</h3>
      <p style="font-size:7.9pt;">Single Source of Truth in Cloudflare D1 + `license-signer` Worker: Orgs, Roles, `partner_territories`, 30d Deal Locks, Ed25519 License Issuance, Immutable Commission Ledger &amp; 48h Reactivations.</p>
    </div>
  </div>
</section>

<!-- PAGE 3: CANONICAL SSOT SCHEMA & COMMISSION ENGINE -->
<section class="page">
  <p class="eyebrow">04 &middot; Canonical D1 Database Extensions (Reuse Existing Masters)</p>
  <h2>Zero Duplicate Master Tables: Four Surgical Extensions on `smritisys-ui` D1.</h2>
  <p class="muted">Reuses `organizations`, `organization_members`, `people`, `licenses`, `license_activations`, and `license_events` without duplicating identity or license masters.</p>

  <div class="grid-2">
    <div class="card white navy-left">
      <div class="card-tag">Extension 1 &middot; Relationship + Rule</div>
      <h3>`partner_territories` (Exclusivity Lock)</h3>
      <ul class="compact">
        <li>Columns: `partner_organization_id`, `territory_level` (`pincode` | `district`), `pincode`, `district`, `state`, `parent_distributor_org_id`, `status` (`active` | `probation` | `released`), `ramp_ends_at` (+45d), `min_quarterly_deals` (2).</li>
        <li><strong>SQLite Partial Unique Indexes:</strong> Prevents duplicate active partners on the same 6-digit `pincode` or `(state, district)`.</li>
      </ul>
    </div>
    <div class="card white accent-left">
      <div class="card-tag">Extension 2 &middot; Pipeline Governance</div>
      <h3>`deal_registrations` (30-Day Lock + SLA)</h3>
      <ul class="compact">
        <li>Extends Migration `0030` with: `campus_pincode`, `campus_district`, `campus_state`, `director_phone_hash` (SHA-256), `lock_expires_at` (+30d), `demo_logged_at` (+15d extension), `routed_enquiry_id`, `sla_due_at` (+24h), `conflict_flag`.</li>
        <li>Blocks duplicate deal locks on active `(pincode, phone_hash)`.</li>
      </ul>
    </div>
    <div class="card white green-left">
      <div class="card-tag">Extension 3 &middot; Immutable Ledger</div>
      <h3>`partner_commissions` + `partner_payout_batches`</h3>
      <ul class="compact">
        <li>Tracks `commission_type` (`upfront_35`, `qtr_bonus_10`, `qtr_bonus_15`, `district_override_7`, `renewal_trail`), `quarter_code`, `net_software_value`, `rate_pct`, `tds_sec_194h`, `gst_amount`, `net_payable`, `utr_reference`.</li>
        <li>Locked by `BEFORE UPDATE/DELETE` triggers matching `license_events`.</li>
      </ul>
    </div>
    <div class="card white navy-left">
      <div class="card-tag">Extension 4 &middot; Non-PII Snapshot</div>
      <h3>`customer_health_snapshots`</h3>
      <ul class="compact">
        <li>Stores non-PII campus metrics updated on 24h refresh: `license_id`, `installation_id`, `app_version`, `runtime_target` (`desktop`/`hosted`), `active_branches`, `seat_utilization_pct`, `backup_age_hours`.</li>
        <li>Powers T-30/T-14 renewal nudges &amp; stale-vault (&gt;36h) alerts.</li>
      </ul>
    </div>
  </div>

  <p class="eyebrow" style="margin-top:6px;">05 &middot; Automated Payout &amp; Territory Rule Engine Specification</p>
  <table>
    <thead>
      <tr>
        <th style="width:24%;">Rule / Trigger Event</th>
        <th style="width:38%;">Exact Computation / State Transition</th>
        <th style="width:38%;">Settlement / Governance Output</th>
      </tr>
    </thead>
    <tbody>
      <tr>
        <td><strong>Order Paid (Deal 1&ndash;5 / Qtr)</strong></td>
        <td><strong>35%</strong> of Net Software Value (excl. 18% GST &amp; gateway fees) + <strong>7%</strong> to Parent District Distributor.</td>
        <td class="col-win">Queued for Bi-Weekly Payout Run (1st / 16th) within 7 days of bank settlement.</td>
      </tr>
      <tr>
        <td><strong>Qtr Milestone (6&ndash;10 Deals)</strong></td>
        <td>Retroactive <strong>+10%</strong> top-up applied across all qualified deals in `quarter_code` (<strong>45%</strong> total partner share).</td>
        <td class="col-win">Bonus rows appended on 10th post-quarter close; District Override stays <strong>7%</strong>.</td>
      </tr>
      <tr>
        <td><strong>Peak Achiever (11+ Deals)</strong></td>
        <td>Retroactive <strong>+15%</strong> top-up across all quarter closures (<strong>50%</strong> total partner + <strong>7%</strong> district = <strong>57%</strong> cap).</td>
        <td class="col-win">Preserves <strong>43%</strong> net retained SmritiSys margin; exports Sec 194H TDS / GST bill.</td>
      </tr>
      <tr>
        <td><strong>24h Web Lead SLA Check</strong></td>
        <td>Scheduled Cloudflare Cron scans `routed_enquiry_id` without partner activity past `sla_due_at`.</td>
        <td class="col-win">Re-routes lead to District Distributor or HQ Sales Desk (<strong>15%</strong> assisted split).</td>
      </tr>
      <tr>
        <td><strong>90-Day Anti-Hoarding Quota</strong></td>
        <td>Evaluated post 45-day ramp: requires <strong>&ge;2</strong> paid closures/qtr (<strong>&ge;50%</strong> covered PINs for Districts).</td>
        <td class="col-win">2 consecutive missed quarters auto-flip territory `status = 'released'`.</td>
      </tr>
    </tbody>
  </table>
</section>

<!-- PAGE 4: PARTNER & DISTRIBUTOR WORKSPACE WIREFRAMES -->
<section class="page">
  <p class="eyebrow">06 &middot; Proposed UI Blueprint (Part I) &mdash; Channel Partner &amp; District Distributor</p>
  <h2>Role-Scoped Workspaces Aligned to Rule 014 Sleek Linear/Stripe Standards.</h2>
  <p class="muted">Enforces 2-layer compact headers (&le;120px combined), 44px single-surface KPI ribbons, tabular monospace amounts, and zero out-of-context buttons.</p>

  <div class="wire-bar">
    <span>PANEL A &middot; PIN-CODE CHANNEL PARTNER WORKSPACE (`/partner.html` &rarr; PIN Partner View)</span>
    <span>PIN Lock: 400072 &middot; Status: ACTIVE</span>
  </div>
  <div class="wire-body" style="margin-bottom:10px;">
    <div class="kpi-strip">
      <div class="kpi-chip"><strong>400072 (1:1)</strong><span>Exclusive Territory PIN</span></div>
      <div class="kpi-chip"><strong>4 / 6 Deals</strong><span>+10% Qtr Bonus Tracker</span></div>
      <div class="kpi-chip"><strong>5 Active Locks</strong><span>30-Day Pipeline Guard</span></div>
      <div class="kpi-chip"><strong>&#8377;43,750</strong><span>Realized Payout (Q4)</span></div>
    </div>
    <div class="grid-3" style="margin-bottom:0;">
      <div class="card white">
        <div class="card-tag">Tab 1 &middot; Leads &amp; Territory</div>
        <h3>24h SLA Inbox &amp; Deal Lock</h3>
        <p style="font-size:7.6pt;margin:0;">View auto-routed `prathamone.com` leads in assigned PINs; register new institutes with mobile hash collision check &amp; +15d demo extension button.</p>
      </div>
      <div class="card white">
        <div class="card-tag">Tab 2 &middot; Serials &amp; Keys</div>
        <h3>Code Inventory &amp; Reveal</h3>
        <p style="font-size:7.6pt;margin:0;">Pre-allocated 48-char license keys with password-gated reveal (`license_code_inventory`) and one-click customer org setup invites.</p>
      </div>
      <div class="card white">
        <div class="card-tag">Tab 3 &middot; Payout Ledger</div>
        <h3>35% + Bonus &amp; TDS Slips</h3>
        <p style="font-size:7.6pt;margin:0;">Line-by-line upfront 35%, quarterly +10%/+15% slab thermometer, Year-2+ 15&ndash;20% renewal trail, Sec 194H TDS certificates &amp; UTR status.</p>
      </div>
    </div>
  </div>

  <div class="wire-bar" style="background:#b45309;">
    <span>PANEL B &middot; DISTRICT DISTRIBUTOR MASTER WORKSPACE (`/partner.html` &rarr; District View)</span>
    <span>District: Mumbai Suburban &middot; Coverage: 64%</span>
  </div>
  <div class="wire-body">
    <div class="kpi-strip">
      <div class="kpi-chip"><strong>28 / 44 PINs</strong><span>District Coverage (&ge;50%)</span></div>
      <div class="kpi-chip"><strong>18 Sub-Partners</strong><span>Active PIN Partners</span></div>
      <div class="kpi-chip"><strong>&#8377;31,500</strong><span>7% Master Override</span></div>
      <div class="kpi-chip"><strong>3 Escalated</strong><span>Open PIN / Missed SLA</span></div>
    </div>
    <div class="grid-2" style="margin-bottom:0;">
      <div class="card white accent-left">
        <div class="card-tag">Territory Heatmap &amp; Recruitment</div>
        <h3>District PIN Heatgrid &amp; KYC Invites</h3>
        <p style="font-size:7.7pt;margin:0;">Visual matrix of Covered vs Open vs Probation PINs inside the district. Issue `partner_invites` directly to recruit sub-partners into empty PINs and track their 45-day ramp + quarterly 2-deal health.</p>
      </div>
      <div class="card white green-left">
        <div class="card-tag">Direct + Override Economics</div>
        <h3>40%&ndash;50% Direct &amp; 7% Override Console</h3>
        <p style="font-size:7.7pt;margin:0;">Close open-PIN deals directly at 40%&ndash;50% commission, rescue missed 24h SLA leads across the district, and audit every 7% override credit generated by downstream PIN partners.</p>
      </div>
    </div>
  </div>
</section>

<!-- PAGE 5: CUSTOMER PORTAL & HQ COMMAND DESK -->
<section class="page">
  <p class="eyebrow">07 &middot; Proposed UI Blueprint (Part II) &mdash; Customer Panel &amp; HQ Command</p>
  <h2>Zero-Cloud-PII Coaching Institute Panel &amp; Central Revenue Command.</h2>
  <p class="muted">Replaces generic retail labels in `portal.html` &amp; `admin.html` with campus-ready lifecycle self-service and internal arbitration.</p>

  <div class="wire-bar" style="background:#32896e;">
    <span>PANEL C &middot; COACHING INSTITUTE CUSTOMER PORTAL (`portal.prathamone.com` / `portal.html`)</span>
    <span>Edition: Professional Unlimited &middot; v1.201.1</span>
  </div>
  <div class="wire-body" style="margin-bottom:10px;">
    <div class="kpi-strip">
      <div class="kpi-chip"><strong>ACTIVE (320d)</strong><span>Annual Lease &amp; 14d Grace</span></div>
      <div class="kpi-chip"><strong>PRATHAM-8F2A</strong><span>Bound Campus Host PC</span></div>
      <div class="kpi-chip"><strong>14 hrs ago</strong><span>.edu v3 Vault Freshness</span></div>
      <div class="kpi-chip"><strong>6 / 10 Seats</strong><span>LAN Concurrent Devices</span></div>
    </div>
    <div class="grid-3" style="margin-bottom:0;">
      <div class="card white">
        <div class="card-tag">1 &middot; Node &amp; Offline Wizard</div>
        <h3>Hardware Transfer &amp; `.req`</h3>
        <p style="font-size:7.6pt;margin:0;">Inspect active `PRATHAM-*` node lock, initiate 48h cooldown machine transfer, or upload signed offline `.req` request to download `.lic` lease.</p>
      </div>
      <div class="card white">
        <div class="card-tag">2 &middot; Safe In-Place Upgrades</div>
        <h3>Verified EXE &amp; SHA-256</h3>
        <p style="font-size:7.6pt;margin:0;">Download Authenticode-signed `Setup_v*.exe`, verify SHA-256 hash, view Rule 013 in-place upgrade checklist, and verify `.edu v3` escrow status.</p>
      </div>
      <div class="card white">
        <div class="card-tag">3 &middot; Billing &amp; Direct Desk</div>
        <h3>GST Invoices &amp; Tickets</h3>
        <p style="font-size:7.6pt;margin:0;">Download GST tax invoices, manage AMC / renewal requests, log direct priority tickets to engineering, and raise custom feature requests.</p>
      </div>
    </div>
  </div>

  <div class="wire-bar">
    <span>PANEL D &middot; SMRITISYS HQ OPERATIONS &amp; REVENUE COMMAND (`admin.html` v2)</span>
    <span>Authority: `license-signer` + D1 Control Plane</span>
  </div>
  <div class="wire-body">
    <div class="grid-2" style="margin-bottom:0;">
      <div class="card white navy-left">
        <div class="card-tag">Governance &amp; Security Queues</div>
        <h3>Arbiter, Serials &amp; 48h Transfers</h3>
        <ul class="compact">
          <li><strong>Territory Arbiter:</strong> Approve PIN/District charters &amp; review anti-hoarding auto-releases.</li>
          <li><strong>Deal Collision Desk:</strong> Resolve overlapping claims via timestamped `director_phone_hash`.</li>
          <li><strong>Serial Minting:</strong> Generate `ACT-` 192-bit (48-char) key batches &amp; allocate to partners.</li>
          <li><strong>Reactivation Queue:</strong> Audited `ADMIN_OVERRIDE` for urgent hardware replacements inside 48h cooldown.</li>
        </ul>
      </div>
      <div class="card white accent-left">
        <div class="card-tag">Finance &amp; Renewal Telemetry</div>
        <h3>Payout Batch Runner &amp; Fleet Radar</h3>
        <ul class="compact">
          <li><strong>1st &amp; 16th Settlement Runner:</strong> Compute 35% + Qtr bonus + 7% override, apply 194H TDS, export NEFT/IMPS batch CSV &amp; store UTR.</li>
          <li><strong>Fleet Telemetry Radar:</strong> Identify campuses with expiring subscriptions (T-30/T-14/T-7) or backup age &gt;36h (without seeing any student data).</li>
        </ul>
      </div>
    </div>
  </div>
</section>

<!-- PAGE 6: API CONTRACTS, PRIVACY BOUNDARY & 8-WEEK ROADMAP -->
<section class="page">
  <p class="eyebrow">08 &middot; Cross-Repository API &amp; DPDP Privacy Contracts</p>
  <h2>Minimal, Authenticated Integration Surface Across All 3 Repositories.</h2>

  <table>
    <thead>
      <tr>
        <th style="width:26%;">Integration Link</th>
        <th style="width:38%;">API Contract / Signed Payload</th>
        <th style="width:36%;">Security &amp; SSOT Guarantee</th>
      </tr>
    </thead>
    <tbody>
      <tr>
        <td><strong>`webone` &rarr; `smritisys`</strong></td>
        <td>`POST /api/intake/webone` (enquiry + PIN + partner apply)</td>
        <td class="col-win">HMAC-SHA256 signature + replay timestamp; preserves Turnstile check.</td>
      </tr>
      <tr>
        <td><strong>`PrathamOne` &rarr; `smritisys`</strong></td>
        <td>`POST /api/license/refresh` (+ optional `health_snapshot`)</td>
        <td class="col-win">Ed25519 installation proof; strictly zero student/lead/fee PII fields.</td>
      </tr>
      <tr>
        <td><strong>`smritisys` Partner API</strong></td>
        <td>`/api/partner/territories`, `/api/partner/commissions`, `/api/distributor/network`</td>
        <td class="col-win">Scoped to active `partner_organization_id` via server membership ACL.</td>
      </tr>
      <tr>
        <td><strong>`smritisys` Settlement API</strong></td>
        <td>`POST /api/admin/payout-batches/run`, `PATCH .../mark-paid`</td>
        <td class="col-win">SuperAdmin + View-First confirm; writes immutable ledger triggers.</td>
      </tr>
    </tbody>
  </table>

  <div class="callout green">
    <strong>Non-Negotiable DPDP Act 2023 &amp; Zero-Server-Access Boundary:</strong> Control-plane tables and partner panels NEVER access, sync, or expose student profiles, enquiry phonebooks, batch test scores, teacher salary registers, or student fee receipts. Partners track <em>institute deals and payouts</em>; coaching institutes retain 100% physical campus custody.
  </div>

  <p class="eyebrow" style="margin-top:8px;">09 &middot; 4-Phase Delivery Roadmap (8 Weeks)</p>
  <div class="grid-2">
    <div class="card white navy-left">
      <div class="card-tag">Phase 1 &amp; 2 &middot; Weeks 1&ndash;4</div>
      <h3>Auth Bridge, PIN Locks &amp; 24h Lead Router</h3>
      <p style="font-size:7.8pt;margin:0;"><strong>W1&ndash;2:</strong> Upgrade `website_enquiries` with PIN/District, connect `webone &rarr; smritisys` HMAC webhook, activate `/partners/login/` &amp; `/customers/login/` SSO, enforce 48-char 192-bit keys.<br/><strong>W3&ndash;4:</strong> Ship `partner_territories` unique indexes, `deal_registrations` 30d lock + collision dedup, 24h SLA router, and District PIN Heatgrid.</p>
    </div>
    <div class="card white accent-left">
      <div class="card-tag">Phase 3 &amp; 4 &middot; Weeks 5&ndash;8</div>
      <h3>Commission Engine &amp; Coaching Self-Service UX</h3>
      <p style="font-size:7.8pt;margin:0;"><strong>W5&ndash;6:</strong> Launch automated 35%+10%/15% + 7% commission ledger, 1st/16th Sec 194H TDS batch runner, 90d anti-hoarding cron, and non-PII `customer_health_snapshots`.<br/><strong>W7&ndash;8:</strong> Release PrathamOne EduOS-branded `partner.html` &amp; `portal.html` views (`.req`/`.lic` wizard, `.edu v3` badge, GST billing).</p>
    </div>
  </div>

  <div style="background:#1a1a50;color:#ffffff;border-radius:10px;padding:14px 18px;margin-top:8px;">
    <p class="eyebrow" style="color:#f6ba86;margin-bottom:3px;">Blueprint Authority &amp; Engineering Desk</p>
    <div class="grid-2" style="margin-bottom:0;">
      <div style="background:rgba(255,255,255,0.08);padding:8px 11px;border-radius:7px;">
        <strong style="color:#f6ba86;font-size:7.5pt;text-transform:uppercase;">Authored &amp; Architected By</strong><br />
        <span style="font-size:8.2pt;"><strong>Author:</strong> Jawahar R. Mallah (Principal Systems Architect)<br /><strong>Founder &amp; MD:</strong> Pushpa M &middot; SmritiSys &amp; AITDL Networks</span>
      </div>
      <div style="background:rgba(255,255,255,0.08);padding:8px 11px;border-radius:7px;">
        <strong style="color:#f6ba86;font-size:7.5pt;text-transform:uppercase;">Commercial &amp; Control-Plane Desk</strong><br />
        <span style="font-size:8.2pt;">Phone / WhatsApp: <strong>+91 9323 023 007</strong> (8 AM&ndash;8 PM IST)<br />Email: <strong>contact@prathamone.com</strong> &middot; <strong>partners@prathamone.com</strong></span>
      </div>
    </div>
  </div>
</section>

</body>
</html>
"""


def build_blueprint_pdf(pdf_path: Path) -> None:
    """Renders 6-page Architectural Blueprint PDF with running SVG headers, author footers & metadata."""
    import re
    html = re.sub(r"`([^`]+)`", r"<code>\1</code>", build_blueprint_pdf_html())
    temp_pdf = pdf_path.with_suffix(".raw.pdf")
    mark_uri = _file_b64_uri(OFFICIAL_MARK_SVG, "image/svg+xml")
    mark_img = f'<img src="{mark_uri}" style="height:12px;width:auto;vertical-align:-2px;margin-right:6px;" />'

    header_html = f"""
    <div style="width:100%;font-family:'Segoe UI',sans-serif;font-size:7.5pt;color:#60627a;
                padding:0 14mm 4px 14mm;border-bottom:1px solid #e1e2ec;
                display:flex;justify-content:space-between;align-items:center;">
      <span style="display:flex;align-items:center;">{mark_img}<strong style="color:#1a1a50;">PrathamOne EduOS</strong>&nbsp;&middot; Partner &amp; Customer Panel Blueprint ({PRODUCT_VERSION})</span>
      <span style="color:#eb8b3a;font-weight:700;">SSOT Architecture &middot; SmritiSys &amp; AITDL Networks</span>
    </div>
    """

    footer_html = """
    <div style="width:100%;font-family:'Segoe UI',sans-serif;font-size:7.2pt;color:#60627a;
                padding:4px 14mm 0 14mm;border-top:1px solid #e1e2ec;
                display:flex;justify-content:space-between;align-items:center;">
      <span><strong style="color:#1a1a50;">Author:</strong> Jawahar R. Mallah (System Architect) &middot; <strong style="color:#1a1a50;">Leadership:</strong> Pushpa M (MD) &middot; SmritiSys &amp; AITDL Networks &middot; +91 9323 023 007</span>
      <span style="font-weight:700;color:#1a1a50;">Page <span class="pageNumber"></span> of <span class="totalPages"></span></span>
    </div>
    """

    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page()
        page.set_content(html, wait_until="load")
        page.pdf(
            path=str(temp_pdf),
            format="A4",
            print_background=True,
            display_header_footer=True,
            header_template=header_html,
            footer_template=footer_html,
            margin={"top": "21mm", "bottom": "20mm", "left": "14mm", "right": "14mm"},
        )
        browser.close()

    doc = fitz.open(str(temp_pdf))
    doc.set_metadata(
        {
            "title": f"PrathamOne EduOS {PRODUCT_VERSION} — Partner & Customer Management Panel Blueprint",
            "author": "Jawahar R. Mallah (System Architect) | Pushpa M (Founder & MD) — SmritiSys & AITDL Networks",
            "subject": "Multi-Repo Research, Gap Analysis, SSOT D1 Extensions & 4-Role Partner/Customer Panel Blueprint",
            "keywords": "Partner Panel, Customer Portal, PrathamOne EduOS, SmritiSys, PIN Exclusivity, SSOT, Jawahar R. Mallah, Pushpa M",
            "creator": "SmritiSys & AITDL Networks (https://prathamone.com/)",
        }
    )
    doc.save(str(pdf_path))
    doc.close()
    temp_pdf.unlink(missing_ok=True)


def _styled_table(slide, rows, col_widths, x: float = 0.6, y: float = 1.92, h: float = 4.55, highlight_col: int | None = None, font_pt: int = 10):
    """Renders a clean styled comparison or specification table on a PPTX slide."""
    tbl = slide.shapes.add_table(len(rows), len(col_widths), Inches(x), Inches(y), Inches(sum(col_widths)), Inches(h)).table
    for idx, w in enumerate(col_widths):
        tbl.columns[idx].width = Inches(w)
    for r_idx, row in enumerate(rows):
        for c_idx, val in enumerate(row):
            cell = tbl.cell(r_idx, c_idx)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            cell.fill.solid()
            is_hi = highlight_col is not None and c_idx == highlight_col and r_idx > 0
            cell.fill.fore_color.rgb = NAVY if r_idx == 0 else (EMERALD_BG if is_hi else (WHITE if r_idx % 2 == 1 else BG_LIGHT))
            p = cell.text_frame.paragraphs[0]
            p.text = val
            p.font.name = FONT_BODY
            p.font.size = Pt(font_pt + 0.5 if r_idx == 0 else font_pt)
            p.font.bold = r_idx == 0 or c_idx == 0 or is_hi
            p.font.color.rgb = WHITE if r_idx == 0 else (RGBColor(20, 75, 58) if is_hi else INK)
    return tbl


def build_blueprint_pptx(pptx_path: Path) -> None:
    """Generates a 10-slide 16:9 Architectural Blueprint Deck with native OOXML SVG, headers & footers."""
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    prs.core_properties.title = f"PrathamOne EduOS {PRODUCT_VERSION} — Partner & Customer Management Panel Blueprint"
    prs.core_properties.author = "Jawahar R. Mallah"
    prs.core_properties.subject = "Multi-Repo Research, Gap Analysis & Unified Panel Architecture"
    prs.core_properties.comments = (
        "Author & System Architect: Jawahar R. Mallah | Founder & Managing Director: Pushpa M | "
        "SmritiSys & AITDL Networks | https://prathamone.com/"
    )

    blank = prs.slide_layouts[6]
    total = 10
    logo_w = 2.45

    fallback_png = pptx_path.with_suffix(".logo_fallback.png")
    _rasterize_svg(OFFICIAL_LOGO_SVG, fallback_png, width_px=2400)
    svg_part = Part(
        PackURI("/ppt/media/prathamone-eduos-logo.svg"),
        "image/svg+xml",
        prs.part.package,
        blob=OFFICIAL_LOGO_SVG.read_bytes(),
    )

    # SLIDE 1: COVER
    s1 = prs.slides.add_slide(blank)
    _rect(s1, 0, 0, 13.333, 7.5, BG_LIGHT)
    _rect(s1, 0, 0, 13.333, 0.42, NAVY)
    _rect(s1, 0, 0.42, 13.333, 0.04, ORANGE)
    _tb(s1, 0.6, 0.07, 8.4, 0.28, f"PRATHAMONE EduOS  ·  PARTNER & CUSTOMER PANEL BLUEPRINT ({PRODUCT_VERSION})", size=9, color=WHITE, bold=True, anchor=MSO_ANCHOR.MIDDLE)
    _tb(s1, 9.1, 0.07, 3.63, 0.28, "prathamone.com  ·  +91 9323 023 007", size=9, color=RGBColor(246, 186, 134), bold=True, align=PP_ALIGN.RIGHT, anchor=MSO_ANCHOR.MIDDLE)

    _card(s1, 0.6, 0.72, 12.133, 6.02, fill=WHITE, border=ORANGE, radius_pt=1.5)
    _add_svg_picture(s1, prs, svg_part, fallback_png, 1.0, 1.08, 3.85)

    _tb(s1, 1.0, 2.08, 7.3, 0.30, "DEEP RESEARCH & SSOT ARCHITECTURAL BLUEPRINT", size=10.5, color=ORANGE_DEEP, bold=True)
    _tb(s1, 1.0, 2.40, 7.3, 1.15, "Partner & Customer Management Panel Architecture.", size=28, color=NAVY, bold=True)
    _tb(
        s1, 1.0, 3.62, 7.1, 1.05,
        "Unifying PIN-Code Channel Partners (35% + 10–15% Bonus), District Distributors (7% Override), and Coaching Institute Self-Service across PrashantAcademy, webone & smritisys-ui without duplicating master data.",
        size=12, color=MUTED,
    )

    stats = [("3 Repos", "Codebases Audited"), ("7 Gaps", "Blockers Identified"), ("4 Panels", "Role Workspaces"), ("0 PII", "Student Data Uploaded")]
    for idx, (val, lbl) in enumerate(stats):
        bx = 1.0 + idx * 1.75
        _card(s1, bx, 4.95, 1.60, 1.35, fill=BG_LIGHT, border=BORDER)
        _rect(s1, bx, 4.95, 1.60, 0.06, NAVY if idx % 2 == 0 else ORANGE)
        _tb(s1, bx + 0.1, 5.15, 1.40, 0.55, val, size=19, color=NAVY, bold=True, align=PP_ALIGN.CENTER)
        _tb(s1, bx + 0.1, 5.72, 1.40, 0.42, lbl, size=9, color=MUTED, bold=True, align=PP_ALIGN.CENTER)

    _card(s1, 8.55, 1.05, 3.80, 5.25, fill=NAVY, border=NAVY)
    _tb(s1, 8.85, 1.28, 3.20, 0.30, "BLUEPRINT AUTHOR & GOVERNANCE", size=9.5, color=RGBColor(246, 186, 134), bold=True)
    _rect(s1, 8.85, 1.64, 3.20, 0.015, RGBColor(70, 74, 132))
    _tb(s1, 8.85, 1.85, 3.20, 0.32, "Jawahar R. Mallah", size=14.5, color=WHITE, bold=True)
    _tb(s1, 8.85, 2.18, 3.20, 0.32, "System Architect & Principal Systems Engineer", size=9.5, color=RGBColor(246, 186, 134), bold=True)
    _tb(s1, 8.85, 2.50, 3.20, 0.85, "Lead researcher & architect of the SSOT three-plane federation, D1 territory schema, Ed25519 signing boundary & payout engine.", size=9.2, color=RGBColor(215, 218, 238))
    _rect(s1, 8.85, 3.45, 3.20, 0.015, RGBColor(70, 74, 132))
    _tb(s1, 8.85, 3.65, 3.20, 0.32, "Pushpa M", size=14.5, color=WHITE, bold=True)
    _tb(s1, 8.85, 3.98, 3.20, 0.32, "Founder & Managing Director", size=9.5, color=RGBColor(246, 186, 134), bold=True)
    _tb(s1, 8.85, 4.30, 3.20, 0.80, "Executive sponsor governing channel exclusivity, PIN/District policy charters & partner payout operations.", size=9.2, color=RGBColor(215, 218, 238))
    _rect(s1, 8.85, 5.20, 3.20, 0.015, RGBColor(70, 74, 132))
    _tb(s1, 8.85, 5.38, 3.20, 0.72, "Desk: +91 9323 023 007  (8 AM–8 PM IST)\nEmail: contact@prathamone.com\nOrganization: SmritiSys & AITDL Networks", size=9.2, color=WHITE, bold=True)

    _rect(s1, 0.6, 6.95, 12.133, 0.015, BORDER)
    _tb(s1, 0.6, 7.01, 10.9, 0.32, "Author: Jawahar R. Mallah (System Architect)  ·  Leadership: Pushpa M (Founder & MD)  ·  SmritiSys & AITDL Networks  ·  +91 9323 023 007", size=8.2, color=MUTED, anchor=MSO_ANCHOR.MIDDLE)
    _tb(s1, 11.6, 7.01, 1.133, 0.32, f"Slide 01 / {total:02d}", size=8.8, color=NAVY, bold=True, align=PP_ALIGN.RIGHT, anchor=MSO_ANCHOR.MIDDLE)

    # SLIDE 2: AS-IS REPO RESEARCH
    s2 = prs.slides.add_slide(blank)
    _chrome(s2, prs, "01 · Deep Codebase Audit (As-Is State)", "Current Capabilities Across All Three Repositories", "Empirical inventory verified directly in PrashantAcademy, webone & smritisys-ui.", 2, total, logo_w, svg_part, fallback_png)
    _feature_card(s2, 0.6, 2.00, 3.85, 4.55, "PrashantAcademy (EduOS v1.201.1)", "Product & Campus Verifier", "Dual-target FastAPI runtime (desktop EXE / hosted) pinned to smritisys.com authority.\n\nEnforces PRATHAM-* hardware lock (Rule 016), 24h refresh, 14d offline grace, 30d trial & self-service reactivation endpoints.\n\nNo local partner attribution metadata.", NAVY)
    _feature_card(s2, 4.74, 2.00, 3.85, 4.55, "webone (prathamone.com)", "Public Storefront & Leads", "Cloudflare Worker + D1 accepts demo, enquiry & partner applications (website_enquiries).\n\nStatic /partners/login/ and /customers/login/ display notices and POST to 404.\n\nPublishes Starter (₹14,999) and Pro (₹24,999) pricing + 35%+10–15% partner policy.", ORANGE)
    _feature_card(s2, 8.88, 2.00, 3.85, 4.55, "smritisys-ui (smritisys.com)", "Control Plane Foundation", "Cloudflare Pages + D1 (36 migrations) + isolated Ed25519 license-signer Worker.\n\nExisting SSOT tables: organizations, people, partner_memberships, deal_registrations, licenses & immutable license_events.\n\nMissing PIN locks & payout APIs.", EMERALD)

    # SLIDE 3: 7 GAPS MATRIX
    s3 = prs.slides.add_slide(blank)
    _chrome(s3, prs, "02 · Evidence-Based Gap Analysis", "Seven Blockers Identified From Codebase Inspection", "Every gap maps to an observed file or schema limitation across the three repos.", 3, total, logo_w, svg_part, fallback_png)
    gaps_rows = [
        ("ID", "Gap Observed", "Direct Repository Evidence", "Proposed Resolution"),
        ("G1", "Dead Web Portals", "/partners/login/ & /customers/login/ hit Worker 404", "Federate SSO login into smritisys.com org session"),
        ("G2", "No Territory Exclusivity", "No unique PIN or District constraint in schema.sql", "Add partner_territories partial unique indexes"),
        ("G3", "Unwired Commission Math", "partner_commissions has 0 API endpoints in [[path]].js", "Build 35%+10%/15% + 7% override ledger & TDS runner"),
        ("G4", "Unrouted Web Leads", "website_enquiries lacks PIN; deals lack 30d lock", "HMAC webone -> smritisys webhook + 24h SLA router"),
        ("G5", "Retail OS Generic UX", "distributor.html speaks of godowns, not coaching PINs", "Coach-specific 4 role portals matching Rule 014"),
        ("G6", "Entropy & Signer Audit", "Nov 14 audit noted 96-bit truncation & empty keylist", "Enforce 192-bit (48-char) keys & signer verification"),
        ("G7", "No Non-PII Fleet Health", "Refresh lacks .edu v3 backup age & seat utilization", "Optional anonymized health ping on 24h refresh"),
    ]
    _styled_table(s3, gaps_rows, [0.75, 2.55, 4.35, 4.48], y=1.92, h=4.72, highlight_col=3, font_pt=10)

    # SLIDE 4: FEDERATION OVER DUPLICATION ARCHITECTURE
    s4 = prs.slides.add_slide(blank)
    _chrome(s4, prs, "03 · Target System Topology", "Three-Plane Architecture: Federation Over Duplication", "Respects Rule 001–002 SSOT while keeping campus student data 100% sovereign.", 4, total, logo_w, svg_part, fallback_png)
    _card(s4, 0.6, 2.00, 3.65, 3.60, fill=EMERALD_BG, border=EMERALD, radius_pt=1.5)
    _tb(s4, 0.85, 2.22, 3.15, 0.30, "PLANE A · WINDOWS CAMPUS HOST", size=9.5, color=EMERALD, bold=True)
    _tb(s4, 0.85, 2.55, 3.15, 0.42, "PrathamOne EduOS (Offline-First)", size=15, color=NAVY, bold=True)
    _tb(s4, 0.85, 3.08, 3.15, 2.30, "• Custodianship: 100% local Students, Leads, Fees, Payroll & .edu v3 vaults\n• Upward Traffic: Signed lease refresh (PRATHAM-*), .req offline files & non-PII health ping\n• Zero PII ever uploaded upstream", size=10.5, color=INK)

    _card(s4, 4.84, 2.00, 3.65, 3.60, fill=AMBER_BG, border=ORANGE, radius_pt=1.5)
    _tb(s4, 5.09, 2.22, 3.15, 0.30, "PLANE B · EDGE FUNNEL (WEBONE)", size=9.5, color=ORANGE_DEEP, bold=True)
    _tb(s4, 5.09, 2.55, 3.15, 0.42, "prathamone.com Gateway", size=15, color=NAVY, bold=True)
    _tb(s4, 5.09, 3.08, 3.15, 2.30, "• Turnstile-protected Demo, Enquiry & PIN Partner application forms\n• Captures Campus PIN Code & District\n• Signed HMAC-SHA256 webhook dispatches leads into smritisys.com within seconds\n• SSO redirect to Portal", size=10.5, color=INK)

    _card(s4, 9.08, 2.00, 3.65, 3.60, fill=NAVY_SOFT, border=NAVY, radius_pt=1.5)
    _tb(s4, 9.33, 2.22, 3.15, 0.30, "PLANE C · CONTROL PLANE (SMRITISYS)", size=9.5, color=NAVY, bold=True)
    _tb(s4, 9.33, 2.55, 3.15, 0.42, "Authority, Territory & Payout Hub", size=15, color=NAVY, bold=True)
    _tb(s4, 9.33, 3.08, 3.15, 2.30, "• Cloudflare D1 Single Source of Truth + isolated Ed25519 license-signer\n• Hosts PIN/District locks, 30d Deal Locks, Serial Inventory, Payout Ledger & 48h Reactivations\n• Renders 4 Role-Scoped UI Panels", size=10.5, color=INK)

    _tb(s4, 4.30, 3.40, 0.50, 0.50, "⇄", size=24, color=ORANGE_DEEP, bold=True, align=PP_ALIGN.CENTER)
    _tb(s4, 8.54, 3.40, 0.50, 0.50, "⇄", size=24, color=NAVY, bold=True, align=PP_ALIGN.CENTER)
    _card(s4, 0.6, 5.82, 12.133, 0.85, fill=NAVY, border=NAVY)
    _tb(s4, 0.90, 5.98, 11.5, 0.52, "SSOT Rule 001 & Rule 002 Compliance: Zero duplicated student/staff/fee/identity tables — all new capabilities extend smritisys-ui canonical D1 records.", size=11.5, color=WHITE, bold=True, anchor=MSO_ANCHOR.MIDDLE)

    # SLIDE 5: CANONICAL SSOT DATA EXTENSIONS
    s5 = prs.slides.add_slide(blank)
    _chrome(s5, prs, "04 · Database & SSOT Schema Extensions", "Four Surgical D1 Extensions Built Upon Existing Masters", "Zero redundant customer, organization, or license master tables.", 5, total, logo_w, svg_part, fallback_png)
    _feature_card(s5, 0.6, 1.98, 5.90, 2.25, "New Relationship Table", "partner_territories", "Binds partner_organization_id to 6-digit pincode OR (state, district) + parent_distributor_org_id + 45d ramp.\nPartial unique indexes guarantee 1 Partner per PIN & 1 Distributor per District.", NAVY)
    _feature_card(s5, 6.83, 1.98, 5.90, 2.25, "Extend Migration 0030", "deal_registrations (+ Lock & SLA)", "Adds campus_pincode, campus_district, director_phone_hash, lock_expires_at (+30d), demo_logged_at (+15d), routed_enquiry_id & sla_due_at (+24h) for duplicate conflict detection.", ORANGE)
    _feature_card(s5, 0.6, 4.46, 5.90, 2.25, "Immutable Financial Ledger", "partner_commissions + partner_payout_batches", "Supports upfront_35, qtr_bonus_10/15, district_override_7, renewal_trail, tds_sec_194h, gst_amount & utr_reference — protected by SQLite BEFORE UPDATE/DELETE triggers.", EMERALD)
    _feature_card(s5, 6.83, 4.46, 5.90, 2.25, "Non-PII Fleet Telemetry", "customer_health_snapshots", "Stores app_version, runtime_target (desktop/hosted), active_branches, seat_utilization_pct & backup_age_hours updated cleanly during 24h license refreshes.", NAVY)

    # SLIDE 6: COMMISSION & TERRITORY GOVERNANCE RULES
    s6 = prs.slides.add_slide(blank)
    _chrome(s6, prs, "05 · Commercial Math & Anti-Conflict Engine", "Automated Payout Slabs, Override Stack & Quota Governance", "Every commercial rule from PrathamOne Partner Policy automated server-side.", 6, total, logo_w, svg_part, fallback_png)
    comm_rows = [
        ("Commercial / Territory Rule", "System Calculation / Constraint", "Automated Ledger / Workflow Action"),
        ("PIN Partner Base (1–5 Deals / Qtr)", "35% of Net Realized Software Value (excl. 18% GST)", "Auto-queued for 1st/16th payout run (7d clearance)"),
        ("Qtr Milestone 1 (6–10 Deals / Qtr)", "+10% retroactive bonus across all Qtr deals (45% total)", "Retroactive delta rows generated on Qtr reconciliation"),
        ("Peak Achiever (11+ Deals / Qtr)", "+15% retroactive bonus across all Qtr deals (50% total)", "Maintains 57% max channel cap w/ 7% District Override"),
        ("District Distributor Override", "7% Master Override on downstream PIN partner sales", "Real-time split credited to parent_distributor_org_id"),
        ("24h Inbound Lead SLA", "Timer starts when webone lead hits assigned PIN", "Unattended >24h auto-escalates to District / HQ Desk"),
        ("90-Day Anti-Hoarding Quota", ">=2 paid closures/qtr post 45-day ramp (>=50% district PINs)", "2 missed consecutive Qtrs flip territory status to released"),
    ]
    _styled_table(s6, comm_rows, [3.2, 4.5, 4.43], y=1.92, h=4.72, highlight_col=2, font_pt=10)

    # SLIDE 7: PANEL A & PANEL B (PARTNER + DISTRIBUTOR)
    s7 = prs.slides.add_slide(blank)
    _chrome(s7, prs, "06 · Workspace Blueprints (Part I)", "PIN-Code Partner Panel & District Distributor Master Panel", "Designed to Rule 014 aesthetics: compact <=120px header stacks, 44px KPI ribbons & role tabs.", 7, total, logo_w, svg_part, fallback_png)
    _card(s7, 0.6, 1.98, 5.90, 4.70, fill=WHITE, border=NAVY, accent=NAVY, radius_pt=1.2)
    _tb(s7, 0.90, 2.18, 5.4, 0.28, "PANEL A  ·  PIN-CODE CHANNEL PARTNER", size=9.5, color=ORANGE_DEEP, bold=True)
    _tb(s7, 0.90, 2.48, 5.4, 0.42, "Focused Territory Closing & Payout Console", size=15.5, color=NAVY, bold=True)
    _tb(s7, 0.90, 3.00, 5.4, 3.50, "• 44px KPI Ribbon: Active PINs (1:1), 30d Locks, Qtr Deals (X / 6), Payout (₹)\n• 24h Inbound Lead Inbox: Auto-routed website demo requests inside locked PIN\n• Deal Lock & Collision Check: Instant phone-hash check + +15d demo extension button\n• Assigned Serial Inventory: Password-gated key reveal & one-click institute invite\n• Commission Thermometer: Live 35% -> 45% -> 50% tracker + Sec 194H TDS PDFs\n• Enablement Kit: PA001-DEMO sandbox credentials & branded sales decks", size=10.5, color=INK)

    _card(s7, 6.83, 1.98, 5.90, 4.70, fill=WHITE, border=ORANGE, accent=ORANGE, radius_pt=1.2)
    _tb(s7, 7.13, 2.18, 5.4, 0.28, "PANEL B  ·  DISTRICT DISTRIBUTOR MASTER", size=9.5, color=ORANGE_DEEP, bold=True)
    _tb(s7, 7.13, 2.48, 5.4, 0.42, "District Heatgrid, Sub-Partner Network & 7% Override", size=15.5, color=NAVY, bold=True)
    _tb(s7, 7.13, 3.00, 5.4, 3.50, "• 44px KPI Ribbon: Covered/Total PINs (>=50% Target), Active Sub-Partners, 7% Override (₹)\n• District PIN Heatgrid: Color-coded map of Covered, Probation & Open PIN Codes\n• Partner Recruitment: Direct partner_invites issuance & 45d ramp performance monitor\n• Direct Enterprise Closing: Close open-PIN institutes directly at 40%–50% margin\n• 7% Master Override Ledger: Real-time line items per sub-partner deal realization\n• Escalated Lead Rescue: Claim missed 24h SLA leads across all district PINs", size=10.5, color=INK)

    # SLIDE 8: PANEL C & PANEL D (CUSTOMER + HQ)
    s8 = prs.slides.add_slide(blank)
    _chrome(s8, prs, "07 · Workspace Blueprints (Part II)", "Coaching Customer Self-Service & HQ Revenue Command", "Replaces generic SMRITI Retail OS phrasing with coaching campus lifecycle tools.", 8, total, logo_w, svg_part, fallback_png)
    _card(s8, 0.6, 1.98, 5.90, 4.70, fill=EMERALD_BG, border=EMERALD, accent=EMERALD, radius_pt=1.2)
    _tb(s8, 0.90, 2.18, 5.4, 0.28, "PANEL C  ·  COACHING INSTITUTE CUSTOMER PORTAL", size=9.5, color=EMERALD, bold=True)
    _tb(s8, 0.90, 2.48, 5.4, 0.42, "Campus License, .edu v3 & Hardware Self-Service", size=15.5, color=NAVY, bold=True)
    _tb(s8, 0.90, 3.00, 5.4, 3.50, "• Edition Card: Starter (<=250) / Pro Unlimited / Enterprise + branch allocation\n• Machine Binding: Active PRATHAM-* host fingerprint + 48h surrender cooldown UI\n• Air-Gapped Exchange: Upload .req / download Ed25519 .lic artifact seamlessly\n• Verified Releases: Signed Setup_v*.exe downloads, SHA-256 & Rule 013 guide\n• .edu v3 Vault Monitor: Non-PII backup freshness alert (<36h green / stale amber)\n• Billing & Desk: GST invoices, AMC renewals & direct engineering support chat", size=10.5, color=INK)

    _card(s8, 6.83, 1.98, 5.90, 4.70, fill=WHITE, border=NAVY, accent=NAVY, radius_pt=1.2)
    _tb(s8, 7.13, 2.18, 5.4, 0.28, "PANEL D  ·  SMRITISYS HQ OPERATIONS COMMAND", size=9.5, color=NAVY, bold=True)
    _tb(s8, 7.13, 2.48, 5.4, 0.42, "Territory Arbiter, Payout Runner & Fleet Radar", size=15.5, color=NAVY, bold=True)
    _tb(s8, 7.13, 3.00, 5.4, 3.50, "• Territory & Conflict Arbiter: Approve 1:1 PIN/District charters & phone-hash claims\n• 192-Bit Serial Minting: Generate 48-char ACT-* batches & allocate to partners\n• Payout Batch Runner: Bi-weekly 1st/16th calculation + Sec 194H TDS + NEFT export\n• Reactivation Cooldown Override: Audited emergency hardware migration approval\n• Non-PII Renewal Radar: Flag T-30/T-14 expirations & stale >36h campus vaults\n• Watchdog Automation: Enforce 24h lead escalation & 90-day quota releases", size=10.5, color=INK)

    # SLIDE 9: API & DPDP BOUNDARY
    s9 = prs.slides.add_slide(blank)
    _chrome(s9, prs, "08 · Cross-Repo Contracts & Privacy", "Authenticated API Bridges & Strict DPDP Act 2023 Boundary", "Minimal surface connecting webone, smritisys-ui & PrathamOne EduOS safely.", 9, total, logo_w, svg_part, fallback_png)
    api_rows = [
        ("Link / Contract", "Endpoints & Payloads", "Security & DPDP Guarantee"),
        ("webone -> smritisys", "POST /api/intake/webone (demo/enquiry/partner + PIN)", "HMAC-SHA256 + timestamp replay check"),
        ("PrathamOne -> smritisys", "POST /api/license/refresh (+ non-PII health_snapshot)", "Ed25519 key proof; 0 student/fee PII"),
        ("Partner Panel APIs", "GET/POST /api/partner/territories, /api/partner/commissions", "Org-scoped RBAC; 48h reveal re-auth"),
        ("Distributor APIs", "GET /api/distributor/network, POST /partner/invites", "Parent-child territory tree enforcement"),
        ("HQ Payout Runner", "POST /api/admin/payout-batches/run & /mark-paid", "SuperAdmin + View-First + immutable trigger"),
    ]
    _styled_table(s9, api_rows, [2.75, 4.95, 4.43], y=1.92, h=3.65, highlight_col=2, font_pt=10)
    _card(s9, 0.6, 5.78, 12.133, 0.90, fill=EMERALD_BG, border=EMERALD)
    _tb(s9, 0.90, 5.93, 11.5, 0.60, "Zero-Server-Access Guarantee Preserved: Student profiles, parent phone numbers, fee receipts, and CRM enquiries NEVER cross into webone or smritisys D1.", size=11.5, color=RGBColor(20, 75, 58), bold=True, anchor=MSO_ANCHOR.MIDDLE)

    # SLIDE 10: 8-WEEK ROADMAP & SIGN-OFF
    s10 = prs.slides.add_slide(blank)
    _chrome(s10, prs, "09 · Execution Plan & Sign-Off", "Four-Phase Implementation Roadmap (8 Weeks)", "Incremental, zero-downtime delivery honoring Rules 001–018 across all three repos.", 10, total, logo_w, svg_part, fallback_png)
    phases = [
        ("Phase 1 · Weeks 1–2", "Auth & Key Hardening", "• Add PIN/District to webone enquiries\n• HMAC webone -> smritisys bridge\n• Live SSO on /partners & /customers\n• Enforce 48-char 192-bit keys", NAVY),
        ("Phase 2 · Weeks 3–4", "PIN & Deal Lock Engine", "• Ship partner_territories unique PINs\n• 30d deal lock + phone-hash dedup\n• 24h lead SLA router cron\n• District PIN Heatgrid UI", ORANGE),
        ("Phase 3 · Weeks 5–6", "Payouts & Health Ping", "• 35%+10%/15% & 7% override engine\n• 1st/16th Sec 194H TDS batch runner\n• 90d quota watchdog\n• Optional non-PII health ping", EMERALD),
        ("Phase 4 · Weeks 7–8", "Coaching Self-Service", "• PrathamOne EduOS portal.html & partner.html views\n• .req/.lic upload-download wizard\n• .edu v3 badge & GST invoices", NAVY),
    ]
    for i, (tag, head, desc, acc) in enumerate(phases):
        _feature_card(s10, 0.6 + i * 3.08, 1.98, 2.88, 3.05, tag, head, desc, acc)

    _card(s10, 0.6, 5.24, 12.133, 1.48, fill=NAVY, border=ORANGE, radius_pt=1.3)
    _tb(s10, 0.90, 5.38, 6.8, 0.30, "ARCHITECTURE APPROVAL & CONTACT DESK", size=9.5, color=RGBColor(246, 186, 134), bold=True)
    _tb(s10, 0.90, 5.70, 6.8, 0.85, "Author & Architect: Jawahar R. Mallah  ·  Executive Sponsor: Pushpa M (Founder & MD)\nOrganization: SmritiSys & AITDL Networks  ·  Baseline Edition: PrathamOne EduOS v1.201.0", size=10.5, color=WHITE, bold=True)
    _tb(s10, 8.10, 5.48, 4.35, 1.05, "Phone / WhatsApp: +91 9323 023 007\nEmail: contact@prathamone.com\nPartner Desk: partners@prathamone.com\nPortal: https://prathamone.com/", size=10, color=RGBColor(225, 228, 244), align=PP_ALIGN.RIGHT)

    prs.save(str(pptx_path))
    fallback_png.unlink(missing_ok=True)


def main() -> None:
    COMMERCIAL_DIR.mkdir(parents=True, exist_ok=True)
    pdf_out = COMMERCIAL_DIR / BLUEPRINT_PDF_NAME
    pptx_out = COMMERCIAL_DIR / BLUEPRINT_PPTX_NAME

    build_blueprint_pdf(pdf_out)
    build_blueprint_pptx(pptx_out)

    print(f"Blueprint PDF generated : {pdf_out} ({pdf_out.stat().st_size} bytes)")
    print(f"Blueprint PPTX generated: {pptx_out} ({pptx_out.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
