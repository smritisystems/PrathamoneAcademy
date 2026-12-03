# /**
#  * @file        generate_prathamone_collateral.py
#  * @project     PrathamOne Academy Coaching Institute Management System
#  * @module      scripts
#  *
#  * @author      Jawahar R. Mallah
#  * @organization Smritisys & AITDL Networks
#  * @client      Prashant Academy Coaching Institute
#  * @copyright   Copyright (c) 2026 PrathamOne EduOS
#  * @license     Proprietary
#  *
#  * @version     1.207.0
#  * @created     2026-12-01
#  * @updated     2026-12-03
#  *
#  * @description Generates tenant-neutral PrathamOne EduOS v1.207.0 Product Brochure (PDF with running headers & footers) and Executive Deck (PPTX) using brand colors (#1A1A50 / #EB8B3A).
#  */

from __future__ import annotations

import base64
import shutil
from pathlib import Path

import fitz
from PIL import Image
from playwright.sync_api import sync_playwright
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.opc.constants import RELATIONSHIP_TYPE as RT
from pptx.opc.package import Part
from pptx.opc.packuri import PackURI
from pptx.oxml import parse_xml
from pptx.oxml.ns import nsdecls
from pptx.util import Inches, Pt


ROOT = Path(__file__).resolve().parents[1]
COMMERCIAL_DIR = ROOT / "docs" / "assets" / "commercial"
WEBONE_BROCHURES_DIR = Path(r"F:\Github\webone\public-website\public\brochures")

OFFICIAL_LOGO_PNG = Path(r"F:\Github\webone\public-website\public\brand\prathamone-eduos-logo.png")
OFFICIAL_LOGO_SVG = Path(r"F:\Github\webone\public-website\public\brand\prathamone-eduos-logo.svg")
OFFICIAL_MARK_SVG = Path(r"F:\Github\webone\public-website\public\brand\prathamone-eduos-mark.svg")
CODEX_IMG_PATH = Path(r"F:\Github\webone\public-website\public\images\modules\codex.jpg")

PRODUCT_VERSION = "v1.207.0"
PDF_FILENAME = f"PrathamOne_EduOS_Product_Brochure_{PRODUCT_VERSION}.pdf"
PPTX_FILENAME = f"PrathamOne_EduOS_Executive_Deck_{PRODUCT_VERSION}.pptx"

AUTHOR_LINE = (
    "Author: Jawahar R. Mallah (System Architect & Principal Systems Engineer)  ·  "
    "Leadership: Pushpa M (Founder & MD)  ·  SmritiSys & AITDL Networks"
)
CONTACT_LINE = "+91 9323 023 007  ·  contact@prathamone.com  ·  https://prathamone.com/"

# Color Palette aligned to prathamone.com
NAVY = RGBColor(26, 26, 80)          # #1A1A50
NAVY_DEEP = RGBColor(16, 16, 57)     # #101039
ORANGE = RGBColor(235, 139, 58)      # #EB8B3A
ORANGE_DEEP = RGBColor(180, 83, 9)   # #B45309
BG_LIGHT = RGBColor(248, 248, 252)   # #F8F8FC
WHITE = RGBColor(255, 255, 255)
INK = RGBColor(38, 39, 64)           # #262740
MUTED = RGBColor(96, 98, 122)        # #60627A
BORDER = RGBColor(225, 226, 236)     # #E1E2EC
EMERALD = RGBColor(50, 137, 110)     # #32896E
EMERALD_BG = RGBColor(242, 250, 246)
ROSE = RGBColor(190, 18, 60)
AMBER_BG = RGBColor(255, 247, 237)
NAVY_SOFT = RGBColor(238, 239, 249)

FONT_HEADING = "Segoe UI"
FONT_BODY = "Segoe UI"


def _file_b64_uri(path: Path, mime: str) -> str:
    data = base64.b64encode(path.read_bytes()).decode("ascii")
    return f"data:{mime};base64,{data}"


def build_pdf_html() -> str:
    """Constructs the multi-page A4 HTML brochure with explicit page flow."""
    logo_uri = (
        _file_b64_uri(OFFICIAL_LOGO_SVG, "image/svg+xml")
        if OFFICIAL_LOGO_SVG.exists()
        else _file_b64_uri(OFFICIAL_LOGO_PNG, "image/png")
    )
    codex_uri = _file_b64_uri(CODEX_IMG_PATH, "image/jpeg") if CODEX_IMG_PATH.exists() else ""

    codex_block = (
        f'<div class="media-card"><img src="{codex_uri}" alt="CodeX Privacy Masking" />'
        f'<span>Actual CodeX Numeric Masking &amp; PIN-Protected Reveal Workspace</span></div>'
        if codex_uri
        else ""
    )

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<title>PrathamOne EduOS {PRODUCT_VERSION} &mdash; Executive Product Brochure</title>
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
    font-size: 9.6pt;
    line-height: 1.5;
    -webkit-print-color-adjust: exact;
    print-color-adjust: exact;
  }}
  .page {{
    page-break-after: always;
    break-after: page;
  }}
  .page:last-child {{
    page-break-after: auto;
    break-after: auto;
  }}
  .eyebrow {{
    margin: 0 0 6px;
    color: #eb8b3a;
    font-size: 8.2pt;
    font-weight: 800;
    letter-spacing: 0.13em;
    text-transform: uppercase;
  }}
  h1 {{
    margin: 0 0 10px;
    color: #1a1a50;
    font-size: 25pt;
    line-height: 1.15;
    letter-spacing: -0.02em;
  }}
  h2 {{
    margin: 0 0 8px;
    color: #1a1a50;
    font-size: 16pt;
    line-height: 1.2;
    letter-spacing: -0.015em;
  }}
  h3 {{
    margin: 0 0 5px;
    color: #1a1a50;
    font-size: 11pt;
  }}
  p {{ margin: 0 0 8px; }}
  .muted {{ color: #60627a; }}
  .hero-banner {{
    background: linear-gradient(135deg, #1a1a50 0%, #101039 100%);
    color: #ffffff;
    border-radius: 10px;
    padding: 24px 26px;
    margin-bottom: 16px;
    border-bottom: 4px solid #eb8b3a;
  }}
  .hero-banner h1 {{
    color: #ffffff;
    font-size: 22pt;
    margin-bottom: 8px;
  }}
  .hero-banner p {{
    color: #d7d8ec;
    font-size: 10pt;
    margin: 0 0 12px;
  }}
  .logo-pill {{
    display: inline-block;
    background: #ffffff;
    padding: 8px 14px;
    border-radius: 7px;
    margin-bottom: 14px;
  }}
  .logo-pill img {{
    height: 34px;
    width: auto;
    display: block;
  }}
  .pill-row {{
    display: flex;
    flex-wrap: wrap;
    gap: 7px;
  }}
  .pill {{
    display: inline-block;
    padding: 4px 10px;
    border-radius: 999px;
    font-size: 8pt;
    font-weight: 700;
    background: rgba(255, 255, 255, 0.12);
    color: #ffffff;
    border: 1px solid rgba(255, 255, 255, 0.22);
  }}
  .pill.accent {{
    background: #eb8b3a;
    border-color: #eb8b3a;
    color: #ffffff;
  }}
  .grid-2 {{
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 12px;
    margin-bottom: 12px;
  }}
  .grid-3 {{
    display: grid;
    grid-template-columns: repeat(3, 1fr);
    gap: 10px;
    margin-bottom: 12px;
  }}
  .card {{
    background: #f8f8fc;
    border: 1px solid #e1e2ec;
    border-radius: 8px;
    padding: 12px 14px;
  }}
  .card.white {{
    background: #ffffff;
  }}
  .card.accent-left {{
    border-left: 3.5px solid #eb8b3a;
  }}
  .card.navy-left {{
    border-left: 3.5px solid #1a1a50;
  }}
  .card.green-left {{
    border-left: 3.5px solid #32896e;
    background: #f4fbf8;
  }}
  .card-tag {{
    font-size: 7.5pt;
    font-weight: 800;
    color: #eb8b3a;
    letter-spacing: 0.09em;
    text-transform: uppercase;
    margin-bottom: 3px;
  }}
  .stat-row {{
    display: grid;
    grid-template-columns: repeat(4, 1fr);
    gap: 10px;
    margin: 14px 0;
  }}
  .stat-box {{
    background: #f8f8fc;
    border: 1px solid #e1e2ec;
    border-top: 3px solid #1a1a50;
    border-radius: 7px;
    padding: 10px 10px;
    text-align: center;
  }}
  .stat-num {{
    display: block;
    font-size: 15pt;
    font-weight: 800;
    color: #1a1a50;
    line-height: 1.15;
  }}
  .stat-label {{
    display: block;
    font-size: 7.5pt;
    color: #60627a;
    margin-top: 3px;
    font-weight: 600;
  }}
  .author-box {{
    background: #ffffff;
    border: 1.5px solid #1a1a50;
    border-radius: 9px;
    padding: 14px 16px;
    margin-top: 10px;
  }}
  .author-grid {{
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 14px;
    margin-top: 8px;
  }}
  .author-person {{
    background: #f8f8fc;
    border: 1px solid #e1e2ec;
    border-radius: 7px;
    padding: 10px 12px;
  }}
  .monogram {{
    display: inline-grid;
    place-items: center;
    width: 26px;
    height: 26px;
    border-radius: 50%;
    background: #1a1a50;
    color: #ffffff;
    font-weight: 800;
    font-size: 8.5pt;
    border: 1.5px solid #eb8b3a;
    margin-right: 7px;
    vertical-align: middle;
  }}
  table {{
    width: 100%;
    border-collapse: collapse;
    margin: 10px 0 12px;
    font-size: 8.5pt;
  }}
  th {{
    background: #1a1a50;
    color: #ffffff;
    text-align: left;
    padding: 7px 9px;
    font-weight: 700;
  }}
  td {{
    padding: 6.5px 9px;
    border-bottom: 1px solid #e1e2ec;
    vertical-align: top;
  }}
  tr:nth-child(even) td {{
    background: #fafafe;
  }}
  .col-win {{
    background: #f4fbf8 !important;
    color: #164e3f;
    font-weight: 600;
  }}
  .media-card {{
    border: 1px solid #e1e2ec;
    border-radius: 8px;
    padding: 8px;
    background: #f8f8fc;
    text-align: center;
    margin-top: 8px;
  }}
  .media-card img {{
    width: 100%;
    max-height: 185px;
    object-fit: cover;
    border-radius: 5px;
    border: 1px solid #d7d9e6;
  }}
  .media-card span {{
    display: block;
    margin-top: 5px;
    font-size: 7.5pt;
    color: #60627a;
    font-weight: 600;
  }}
  .badge {{
    display: inline-block;
    background: #eeeff9;
    color: #1a1a50;
    font-size: 7.5pt;
    font-weight: 700;
    padding: 2px 7px;
    border-radius: 4px;
    margin-bottom: 4px;
  }}
  .callout {{
    background: #fff7ed;
    border: 1px solid #f7c99d;
    border-left: 4px solid #eb8b3a;
    border-radius: 7px;
    padding: 10px 13px;
    font-size: 8.8pt;
    margin: 10px 0;
  }}
  code {{
    font-family: Consolas, "Courier New", monospace;
    background: #eeeff9;
    color: #1a1a50;
    padding: 1px 4px;
    border-radius: 3px;
    font-size: 8.2pt;
  }}
  .pricing-card {{
    border: 1px solid #e1e2ec;
    border-radius: 8px;
    padding: 12px;
    background: #ffffff;
  }}
  .pricing-card.featured {{
    border: 2px solid #eb8b3a;
    background: #fffcf8;
  }}
  .price-val {{
    font-size: 16pt;
    font-weight: 800;
    color: #1a1a50;
    margin: 4px 0 6px;
  }}
  ul.compact {{
    margin: 4px 0 0;
    padding-left: 14px;
  }}
  ul.compact li {{
    margin-bottom: 3px;
    font-size: 8.2pt;
  }}
</style>
</head>
<body>

<!-- PAGE 1: COVER & EXECUTIVE ATTRIBUTION -->
<section class="page">
  <div class="hero-banner">
    <div class="logo-pill"><img src="{logo_uri}" alt="PrathamOne EduOS" /></div>
    <p class="eyebrow" style="color:#f6ba86;">Executive Product Overview &amp; Technical Architecture &middot; {PRODUCT_VERSION}</p>
    <h1>The Campus-First Coaching Institute Operating System.</h1>
    <p>Unifying 33 operational workspaces across admissions CRM, academics, EduBoard teaching, examinations, immutable SmritiBooks fees, teacher payroll, and triple-key AES-256-GCM encrypted backups&mdash;hosted 100% on your own Windows PC.</p>
    <div class="pill-row">
      <span class="pill accent">Zero Cloud Lock-In</span>
      <span class="pill">33 Enterprise Modules</span>
      <span class="pill">Wi-Fi LAN HTTPS Access</span>
      <span class="pill">Windows Authenticode Signed</span>
      <span class="pill">DPDP Act 2023 Aligned</span>
    </div>
  </div>

  <div class="stat-row">
    <div class="stat-box"><span class="stat-num">33</span><span class="stat-label">Unified Modules</span></div>
    <div class="stat-box"><span class="stat-num">&lt; 5 ms</span><span class="stat-label">Local Wi-Fi Speed</span></div>
    <div class="stat-box"><span class="stat-num">AES-256</span><span class="stat-label">.edu v3 Vault Backups</span></div>
    <div class="stat-box"><span class="stat-num">&#8377;1.5L+</span><span class="stat-label">3-Year TCO Savings</span></div>
  </div>

  <div class="grid-2">
    <div class="card navy-left">
      <div class="card-tag">Data Sovereignty Promise</div>
      <h3>100% Inside Your Campus PC</h3>
      <p class="muted">Every enquiry, parent phone number, fee receipt, and staff payout stays on your institute&rsquo;s physical NVMe/SSD drive. Even SmritiSys &amp; AITDL Networks cannot view or access your private database.</p>
    </div>
    <div class="card accent-left">
      <div class="card-tag">Financial &amp; Operational Integrity</div>
      <h3>View-First &amp; Immutable Ledger</h3>
      <p class="muted">Read-only View Mode is enforced globally (Rule 010). Posted fee receipts and payouts lock against retroactive deletion, while CodeX numeric masking blocks counter data harvesting.</p>
    </div>
  </div>

  <div class="author-box">
    <div class="card-tag" style="margin-bottom:2px;">Document Control, Engineering Leadership &amp; Author Attribution</div>
    <p style="font-size:8.4pt;color:#60627a;margin-bottom:6px;">Prepared for Coaching Institute Directors, Trustees &amp; Channel Partners &middot; Release <strong>{PRODUCT_VERSION}</strong> &middot; Published <strong>December 2026</strong></p>
    <div class="author-grid">
      <div class="author-person">
        <p style="margin-bottom:4px;"><span class="monogram">JM</span><strong>Jawahar R. Mallah</strong></p>
        <p style="font-size:8pt;color:#eb8b3a;font-weight:700;margin-bottom:4px;">System Architect &amp; Principal Systems Engineer (Document Author)</p>
        <p style="font-size:8pt;color:#474963;margin:0;">Architect of PrathamOne EduOS&rsquo;s 33-module offline-first engine, Single Source of Truth (SSOT) schema governance, 52 Cython-compiled modules, and triple-key AES-256-GCM <code>.edu v3</code> vault system.</p>
      </div>
      <div class="author-person">
        <p style="margin-bottom:4px;"><span class="monogram">PM</span><strong>Pushpa M</strong></p>
        <p style="font-size:8pt;color:#eb8b3a;font-weight:700;margin-bottom:4px;">Founder &amp; Managing Director, SmritiSys &amp; AITDL Networks</p>
        <p style="font-size:8pt;color:#474963;margin:0;">Product creator and custodian of domain governance, institutional data-sovereignty guarantees, onboarding standards, and nationwide customer success operations.</p>
      </div>
    </div>
    <p style="margin:9px 0 0;font-size:8.2pt;color:#1a1a50;font-weight:700;">Organization: SmritiSys &amp; AITDL Networks &nbsp;|&nbsp; Web: https://prathamone.com/ &nbsp;|&nbsp; Desk: +91 9323 023 007 (8 AM&ndash;8 PM IST)</p>
  </div>
</section>

<!-- PAGE 2: CAMPUS-FIRST VS CLOUD SAAS & ZERO SERVER ACCESS -->
<section class="page">
  <p class="eyebrow">01 &middot; Why Campus-First Architecture Matters</p>
  <h2>Why Put Your Institute&rsquo;s Student Leads on Someone Else&rsquo;s Cloud?</h2>
  <p class="muted">Conventional cloud coaching CRMs rent your own database back to you at per-student rates while exposing enquiries, parent contact lists, and fee records to external servers and internet outages.</p>

  <table>
    <thead>
      <tr>
        <th style="width:24%;">What Matters to Your Institute</th>
        <th style="width:36%;">Typical Cloud / SaaS Software</th>
        <th style="width:40%;">PrathamOne EduOS (Campus PC)</th>
      </tr>
    </thead>
    <tbody>
      <tr>
        <td><strong>Where Data Resides</strong></td>
        <td>Vendor or third-party cloud servers outside your physical control.</td>
        <td class="col-win">100% inside your campus Windows PC over local Wi-Fi / LAN.</td>
      </tr>
      <tr>
        <td><strong>Vendor Server Access</strong></td>
        <td>Vendor admins and cloud pipelines can inspect or export leads.</td>
        <td class="col-win">Zero access. SmritiSys &amp; AITDL Networks never store your data.</td>
      </tr>
      <tr>
        <td><strong>Staff Lead Poaching Risk</strong></td>
        <td>Counsellors can export CSV sheets or copy parent phone lists.</td>
        <td class="col-win">CodeX masking &amp; View-First blocks prevent bulk phone export.</td>
      </tr>
      <tr>
        <td><strong>Fee &amp; Cash Fraud Control</strong></td>
        <td>Admin logins can override or purge past transaction trails.</td>
        <td class="col-win">7-table permanent delete block &amp; immutable receipt sequences.</td>
      </tr>
      <tr>
        <td><strong>Internet Outage Impact</strong></td>
        <td>Admissions, attendance, and billing freeze when fiber drops.</td>
        <td class="col-win">Zero downtime. Operates at full speed even with Wi-Fi ISP off.</td>
      </tr>
      <tr>
        <td><strong>Vendor Exit / Non-Renewal</strong></td>
        <td>Account locks immediately; multi-year data held hostage.</td>
        <td class="col-win">Export encrypted <code>.edu v3</code> vaults to your own USB drive anytime.</td>
      </tr>
    </tbody>
  </table>

  <div class="grid-2">
    <div>
      <div class="card green-left" style="margin-bottom:10px;">
        <div class="card-tag">Zero-Server-Access Guarantee</div>
        <h3>Physical Database Ownership</h3>
        <p style="font-size:8.5pt;margin:0;">Signed contractual assurance confirming PrathamOne EduOS runs zero background telemetry uploads of your student, parent, faculty, or financial ledgers&mdash;aligned with India&rsquo;s <strong>DPDP Act 2023</strong>.</p>
      </div>
      <div class="card navy-left">
        <div class="card-tag">Rule 010 &amp; Anti-Tamper Engine</div>
        <h3>Built-In Governance Controls</h3>
        <ul class="compact">
          <li>Global read-only <strong>View Mode</strong> default with auto-locking Edit Mode</li>
          <li><strong>52 Cython-compiled modules</strong> &amp; SHA-256 integrity manifest</li>
          <li><strong>8-Layer Self-Diagnostics</strong> and pre-upgrade database snapshots</li>
        </ul>
      </div>
    </div>
    <div>
      {codex_block}
    </div>
  </div>
</section>

<!-- PAGE 3: CAMPUS LAN ARCHITECTURE & EXCEL 1-CLICK MIGRATION -->
<section class="page">
  <p class="eyebrow">02 &middot; Campus LAN Topology &amp; 15-Minute Migration</p>
  <h2>One Windows Host PC. Every Desk Connected Over Local Wi-Fi.</h2>
  <p class="muted">No expensive server racks, Linux SysAdmins, or recurring cloud hosting bills. PrathamOne turns a standard Windows desktop or laptop into a fast multi-counter campus server.</p>

  <div class="grid-3">
    <div class="card white navy-left">
      <div class="card-tag">Node 01 &middot; Host PC</div>
      <h3>Director / Front-Desk PC</h3>
      <p style="font-size:8.5pt;">Signed <code>Setup.exe</code> installs the FastAPI core engine, embedded PostgreSQL 16 Data Vault (port <code>5433</code> isolated), and automated startup services in minutes.</p>
    </div>
    <div class="card white accent-left">
      <div class="card-tag">Node 02 &middot; Local Wi-Fi</div>
      <h3>Campus Wi-Fi Router</h3>
      <p style="font-size:8.5pt;">Your existing office Wi-Fi router connects every room locally. Admissions, fee receipts, and attendance respond in <strong>&lt; 5 ms</strong>&mdash;completely independent of ISP internet.</p>
    </div>
    <div class="card white green-left">
      <div class="card-tag">Node 03 &middot; Staff Desks</div>
      <h3>Unlimited Counters &amp; Tablets</h3>
      <p style="font-size:8.5pt;">Counsellors, cashiers, and teachers connect via trusted local HTTPS (<code>https://[Host-IP]:8000</code>) on Windows, macOS, iPad, or Android with <strong>&#8377;0 extra user fee</strong>.</p>
    </div>
  </div>

  <div class="callout">
    <strong>Recommended Host PC Specs:</strong> 64-bit Windows 10 (Build 19041+) or Windows 11 &middot; Intel Core i3/i5 or AMD Ryzen &middot; 8 GB RAM (16 GB for 10+ concurrent desks) &middot; 10 GB free SSD space. Root CA script (<code>Install-PrathamOne-SSL.bat</code>) trusts staff browsers in one click.
  </div>

  <p class="eyebrow" style="margin-top:14px;">03 &middot; Zero Manual Re-Entry Migration</p>
  <h2>Switching from Excel or Cloud CRM? Migrate in 15 Minutes.</h2>
  <p class="muted">Avoid manual data entry errors when transitioning mid-session. Import active students, batches, and pending fee balances directly from existing spreadsheets.</p>

  <div class="grid-3">
    <div class="card">
      <span class="badge">STEP 01</span>
      <h3>Upload Spreadsheets</h3>
      <p style="font-size:8.4pt;margin:0;">Select your existing Excel (<code>.xlsx</code>), CSV, or exported Cloud CRM registers with student names, parent numbers, and batch details.</p>
    </div>
    <div class="card">
      <span class="badge">STEP 02</span>
      <h3>Smart Cleanse &amp; Map</h3>
      <p style="font-size:8.4pt;margin:0;">Intelligent column matcher checks 10-digit Indian mobile numbers, detects duplicate entries, and links canonical batches &amp; standards.</p>
    </div>
    <div class="card">
      <span class="badge">STEP 03</span>
      <h3>1-Click Live Commit</h3>
      <p style="font-size:8.4pt;margin:0;">Generates canonical student profiles, historical payment markers, and pending installment schedules immediately with zero downtime.</p>
    </div>
  </div>
</section>

<!-- PAGE 4: 33 MODULES & COACHING FORMATS -->
<section class="page">
  <p class="eyebrow">04 &middot; Complete 33-Module Platform &amp; Coaching Formats</p>
  <h2>Six Connected Pillars &middot; One Single Source of Truth.</h2>
  <p class="muted">Every department operates on canonical master records (Rule 001 &amp; Rule 011), eliminating duplicate data entry across admissions, classrooms, exams, and accounting.</p>

  <div class="grid-3">
    <div class="card white">
      <div class="card-tag">01 &middot; Admissions &amp; CRM</div>
      <h3>9-Tab Enquiry Lifecycle</h3>
      <p style="font-size:8.2pt;margin:0;">Lead capture, counsellor follow-ups, demo class tracking, 4-step student admission wizard, KYC document vault, and ID card printing.</p>
    </div>
    <div class="card white">
      <div class="card-tag">02 &middot; Academics &amp; Library</div>
      <h3>Batches &amp; Digital Vault</h3>
      <p style="font-size:8.2pt;margin:0;">Canonical boards, classes, batches, operational timetable slots (06:00&ndash;22:00), syllabus trackers, and offline Digital Library study packs.</p>
    </div>
    <div class="card white">
      <div class="card-tag">03 &middot; Classroom &amp; QR</div>
      <h3>EduBoard &amp; Attendance</h3>
      <p style="font-size:8.2pt;margin:0;">Interactive EduBoard teaching mode, class recording links, homework issuance, and rapid QR/kiosk student &amp; faculty attendance marking.</p>
    </div>
    <div class="card white">
      <div class="card-tag">04 &middot; Examinations</div>
      <h3>Tests &amp; Rank Cards</h3>
      <p style="font-size:8.2pt;margin:0;">Schedule tests, apply competitive negative marking, generate percentile rank lists, analytics summaries, and printable PDF report cards.</p>
    </div>
    <div class="card white">
      <div class="card-tag">05 &middot; SmritiBooks Finance</div>
      <h3>Fees, Payroll &amp; Budgets</h3>
      <p style="font-size:8.2pt;margin:0;">Term &amp; installment fee matrices, sequential receipts, maker-checker concessions, per-lecture/fixed teacher payroll, expenses, and cash drawer closings.</p>
    </div>
    <div class="card white">
      <div class="card-tag">06 &middot; Security &amp; Vault</div>
      <h3>8-Layer Self-Audit</h3>
      <p style="font-size:8.2pt;margin:0;">Role-based RBAC access, CodeX numeric privacy masking, <code>PA001-DEMO</code> Training Lab sandbox, and triple-key AES-256-GCM backups.</p>
    </div>
  </div>

  <p class="eyebrow" style="margin-top:10px;">05 &middot; Tailored for Indian Coaching Segments</p>
  <div class="grid-3">
    <div class="card accent-left">
      <div class="card-tag">Foundation (Class 8&ndash;12)</div>
      <h3>CBSE, ICSE &amp; State Boards</h3>
      <p style="font-size:8.2pt;margin:0;">Term fee installments, chapter progress logs, parent absent notifications, and clean printed academic report cards.</p>
    </div>
    <div class="card navy-left">
      <div class="card-tag">Competitive Prep</div>
      <h3>NEET, JEE &amp; CET Academies</h3>
      <p style="font-size:8.2pt;margin:0;"><code>+4 / &minus;1</code> negative marking test scoring, cohort percentile rankings, batch reshuffling, and merit scholarship rules.</p>
    </div>
    <div class="card green-left">
      <div class="card-tag">Commerce &amp; Skills</div>
      <h3>CA Foundation &amp; Vocations</h3>
      <p style="font-size:8.2pt;margin:0;">Per-lecture/hourly visiting faculty payroll calculations, batch fee tracking, and daily multi-counter cash reconciliations.</p>
    </div>
  </div>
</section>

<!-- PAGE 5: PRICING & 3-YEAR TCO SAVINGS -->
<section class="page">
  <p class="eyebrow">06 &middot; Transparent Licensing &amp; 3-Year TCO</p>
  <h2>Zero Per-Student Tax. Built to Save &#8377;1.5L&ndash;&#8377;2.4L Over 3 Years.</h2>
  <p class="muted">Unlike cloud CRMs that escalate pricing every time your institute grows or adds a counsellor login, PrathamOne licenses your campus host with predictable investment.</p>

  <div class="grid-3">
    <div class="pricing-card">
      <div class="card-tag">Starter Campus</div>
      <div class="price-val">&#8377;14,999 <span style="font-size:8.5pt;font-weight:500;color:#60627a;">/ year &middot; &#8377;39,999 perpetual</span></div>
      <p style="font-size:8pt;color:#60627a;">Single campus coaching centres up to 250 active students (or Campus Core at &#8377;9,999/yr &le;150).</p>
      <ul class="compact">
        <li>Up to 250 active students</li>
        <li>Unlimited LAN staff logins</li>
        <li>All 33 operational workspaces</li>
        <li>AES-256-GCM <code>.edu v3</code> backups</li>
        <li>8 AM&ndash;8 PM IST phone/WhatsApp desk</li>
      </ul>
    </div>
    <div class="pricing-card featured">
      <div class="card-tag">Professional Institute (3-Yr Lock)</div>
      <div class="price-val">&#8377;24,999 <span style="font-size:8.5pt;font-weight:500;color:#60627a;">/ year &middot; &#8377;69,999 perpetual</span></div>
      <p style="font-size:8pt;color:#60627a;">Unlimited students, 3-Year Price-Lock &amp; 100% pro-rata Starter upgrade credit.</p>
      <ul class="compact">
        <li>Unlimited active students &amp; staff</li>
        <li>CodeX Numeric Masking &amp; Audit</li>
        <li>Teacher Payroll + Maker-Checker</li>
        <li>Free guided Excel 1-click migration</li>
        <li>Priority remote engineering setup</li>
      </ul>
    </div>
    <div class="pricing-card">
      <div class="card-tag">Enterprise Multi-Branch</div>
      <div class="price-val">&#8377;74,999 <span style="font-size:8.5pt;font-weight:500;color:#60627a;">/ 5-branch &middot; &#8377;19,999/branch</span></div>
      <p style="font-size:8pt;color:#60627a;">Multi-city coaching groups with HMAC-SHA256 Zero-PII Director Hub sync.</p>
      <ul class="compact">
        <li>Dedicated branch host licensing</li>
        <li>Consolidated Director Hub Rollup</li>
        <li>Custom print stationery &amp; fee rules</li>
        <li>Dedicated 4-hour engineering SLA</li>
        <li>Staff onboarding workshops</li>
      </ul>
    </div>
  </div>

  <table>
    <thead>
      <tr>
        <th style="width:28%;">Cost Component (300&ndash;500 Students)</th>
        <th style="width:36%;">Typical Per-Student Cloud CRM / ERP</th>
        <th style="width:36%;">PrathamOne EduOS (Professional)</th>
      </tr>
    </thead>
    <tbody>
      <tr>
        <td><strong>Annual License / Subscription</strong></td>
        <td>&#8377;75,000 &ndash; &#8377;1,10,000 / year (per-student pricing)</td>
        <td class="col-win">&#8377;24,999 / year (Unlimited Students)</td>
      </tr>
      <tr>
        <td><strong>Additional Staff / Counsellor Seats</strong></td>
        <td>&#8377;5,000 &ndash; &#8377;10,000 per user / year extra</td>
        <td class="col-win">&#8377;0 (Unlimited LAN Desks Included)</td>
      </tr>
      <tr>
        <td><strong>Excel Onboarding &amp; Migration Fee</strong></td>
        <td>&#8377;10,000 &ndash; &#8377;25,000 one-time onboarding fee</td>
        <td class="col-win">&#8377;0 (Free Guided Excel Migration)</td>
      </tr>
      <tr>
        <td><strong>3-Year Total Cost of Ownership</strong></td>
        <td><strong>&#8377;2,35,000 &ndash; &#8377;3,55,000+</strong></td>
        <td class="col-win"><strong>&#8377;74,997 (Save &#8377;1.6L&ndash;&#8377;2.8L)</strong></td>
      </tr>
    </tbody>
  </table>
</section>

<!-- PAGE 6: AUTHENTICODE, ONBOARDING & CONTACT -->
<section class="page">
  <p class="eyebrow">07 &middot; Verified Software Delivery &amp; Direct Support</p>
  <h2>Authenticode-Signed Installer. Non-Destructive Upgrades.</h2>
  <p class="muted">Every release from v1.195.0 onward (currently <strong>{PRODUCT_VERSION}</strong>) is Authenticode-signed by <strong>Smritisys &amp; AITDL Networks</strong> with published SHA-256 hashes, automated pre-upgrade PostgreSQL snapshots, and zero-touch schema migrations.</p>

  <div class="grid-2">
    <div class="card white navy-left">
      <div class="card-tag">Go-Live Checklist (48 Hours)</div>
      <h3>Six Milestones to Full Campus Operations</h3>
      <ol style="margin:6px 0 0;padding-left:16px;font-size:8.3pt;">
        <li><strong>Install &amp; Activate:</strong> Run signed <code>Setup_{PRODUCT_VERSION}.exe</code> (30-day offline trial included).</li>
        <li><strong>Configure Masters:</strong> Set Academic Year, Boards, Batches &amp; canonical Subjects.</li>
        <li><strong>Faculty &amp; Payroll:</strong> Add users and lecture/fixed payout rates.</li>
        <li><strong>Fee Matrix &amp; Waivers:</strong> Define installment templates &amp; maker-checker limits.</li>
        <li><strong>Import &amp; LAN SSL:</strong> 1-click Excel import + trust SSL batch file on staff laptops.</li>
        <li><strong>Sandbox &amp; Vault:</strong> Train teams safely in <code>PA001-DEMO</code> &amp; schedule backups.</li>
      </ol>
    </div>
    <div class="card white accent-left">
      <div class="card-tag">Rule 013 &amp; Verification Proof</div>
      <h3>Windows Publisher Verification</h3>
      <p style="font-size:8.3pt;">Upgrades strictly preserve <code>{{app}}\\data</code> and <code>.env</code>&mdash;never uninstall before upgrading. Verify every download locally using PowerShell:</p>
      <p style="margin:6px 0;"><code>Get-AuthenticodeSignature .\PrathamOne_EduOS_Setup_{PRODUCT_VERSION}.exe</code></p>
      <p style="font-size:8pt;color:#60627a;margin-top:6px;">Latest Published Release: <strong>{PRODUCT_VERSION}</strong> (3 Dec 2026) &middot; Package: Windows 64-bit Installer (95.09 MiB) &middot; Logs isolated cleanly to <code>%LOCALAPPDATA%\\PrathamOneEduOS\\logs</code>.</p>
    </div>
  </div>

  <div class="author-box" style="background:#1a1a50;color:#ffffff;border:none;margin-top:14px;">
    <p class="eyebrow" style="color:#f6ba86;margin-bottom:4px;">Schedule a Live Wi-Fi-Off Demonstration</p>
    <h2 style="color:#ffffff;margin-bottom:6px;">Experience PrathamOne EduOS Offline With Our Engineers.</h2>
    <p style="color:#d7d8ec;font-size:9pt;margin-bottom:10px;">Book a 15-minute director walkthrough and ask our specialist to turn off external Wi-Fi live during the session to prove zero cloud dependency.</p>
    <div class="grid-2" style="margin-bottom:8px;">
      <div style="background:rgba(255,255,255,0.08);padding:10px 12px;border-radius:7px;">
        <strong style="color:#f6ba86;font-size:8pt;text-transform:uppercase;">Direct Support &amp; Sales Desk</strong><br />
        <span style="font-size:9pt;">Phone / WhatsApp: <strong>+91 9323 023 007 &middot; +91 9324 117 007</strong><br />Daily Hours: <strong>8 AM &ndash; 8 PM IST</strong> &middot; <strong>08779-123-007</strong><br />Email: <strong>contact@prathamone.com</strong> &middot; <strong>support@prathamone.com</strong></span>
      </div>
      <div style="background:rgba(255,255,255,0.08);padding:10px 12px;border-radius:7px;">
        <strong style="color:#f6ba86;font-size:8pt;text-transform:uppercase;">Product Governance &amp; Author</strong><br />
        <span style="font-size:8.6pt;"><strong>Author &amp; System Architect:</strong> Jawahar R. Mallah<br /><strong>Founder &amp; Managing Director:</strong> Pushpa M<br /><strong>Organization:</strong> SmritiSys &amp; AITDL Networks<br /><strong>Portal:</strong> https://prathamone.com/</span>
      </div>
    </div>
  </div>
</section>

</body>
</html>
"""


def build_pdf(pdf_path: Path) -> None:
    """Renders brochure PDF using Playwright with running headers/footers and stamps metadata."""
    html_content = build_pdf_html()
    temp_pdf = pdf_path.with_suffix(".raw.pdf")
    mark_uri = _file_b64_uri(OFFICIAL_MARK_SVG, "image/svg+xml") if OFFICIAL_MARK_SVG.exists() else ""
    mark_img = f'<img src="{mark_uri}" style="height:12px;width:auto;vertical-align:-2px;margin-right:6px;" />' if mark_uri else ""

    header_html = f"""
    <div style="width:100%;font-family:'Segoe UI',sans-serif;font-size:7.5pt;color:#60627a;
                padding:0 14mm 4px 14mm;border-bottom:1px solid #e1e2ec;
                display:flex;justify-content:space-between;align-items:center;">
      <span style="display:flex;align-items:center;">{mark_img}<strong style="color:#1a1a50;">PrathamOne EduOS</strong>&nbsp;&middot; Coaching Institute Edition ({PRODUCT_VERSION})</span>
      <span style="color:#eb8b3a;font-weight:700;">Executive Architecture &amp; Product Brochure &middot; prathamone.com</span>
    </div>
    """

    footer_html = f"""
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
        page.set_content(html_content, wait_until="load")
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
            "title": f"PrathamOne EduOS {PRODUCT_VERSION} — Executive Product Brochure",
            "author": "Jawahar R. Mallah (System Architect) | Pushpa M (Founder & MD) — SmritiSys & AITDL Networks",
            "subject": "Campus-First Coaching Institute Operating System, 33 Modules, LAN Topology & TCO",
            "keywords": "PrathamOne EduOS, Coaching Institute ERP, Offline-First, SmritiBooks, CodeX, Jawahar R. Mallah, Pushpa M",
            "creator": "SmritiSys & AITDL Networks (https://prathamone.com/)",
        }
    )
    doc.save(str(pdf_path))
    doc.close()
    temp_pdf.unlink(missing_ok=True)


# =============================================================================
# POWERPOINT DECK HELPERS & BUILDER
# =============================================================================
def _rect(slide, x: float, y: float, w: float, h: float, fill: RGBColor, line: RGBColor | None = None, width_pt: float = 1.0):
    shape = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    shape.fill.solid()
    shape.fill.fore_color.rgb = fill
    if line is None:
        shape.line.fill.background()
    else:
        shape.line.color.rgb = line
        shape.line.width = Pt(width_pt)
    return shape


def _card(slide, x: float, y: float, w: float, h: float, fill: RGBColor = WHITE, border: RGBColor = BORDER, radius_pt: float = 1.0, accent: RGBColor | None = None):
    shape = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    shape.adjustments[0] = 0.03
    shape.fill.solid()
    shape.fill.fore_color.rgb = fill
    shape.line.color.rgb = border
    shape.line.width = Pt(radius_pt)
    if accent is not None:
        _rect(slide, x + 0.01, y + 0.14, 0.07, h - 0.28, accent)
    return shape


def _tb(slide, x: float, y: float, w: float, h: float, text: str, size: int = 12, color: RGBColor = INK, bold: bool = False, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = Inches(0.02)
    tf.margin_right = Inches(0.02)
    tf.margin_top = Inches(0.02)
    tf.margin_bottom = Inches(0.02)
    p = tf.paragraphs[0]
    p.text = text
    p.alignment = align
    p.font.name = FONT_BODY
    p.font.size = Pt(size)
    p.font.bold = bold
    p.font.color.rgb = color
    return box


def _rasterize_svg(svg_path: Path, png_path: Path, width_px: int = 2400) -> Path:
    """Renders a crisp transparent PNG fallback directly from the canonical SVG via Chromium."""
    svg_uri = _file_b64_uri(svg_path, "image/svg+xml")
    html = (
        '<html><body style="margin:0;padding:0;background:transparent;">'
        f'<img src="{svg_uri}" style="width:{width_px}px;height:auto;display:block;"/>'
        '</body></html>'
    )
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": width_px, "height": max(600, int(width_px * 0.4))}, device_scale_factor=1)
        page.set_content(html, wait_until="load")
        page.locator("img").screenshot(path=str(png_path), omit_background=True)
        browser.close()
    return png_path


def _add_svg_picture(slide, prs, svg_part: Part, fallback_png: Path, x: float, y: float, w: float):
    """Places the official vector SVG (via OOXML asvg:svgBlip) with an SVG-rendered PNG fallback."""
    pic = slide.shapes.add_picture(str(fallback_png), Inches(x), Inches(y), width=Inches(w))
    r_id = slide.part.relate_to(svg_part, RT.IMAGE)
    blip = pic._element.blipFill.blip
    ext_lst = blip.find("{http://schemas.openxmlformats.org/drawingml/2006/main}extLst")
    if ext_lst is None:
        ext_lst = parse_xml(f"<a:extLst {nsdecls('a')}/>")
        blip.append(ext_lst)
    ext = parse_xml(
        f'<a:ext {nsdecls("a", "r")} uri="{{96DAC541-7B7A-43D3-8B79-37D633B846F1}}">'
        f'<asvg:svgBlip xmlns:asvg="http://schemas.microsoft.com/office/drawing/2016/SVG/main" r:embed="{r_id}"/>'
        f'</a:ext>'
    )
    ext_lst.append(ext)
    return pic


def _chrome(slide, prs, category: str, title: str, subtitle: str, slide_num: int, total_slides: int, logo_w: float, svg_part: Part, fallback_png: Path):
    """Applies unified canvas background, top brand header strip, title block, and author footer."""
    _rect(slide, 0, 0, 13.333, 7.5, BG_LIGHT)

    # Top running header strip
    _rect(slide, 0, 0, 13.333, 0.42, NAVY)
    _rect(slide, 0, 0.42, 13.333, 0.04, ORANGE)
    _tb(
        slide,
        0.6,
        0.07,
        8.2,
        0.28,
        f"PRATHAMONE EduOS  ·  Coaching Institute Edition ({PRODUCT_VERSION})  ·  Campus-First Operating System",
        size=9,
        color=WHITE,
        bold=True,
        anchor=MSO_ANCHOR.MIDDLE,
    )
    _tb(
        slide,
        9.0,
        0.07,
        3.73,
        0.28,
        "prathamone.com  ·  +91 9323 023 007",
        size=9,
        color=RGBColor(246, 186, 134),
        bold=True,
        align=PP_ALIGN.RIGHT,
        anchor=MSO_ANCHOR.MIDDLE,
    )

    # Content title zone
    _tb(slide, 0.6, 0.62, 9.4, 0.28, category.upper(), size=10, color=ORANGE_DEEP, bold=True)
    _tb(slide, 0.6, 0.90, 9.4, 0.48, title, size=22, color=NAVY, bold=True)
    _tb(slide, 0.6, 1.38, 9.4, 0.42, subtitle, size=11, color=MUTED, bold=False)

    _add_svg_picture(slide, prs, svg_part, fallback_png, 13.333 - 0.6 - logo_w, 0.76, logo_w)

    # Footer separator & author metadata
    _rect(slide, 0.6, 6.95, 12.133, 0.015, BORDER)
    _tb(
        slide,
        0.6,
        7.01,
        10.9,
        0.32,
        "Author: Jawahar R. Mallah (System Architect)  ·  Leadership: Pushpa M (Founder & MD)  ·  SmritiSys & AITDL Networks  ·  +91 9323 023 007  ·  prathamone.com",
        size=8.2,
        color=MUTED,
        anchor=MSO_ANCHOR.MIDDLE,
    )
    _tb(slide, 11.6, 7.01, 1.133, 0.32, f"Slide {slide_num:02d} / {total_slides:02d}", size=8.8, color=NAVY, bold=True, align=PP_ALIGN.RIGHT, anchor=MSO_ANCHOR.MIDDLE)


def _feature_card(slide, x: float, y: float, w: float, h: float, tag: str, title: str, body: str, accent: RGBColor = ORANGE, bg: RGBColor = WHITE):
    _card(slide, x, y, w, h, fill=bg, border=BORDER, accent=accent)
    _tb(slide, x + 0.24, y + 0.16, w - 0.36, 0.25, tag.upper(), size=8.5, color=ORANGE_DEEP, bold=True)
    _tb(slide, x + 0.24, y + 0.40, w - 0.36, 0.36, title, size=13.5, color=NAVY, bold=True)
    _tb(slide, x + 0.24, y + 0.78, w - 0.36, h - 0.90, body, size=10.5, color=MUTED)


def build_pptx(pptx_path: Path) -> None:
    """Generates a 10-slide executive presentation with corporate headers, footers & author attribution."""
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    prs.core_properties.title = f"PrathamOne EduOS {PRODUCT_VERSION} — Executive Product Presentation"
    prs.core_properties.author = "Jawahar R. Mallah"
    prs.core_properties.subject = "Coaching Institute Edition — Campus-First OS, 33 Modules, LAN Architecture & TCO"
    prs.core_properties.comments = (
        "Author & System Architect: Jawahar R. Mallah | Founder & Managing Director: Pushpa M | "
        "Organization: SmritiSys & AITDL Networks | https://prathamone.com/"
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

    # -------------------------------------------------------------------------
    # SLIDE 1: COVER WITH HEADER, AUTHOR ATTRIBUTION PANEL & FOOTER
    # -------------------------------------------------------------------------
    s1 = prs.slides.add_slide(blank)
    _rect(s1, 0, 0, 13.333, 7.5, BG_LIGHT)
    _rect(s1, 0, 0, 13.333, 0.42, NAVY)
    _rect(s1, 0, 0.42, 13.333, 0.04, ORANGE)
    _tb(s1, 0.6, 0.07, 8.2, 0.28, f"PRATHAMONE EduOS  ·  OFFICIAL EXECUTIVE PRESENTATION ({PRODUCT_VERSION})", size=9, color=WHITE, bold=True, anchor=MSO_ANCHOR.MIDDLE)
    _tb(s1, 9.0, 0.07, 3.73, 0.28, "SmritiSys & AITDL Networks  ·  prathamone.com", size=9, color=RGBColor(246, 186, 134), bold=True, align=PP_ALIGN.RIGHT, anchor=MSO_ANCHOR.MIDDLE)

    _card(s1, 0.6, 0.72, 12.133, 6.02, fill=WHITE, border=ORANGE, radius_pt=1.5)
    _add_svg_picture(s1, prs, svg_part, fallback_png, 1.0, 1.12, 3.9)

    _tb(s1, 1.0, 2.15, 7.2, 0.30, f"COACHING INSTITUTE EDITION  ·  RELEASE {PRODUCT_VERSION}", size=10.5, color=ORANGE_DEEP, bold=True)
    _tb(s1, 1.0, 2.48, 7.3, 1.15, "The Campus-First Operating System for Coaching Institutes.", size=30, color=NAVY, bold=True)
    _tb(
        s1,
        1.0,
        3.68,
        7.1,
        1.05,
        "33 unified operational modules running 100% inside your own Windows campus PC over local Wi-Fi HTTPS — zero cloud lock-in, zero lead leakage, immutable SmritiBooks ledgers, and AES-256-GCM encrypted backups.",
        size=12.5,
        color=MUTED,
    )

    # Metrics strip on Slide 1
    stats = [("33", "Modules"), ("< 5 ms", "LAN Speed"), ("AES-256", ".edu v3 Vault"), ("₹1.5L+", "3-Yr Savings")]
    for idx, (val, lbl) in enumerate(stats):
        bx = 1.0 + idx * 1.75
        _card(s1, bx, 4.95, 1.60, 1.35, fill=BG_LIGHT, border=BORDER)
        _rect(s1, bx, 4.95, 1.60, 0.06, NAVY if idx % 2 == 0 else ORANGE)
        _tb(s1, bx + 0.1, 5.15, 1.40, 0.55, val, size=20, color=NAVY, bold=True, align=PP_ALIGN.CENTER)
        _tb(s1, bx + 0.1, 5.72, 1.40, 0.42, lbl, size=9.5, color=MUTED, bold=True, align=PP_ALIGN.CENTER)

    # Author & Leadership Attribution Panel on Right of Cover
    _card(s1, 8.55, 1.05, 3.80, 5.25, fill=NAVY, border=NAVY)
    _tb(s1, 8.85, 1.28, 3.20, 0.30, "AUTHOR & LEADERSHIP TEAM", size=9.5, color=RGBColor(246, 186, 134), bold=True)
    _rect(s1, 8.85, 1.64, 3.20, 0.015, RGBColor(70, 74, 132))

    _tb(s1, 8.85, 1.85, 3.20, 0.32, "Jawahar R. Mallah", size=14.5, color=WHITE, bold=True)
    _tb(s1, 8.85, 2.18, 3.20, 0.32, "System Architect & Principal Systems Engineer", size=9.5, color=RGBColor(246, 186, 134), bold=True)
    _tb(s1, 8.85, 2.50, 3.20, 0.85, "Architect of the 33-module offline engine, SSOT data framework, 52 Cython compiled modules & .edu v3 vault security.", size=9.2, color=RGBColor(215, 218, 238))

    _rect(s1, 8.85, 3.45, 3.20, 0.015, RGBColor(70, 74, 132))
    _tb(s1, 8.85, 3.65, 3.20, 0.32, "Pushpa M", size=14.5, color=WHITE, bold=True)
    _tb(s1, 8.85, 3.98, 3.20, 0.32, "Founder & Managing Director", size=9.5, color=RGBColor(246, 186, 134), bold=True)
    _tb(s1, 8.85, 4.30, 3.20, 0.80, "Founder of SmritiSys & AITDL Networks; oversees institutional data-sovereignty guarantees and customer delivery.", size=9.2, color=RGBColor(215, 218, 238))

    _rect(s1, 8.85, 5.20, 3.20, 0.015, RGBColor(70, 74, 132))
    _tb(s1, 8.85, 5.38, 3.20, 0.72, "Organization: SmritiSys & AITDL Networks\nDesk: +91 9323 023 007  (8 AM–8 PM IST)\nPortal: https://prathamone.com/", size=9.2, color=WHITE, bold=True)

    _rect(s1, 0.6, 6.95, 12.133, 0.015, BORDER)
    _tb(
        s1,
        0.6,
        7.01,
        10.9,
        0.32,
        "Author: Jawahar R. Mallah (System Architect)  ·  Leadership: Pushpa M (Founder & MD)  ·  SmritiSys & AITDL Networks  ·  +91 9323 023 007  ·  prathamone.com",
        size=8.2,
        color=MUTED,
        anchor=MSO_ANCHOR.MIDDLE,
    )
    _tb(s1, 11.6, 7.01, 1.133, 0.32, f"Slide 01 / {total:02d}", size=8.8, color=NAVY, bold=True, align=PP_ALIGN.RIGHT, anchor=MSO_ANCHOR.MIDDLE)

    # -------------------------------------------------------------------------
    # SLIDE 2: CAMPUS-FIRST VS CLOUD SAAS
    # -------------------------------------------------------------------------
    s2 = prs.slides.add_slide(blank)
    _chrome(s2, prs, "01 · Strategic Advantage", "Why Student Leads Stay Locked Inside Your Campus PC", "Replace vendor-hosted rent traps with physical data sovereignty.", 2, total, logo_w, svg_part, fallback_png)

    rows = [
        ("What Matters", "Typical Cloud / SaaS Software", "PrathamOne EduOS (Campus PC)"),
        ("Data Location", "Shared third-party cloud servers outside your campus.", "100% on your Windows PC SSD over local Wi-Fi / LAN."),
        ("Vendor Server Access", "Vendor admins & cloud databases can inspect your leads.", "Zero access. SmritiSys & AITDL Networks never store your data."),
        ("Lead Theft Risk", "Counsellors can easily export Excel sheets or copy numbers.", "CodeX numeric masking & View-First blocks prevent bulk export."),
        ("Fee & Cash Control", "Admin logins can edit or purge past fee logs.", "7-table permanent delete block & immutable receipt sequence."),
        ("Internet Outages", "Admissions, billing & attendance freeze if fiber drops.", "Zero downtime. Runs at <5ms speed even with internet off."),
        ("If You Stop Paying", "Account locks and multi-year data is held hostage.", "You own .edu v3 AES-256-GCM vaults forever on your drive."),
    ]
    tbl_shape = s2.shapes.add_table(len(rows), 3, Inches(0.6), Inches(1.90), Inches(12.133), Inches(4.75))
    tbl = tbl_shape.table
    tbl.columns[0].width = Inches(2.5)
    tbl.columns[1].width = Inches(4.6)
    tbl.columns[2].width = Inches(5.033)
    for r_idx, row in enumerate(rows):
        for c_idx, val in enumerate(row):
            cell = tbl.cell(r_idx, c_idx)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            cell.fill.solid()
            if r_idx == 0:
                cell.fill.fore_color.rgb = NAVY
                txt_color = WHITE
                is_bold = True
            elif c_idx == 2:
                cell.fill.fore_color.rgb = EMERALD_BG
                txt_color = RGBColor(20, 75, 58)
                is_bold = True
            else:
                cell.fill.fore_color.rgb = WHITE if r_idx % 2 == 1 else BG_LIGHT
                txt_color = NAVY if c_idx == 0 else MUTED
                is_bold = c_idx == 0
            p = cell.text_frame.paragraphs[0]
            p.text = val
            p.font.name = FONT_BODY
            p.font.size = Pt(11 if r_idx == 0 else 10.5)
            p.font.bold = is_bold
            p.font.color.rgb = txt_color

    # -------------------------------------------------------------------------
    # SLIDE 3: CAMPUS LAN ARCHITECTURE
    # -------------------------------------------------------------------------
    s3 = prs.slides.add_slide(blank)
    _chrome(s3, prs, "02 · Campus LAN Topology", "How 1 Windows PC Powers Your Entire Campus Over Wi-Fi", "Zero dedicated server racks or recurring cloud bills required.", 3, total, logo_w, svg_part, fallback_png)
    _feature_card(s3, 0.6, 1.95, 3.85, 3.25, "Node 01 · Host PC", "Director / Front-Desk Windows PC", "Signed installer deploys FastAPI engine + embedded PostgreSQL Data Vault in minutes.\n\n• 64-bit Windows 10/11\n• Intel Core i3/i5 or AMD Ryzen\n• 8–16 GB RAM · 10 GB SSD", NAVY)
    _feature_card(s3, 4.74, 1.95, 3.85, 3.25, "Node 02 · Local Wi-Fi", "Existing Campus Wi-Fi Router", "Traffic stays inside your institute router — zero external broadband required.\n\n• Sub-5ms desktop response time\n• Works 100% with fiber internet off\n• Trusted private local HTTPS CA", ORANGE)
    _feature_card(s3, 8.88, 1.95, 3.85, 3.25, "Node 03 · Unlimited Desks", "Counsellors, Cashiers & Faculty", "Every counter connects via Chrome or Edge at https://[Host-IP]:8000.\n\n• Windows, macOS, iPad & Android\n• Zero per-user seat surcharge\n• 1-click PWA install to taskbar", EMERALD)
    _card(s3, 0.6, 5.45, 12.133, 1.15, fill=AMBER_BG, border=ORANGE, radius_pt=1.2)
    _tb(s3, 0.85, 5.62, 11.6, 0.80, "Live Verification Challenge: During any 15-minute walkthrough, ask our engineer to turn off external internet / Wi-Fi ISP completely. Register enquiries, issue sequential receipts, mark QR attendance, and export encrypted .edu v3 backups offline.", size=11, color=NAVY, bold=True)

    # -------------------------------------------------------------------------
    # SLIDE 4: COMPLETE 33-MODULE PLATFORM
    # -------------------------------------------------------------------------
    s4 = prs.slides.add_slide(blank)
    _chrome(s4, prs, "03 · Complete System Scope", "33 Connected Workspaces Across One Canonical Record", "Zero duplicate masters (SSOT Rule 001): every department shares audited institute data.", 4, total, logo_w, svg_part, fallback_png)
    pillars = [
        ("01 · Admissions CRM", "9-Tab Enquiry & KYC", "Lead follow-ups, demo scheduling, 4-step student enrolment wizard, photo/KYC repository & instant ID card printing.", NAVY),
        ("02 · Academics & Library", "Courses & Digital Library", "Canonical boards, batches, operational timetable slots (06:00–22:00), syllabus trackers & offline Digital Library packs.", ORANGE),
        ("03 · Classroom & QR", "EduBoard & Attendance", "Digital teaching canvas, homework tracking, classroom lecture media & high-speed QR/kiosk student & staff attendance.", EMERALD),
        ("04 · Examinations", "Tests & Percentile Ranks", "Offline exam scheduling, negative marking rules (+4 / −1), batch rank analytics & multi-subject report cards.", NAVY),
        ("05 · SmritiBooks Finance", "Fees, Payroll & Budgets", "Term/installment fee matrices, sequential receipts, maker-checker concessions, teacher payouts & petty cash ledgers.", ORANGE),
        ("06 · Security & Vault", "CodeX & 8-Layer Audits", "CodeX numeric privacy masking, View-First locks, PA001-DEMO training lab & AES-256-GCM .edu v3 vaults.", EMERALD),
    ]
    for i, (tag, head, desc, acc) in enumerate(pillars):
        col = i % 3
        row = i // 3
        _feature_card(s4, 0.6 + col * 4.14, 1.95 + row * 2.40, 3.85, 2.15, tag, head, desc, acc)

    # -------------------------------------------------------------------------
    # SLIDE 5: FINANCIAL GOVERNANCE & CODEX PRIVACY
    # -------------------------------------------------------------------------
    s5 = prs.slides.add_slide(blank)
    _chrome(s5, prs, "04 · Governance & Anti-Fraud", "View-First Safety, CodeX Masking & Immutable Receipts", "Engineered specifically to prevent accidental edits, cash fraud, and staff lead poaching.", 5, total, logo_w, svg_part, fallback_png)
    _feature_card(s5, 0.6, 1.95, 5.85, 2.25, "Rule 010 · Global Governance", "View-First Default & Auto-Reset", "Every screen opens locked in read-only View Mode. Authorized changes require enabling scoped Edit Mode, which automatically resets on navigation or logout.", NAVY)
    _feature_card(s5, 0.6, 4.40, 5.85, 2.25, "SmritiBooks Integrity", "7-Table Delete Blocks & Denomination Closing", "Posted receipts, invoices, concessions, and teacher payroll payouts cannot be silently wiped. Cashiers reconcile daily drawers with exact currency note counts.", EMERALD)
    _card(s5, 6.75, 1.95, 5.98, 4.70, fill=WHITE, border=BORDER)
    _tb(s5, 7.0, 2.12, 5.5, 0.30, "CODEX PRIVACY & PIN-PROTECTED REVEAL", size=9.5, color=ORANGE_DEEP, bold=True)
    if CODEX_IMG_PATH.exists():
        s5.shapes.add_picture(str(CODEX_IMG_PATH), Inches(7.0), Inches(2.50), width=Inches(5.48))
    _tb(s5, 7.0, 5.90, 5.48, 0.65, "Counsellors process follow-ups and collections smoothly without copying parent phone numbers or bulk-exporting institute financial totals.", size=10, color=MUTED)

    # -------------------------------------------------------------------------
    # SLIDE 6: ENCRYPTED VAULT & AUTHENTICODE SECURITY
    # -------------------------------------------------------------------------
    s6 = prs.slides.add_slide(blank)
    _chrome(s6, prs, "05 · Trust & Binary Integrity", "Triple-Key AES-256-GCM Vaults & Authenticode Security", "Cryptographically verifiable desktop binaries and hardware-independent portable backups.", 6, total, logo_w, svg_part, fallback_png)
    _feature_card(s6, 0.6, 1.95, 3.85, 3.10, "Cryptographic Vaults", "Triple-Key .edu v3 Backups", "Backups encrypt student, academic, and ledger data using AES-256-GCM before hitting your drive or USB stick — keeping portable recovery keys strictly in your hands.", NAVY)
    _feature_card(s6, 4.74, 1.95, 3.85, 3.10, "Binary Protection", "52 Cython .pyd & Signed EXE", "All 4 executables are Authenticode-signed by PrathamOne Solutions with an embedded SHA-256 runtime manifest and automated Windows Defender verification.", ORANGE)
    _feature_card(s6, 8.88, 1.95, 3.85, 3.10, "Rule 013 Upgrades", "Non-Destructive In-Place Evolution", "Upgrading over an existing installation takes a pre-upgrade pg_dump snapshot automatically, preserves {app}\\data & .env, and runs Alembic schema migrations.", EMERALD)
    _card(s6, 0.6, 5.30, 12.133, 1.30, fill=NAVY_SOFT, border=NAVY, radius_pt=1.0)
    _tb(s6, 0.85, 5.48, 11.6, 0.95, "DPDP Act 2023 Compliance Advantage: Because student PII never leaves your physical campus network for third-party analytics clouds, coaching institutes eliminate cross-border and multi-tenant data-breach exposure by design.", size=11, color=NAVY, bold=True)

    # -------------------------------------------------------------------------
    # SLIDE 7: EXCEL 1-CLICK MIGRATION
    # -------------------------------------------------------------------------
    s7 = prs.slides.add_slide(blank)
    _chrome(s7, prs, "06 · Zero Manual Re-Entry", "Switching from Excel or Cloud CRM? Migrate in 15 Minutes.", "Bring your historical student rosters, batches, and fee balances with one click.", 7, total, logo_w, svg_part, fallback_png)
    _feature_card(s7, 0.6, 2.00, 3.85, 3.20, "Step 01 · Format Agnostic", "Upload .XLSX or CSV Files", "Drag in existing student registers exported from Excel, Google Sheets, or legacy cloud CRM tools — no rigid manual re-formatting needed.", NAVY)
    _feature_card(s7, 4.74, 2.00, 3.85, 3.20, "Step 02 · Smart Parser", "Auto-Header Match & Cleanse", "Automatically maps columns, validates 10-digit Indian mobile numbers, detects duplicate admissions, and links canonical batches.", ORANGE)
    _feature_card(s7, 8.88, 2.00, 3.85, 3.20, "Step 03 · Instant Go-Live", "1-Click Ledgers & Profiles", "Populates student KYC profiles, pending fee installments, and batch rosters immediately — backed by pre-commit dry-run validation.", EMERALD)
    _card(s7, 0.6, 5.48, 12.133, 1.10, fill=EMERALD_BG, border=EMERALD)
    _tb(s7, 0.85, 5.66, 11.6, 0.72, "Complimentary Guided Migration Included: Our engineering desk supplies clean Excel migration templates and personally validates your initial campus roster upload at zero onboarding charge.", size=11, color=RGBColor(20, 75, 58), bold=True)

    # -------------------------------------------------------------------------
    # SLIDE 8: COACHING SEGMENTS
    # -------------------------------------------------------------------------
    s8 = prs.slides.add_slide(blank)
    _chrome(s8, prs, "07 · Domain Fit", "Tailored for Every Indian Coaching Institute Format", "Flexible academic, assessment, and faculty billing workflows out of the box.", 8, total, logo_w, svg_part, fallback_png)
    _feature_card(s8, 0.6, 2.00, 3.85, 4.45, "Foundation & Boards", "CBSE, ICSE & State Boards (Class 8–12)", "• Term-wise & monthly fee installments\n• Chapter & syllabus completion tracking\n• Weekly chapter test series & grades\n• Automated parent absent summaries\n• Branded printable student report cards", NAVY)
    _feature_card(s8, 4.74, 2.00, 3.85, 4.45, "Competitive Entrance", "NEET, JEE & CET Test-Prep Academies", "• Negative marking engine (+4 / −1)\n• Batch & campus percentile rankings\n• Rank-based dynamic batch reshuffling\n• Merit & scholarship concession rules\n• Offline Digital Library question packs", ORANGE)
    _feature_card(s8, 8.88, 2.00, 3.85, 4.45, "Commerce & Skills", "Commerce, CA Foundation & Institutes", "• Per-lecture & hourly teacher payroll\n• Fixed-retainer visiting faculty tracking\n• Installment due & overdue follow-up desk\n• Maker-checker waiver audit logs\n• Daily cash drawer closing summaries", EMERALD)

    # -------------------------------------------------------------------------
    # SLIDE 9: PRICING & 3-YEAR TCO SAVINGS
    # -------------------------------------------------------------------------
    s9 = prs.slides.add_slide(blank)
    _chrome(s9, prs, "08 · Transparent Pricing & TCO", "Save ₹1.5L–₹2.4L Over 3 Years vs Per-Student Cloud SaaS", "Predictable campus licensing with unlimited staff logins over your local Wi-Fi.", 9, total, logo_w, svg_part, fallback_png)

    tiers = [
        ("Starter Campus", "₹14,999 / yr · ₹39,999 perp.", "Up to 250 active students (or ₹9,999 Core ≤150) · Unlimited LAN staff · All 33 modules · .edu v3 backups · Daily 8 AM–8 PM IST support.", NAVY, WHITE),
        ("Professional Institute ★", "₹24,999 / yr · ₹69,999 perp.", "Unlimited students & staff · 3-Yr Price Lock · CodeX Masking · Teacher Payroll & Maker-Checker · Free Excel migration.", ORANGE, AMBER_BG),
        ("Enterprise Multi-Branch", "₹74,999 / 5-Br · ₹19,999/Br", "Multiple campus hosts · HMAC-SHA256 Zero-PII Director Hub sync · Custom stationery · 4-hr priority SLA.", EMERALD, WHITE),
    ]
    for i, (tname, tprice, tdesc, tacc, tbg) in enumerate(tiers):
        _card(s9, 0.6 + i * 4.14, 1.95, 3.85, 2.15, fill=tbg, border=tacc, radius_pt=1.5 if i == 1 else 1.0)
        _tb(s9, 0.82 + i * 4.14, 2.10, 3.4, 0.28, tname.upper(), size=9.5, color=ORANGE_DEEP if i == 1 else NAVY, bold=True)
        _tb(s9, 0.82 + i * 4.14, 2.40, 3.4, 0.42, tprice, size=18, color=NAVY, bold=True)
        _tb(s9, 0.82 + i * 4.14, 2.88, 3.4, 1.05, tdesc, size=9.5, color=MUTED)

    tco_rows = [
        ("TCO Comparison (300–500 Students)", "Typical Per-Student Cloud SaaS", "PrathamOne EduOS (Professional)"),
        ("Annual Software Fee", "₹75,000 – ₹1,10,000 / year", "₹24,999 / year (Unlimited Students)"),
        ("Additional Staff / Counsellor Logins", "₹5,000 – ₹10,000 per seat / year", "₹0 (Unlimited Wi-Fi Desks Included)"),
        ("3-Year Total Cost of Ownership", "₹2,35,000 – ₹3,55,000+", "₹74,997  (Save ₹1.6L–₹2.8L)"),
    ]
    tco_tbl = s9.shapes.add_table(len(tco_rows), 3, Inches(0.6), Inches(4.32), Inches(12.133), Inches(2.35)).table
    tco_tbl.columns[0].width = Inches(3.8)
    tco_tbl.columns[1].width = Inches(4.1)
    tco_tbl.columns[2].width = Inches(4.233)
    for r_idx, row in enumerate(tco_rows):
        for c_idx, val in enumerate(row):
            cell = tco_tbl.cell(r_idx, c_idx)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            cell.fill.solid()
            cell.fill.fore_color.rgb = NAVY if r_idx == 0 else (EMERALD_BG if c_idx == 2 else WHITE)
            p = cell.text_frame.paragraphs[0]
            p.text = val
            p.font.name = FONT_BODY
            p.font.size = Pt(10.5)
            p.font.bold = r_idx == 0 or c_idx == 2 or r_idx == 3
            p.font.color.rgb = WHITE if r_idx == 0 else (RGBColor(20, 75, 58) if c_idx == 2 else INK)

    # -------------------------------------------------------------------------
    # SLIDE 10: ONBOARDING & DIRECT ENGINEERING SUPPORT
    # -------------------------------------------------------------------------
    s10 = prs.slides.add_slide(blank)
    _chrome(s10, prs, "09 · Get Started Today", "Go Live in 48 Hours & Evaluate Risk-Free Offline", "Includes 30-day offline evaluation trial and isolated PA001-DEMO Training Sandbox.", 10, total, logo_w, svg_part, fallback_png)
    _feature_card(s10, 0.6, 1.95, 3.85, 2.35, "Day 1 · Setup & Import", "Install Signed EXE & Migrate", f"Run PrathamOne_EduOS_Setup_{PRODUCT_VERSION}.exe, configure Academic Year & Batches, and import Excel rosters in 1 click.", NAVY)
    _feature_card(s10, 4.74, 1.95, 3.85, 2.35, "Day 2 · Campus LAN", "Wi-Fi HTTPS & Staff Counters", "Run Install-PrathamOne-SSL.bat on staff laptops, connect reception/cashier PCs, and link QR kiosks.", ORANGE)
    _feature_card(s10, 8.88, 1.95, 3.85, 2.35, "Day 3 · Train & Backup", "PA001-DEMO Lab & .edu v3", "Train staff safely in Training Sandbox mode before live fee collection and schedule encrypted vault backups.", EMERALD)

    _card(s10, 0.6, 4.55, 12.133, 2.15, fill=NAVY, border=ORANGE, radius_pt=1.5)
    _tb(s10, 0.95, 4.75, 7.2, 0.30, "BOOK A LIVE WI-FI-OFF DEMONSTRATION", size=9.5, color=RGBColor(246, 186, 134), bold=True)
    _tb(s10, 0.95, 5.05, 7.2, 0.48, "Speak Directly With Our Engineering & Product Desk", size=19, color=WHITE, bold=True)
    _tb(s10, 0.95, 5.60, 7.2, 0.90, "Phone / WhatsApp: +91 9323 023 007  ·  +91 9324 117 007  ·  08779-123-007\nEmail: contact@prathamone.com  ·  support@prathamone.com (Daily 8 AM – 8 PM IST)\nPortal & Verified Releases: https://prathamone.com/downloads/", size=10.5, color=RGBColor(225, 228, 244))

    _card(s10, 8.45, 4.78, 3.95, 1.70, fill=RGBColor(35, 38, 102), border=RGBColor(95, 102, 168))
    _tb(s10, 8.65, 4.92, 3.55, 1.45, f"CREATED & AUTHORED BY\nSystem Architect: Jawahar R. Mallah\nFounder & MD: Pushpa M\nSmritiSys & AITDL Networks\nRelease: Coaching Institute Edition {PRODUCT_VERSION}", size=10, color=WHITE, bold=True)

    prs.save(str(pptx_path))
    fallback_png.unlink(missing_ok=True)


def main() -> None:
    COMMERCIAL_DIR.mkdir(parents=True, exist_ok=True)
    WEBONE_BROCHURES_DIR.mkdir(parents=True, exist_ok=True)

    pdf_out = COMMERCIAL_DIR / PDF_FILENAME
    pptx_out = COMMERCIAL_DIR / PPTX_FILENAME

    build_pdf(pdf_out)
    build_pptx(pptx_out)

    shutil.copy2(pdf_out, WEBONE_BROCHURES_DIR / PDF_FILENAME.replace("_", "-"))
    shutil.copy2(pptx_out, WEBONE_BROCHURES_DIR / PPTX_FILENAME.replace("_", "-"))

    print(f"PDF generated : {pdf_out} ({pdf_out.stat().st_size} bytes)")
    print(f"PPTX generated: {pptx_out} ({pptx_out.stat().st_size} bytes)")
    print(f"Web copies    : {WEBONE_BROCHURES_DIR}")


if __name__ == "__main__":
    main()
