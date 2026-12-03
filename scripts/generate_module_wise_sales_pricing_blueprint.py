#!/usr/bin/env python3
# /**
#  * @file        generate_module_wise_sales_pricing_blueprint.py
#  * @project     PrathamOne Academy Coaching Institute Management System
#  * @module      scripts
#  *
#  * @author      Jawahar R. Mallah
#  * @organization Smritisys & AITDL Networks
#  * @client      Prashant Academy Coaching Institute
#  * @copyright   Copyright (c) 2026 PrathamOne EduOS
#  * @license     Proprietary
#  *
#  * @version     1.202.0
#  * @created     2026-12-03
#  * @updated     2026-12-03
#  *
#  * @description Generates PrathamOne EduOS Module-Wise Coaching Institute Sales & Pricing Blueprint (PDF + PPTX).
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
ROOT_DIR = SCRIPT_DIR.parent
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
    WHITE,
    _add_svg_picture,
    _card,
    _feature_card,
    _file_b64_uri,
    _rasterize_svg,
    _rect,
    _tb,
)

BLUEPRINT_VERSION = "v1.202.0"
PDF_NAME = f"PrathamOne_EduOS_Module_Wise_Sales_Pricing_Blueprint_{BLUEPRINT_VERSION}.pdf"
PPTX_NAME = f"PrathamOne_EduOS_Module_Wise_Sales_Pricing_Blueprint_{BLUEPRINT_VERSION}.pptx"


def _chrome_bp(
    slide,
    prs,
    category: str,
    title: str,
    subtitle: str,
    slide_num: int,
    total_slides: int,
    logo_w: float,
    svg_part: Part,
    fallback_png: Path,
) -> None:
    """Apply consistent v1.202.0 widescreen header, title, SVG brand logo, and author footer."""
    _rect(slide, 0, 0, 13.333, 7.5, BG_LIGHT)

    _rect(slide, 0, 0, 13.333, 0.42, NAVY)
    _rect(slide, 0, 0.42, 13.333, 0.04, ORANGE)
    _tb(
        slide,
        0.6,
        0.07,
        8.2,
        0.28,
        f"PRATHAMONE EduOS  ·  Module-Wise Sales & Pricing Blueprint ({BLUEPRINT_VERSION})  ·  Campus-First ERP",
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

    _tb(slide, 0.6, 0.60, 9.4, 0.26, category.upper(), size=10, color=ORANGE_DEEP, bold=True)
    _tb(slide, 0.6, 0.86, 9.4, 0.46, title, size=21, color=NAVY, bold=True)
    _tb(slide, 0.6, 1.33, 9.4, 0.38, subtitle, size=10.5, color=MUTED, bold=False)

    _add_svg_picture(slide, prs, svg_part, fallback_png, 13.333 - 0.6 - logo_w, 0.72, logo_w)

    _rect(slide, 0.6, 6.95, 12.133, 0.015, BORDER)
    _tb(
        slide,
        0.6,
        7.01,
        10.9,
        0.32,
        "Author: Jawahar R. Mallah (System Architect)  ·  Leadership: Pushpa M (MD)  ·  SmritiSys & AITDL Networks  ·  prathamone.com",
        size=8.2,
        color=MUTED,
        anchor=MSO_ANCHOR.MIDDLE,
    )
    _tb(
        slide,
        11.6,
        7.01,
        1.133,
        0.32,
        f"Slide {slide_num:02d} / {total_slides:02d}",
        size=8.8,
        color=NAVY,
        bold=True,
        align=PP_ALIGN.RIGHT,
        anchor=MSO_ANCHOR.MIDDLE,
    )


def _style_table(tbl, col_widths: list[float], rows: list[list[str]], highlight_row: int | None = None, font_size: float = 9.5) -> None:
    """Format a python-pptx table with navy headers, striped rows, and crisp cell padding."""
    for idx, width in enumerate(col_widths):
        tbl.columns[idx].width = Inches(width)
    for r_idx, row in enumerate(rows):
        for c_idx, val in enumerate(row):
            cell = tbl.cell(r_idx, c_idx)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            cell.margin_left = Inches(0.08)
            cell.margin_right = Inches(0.08)
            cell.margin_top = Inches(0.05)
            cell.margin_bottom = Inches(0.05)
            cell.fill.solid()
            if r_idx == 0:
                cell.fill.fore_color.rgb = NAVY
            elif highlight_row is not None and r_idx == highlight_row:
                cell.fill.fore_color.rgb = EMERALD_BG
            elif r_idx % 2 == 1:
                cell.fill.fore_color.rgb = WHITE
            else:
                cell.fill.fore_color.rgb = BG_LIGHT
            p = cell.text_frame.paragraphs[0]
            p.text = val
            p.font.name = FONT_BODY
            p.font.size = Pt(font_size if r_idx > 0 else font_size + 0.3)
            p.font.bold = (r_idx == 0) or (c_idx == 0) or (highlight_row is not None and r_idx == highlight_row and c_idx == len(row) - 1)
            if r_idx == 0:
                p.font.color.rgb = WHITE
            elif highlight_row is not None and r_idx == highlight_row:
                p.font.color.rgb = EMERALD if c_idx == len(row) - 1 else NAVY
            else:
                p.font.color.rgb = NAVY if c_idx == 0 else INK


def build_blueprint_pdf_html() -> str:
    """Build the 6-page A4 Sales & Module-Wise Pricing Blueprint HTML for Chromium PDF export."""
    logo_uri = _file_b64_uri(OFFICIAL_LOGO_SVG, "image/svg+xml")

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<title>PrathamOne EduOS {BLUEPRINT_VERSION} &mdash; Module-Wise Coaching Sales &amp; Pricing Blueprint</title>
<style>
  @page {{
    size: A4 portrait;
    margin: 19mm 13mm 18mm 13mm;
  }}
  * {{ box-sizing: border-box; }}
  body {{
    font-family: "Segoe UI", -apple-system, BlinkMacSystemFont, sans-serif;
    color: #20223b;
    background: #ffffff;
    margin: 0;
    padding: 0;
    font-size: 8.6pt;
    line-height: 1.38;
    -webkit-print-color-adjust: exact;
    print-color-adjust: exact;
  }}
  .page {{ page-break-after: always; break-after: page; }}
  .page:last-child {{ page-break-after: auto; break-after: auto; }}
  .eyebrow {{
    margin: 0 0 3px;
    color: #b45309;
    font-size: 7.5pt;
    font-weight: 800;
    letter-spacing: 0.11em;
    text-transform: uppercase;
  }}
  h1 {{ margin: 0 0 6px; color: #1a1a50; font-size: 18.5pt; line-height: 1.14; letter-spacing: -0.02em; }}
  h2 {{
    margin: 6px 0 5px;
    color: #1a1a50;
    font-size: 12pt;
    line-height: 1.2;
    border-left: 4px solid #eb8b3a;
    padding-left: 8px;
  }}
  h3 {{ margin: 0 0 3px; color: #1a1a50; font-size: 9.4pt; }}
  p {{ margin: 0 0 5px; color: #343652; }}
  .muted {{ color: #60627a; }}
  .hero {{
    background: linear-gradient(135deg, #1a1a50 0%, #101039 100%);
    color: #ffffff;
    border-radius: 10px;
    padding: 14px 18px;
    margin-bottom: 9px;
    border-bottom: 4px solid #eb8b3a;
  }}
  .hero h1 {{ color: #ffffff; }}
  .hero p {{ color: #d8daee; font-size: 8.8pt; margin-bottom: 6px; }}
  .logo-pill {{
    display: inline-block;
    background: #ffffff;
    padding: 5px 10px;
    border-radius: 7px;
    margin-bottom: 8px;
  }}
  .logo-pill img {{ height: 24px; width: auto; display: block; }}
  .pill-row {{ display: flex; flex-wrap: wrap; gap: 5px; margin-top: 5px; }}
  .pill {{
    padding: 3px 8px;
    border-radius: 999px;
    font-size: 7.2pt;
    font-weight: 700;
    background: rgba(255,255,255,0.12);
    color: #ffffff;
    border: 1px solid rgba(255,255,255,0.24);
  }}
  .pill.accent {{ background: #eb8b3a; border-color: #eb8b3a; }}
  .stat-row {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 7px; margin: 8px 0; }}
  .stat-box {{
    background: #f8f8fc;
    border: 1px solid #e1e2ec;
    border-top: 3px solid #1a1a50;
    border-radius: 7px;
    padding: 6px;
    text-align: center;
  }}
  .stat-num {{ display: block; font-size: 12.8pt; font-weight: 800; color: #1a1a50; }}
  .stat-label {{ display: block; font-size: 6.9pt; color: #60627a; font-weight: 600; margin-top: 1px; }}
  .grid-2 {{ display: grid; grid-template-columns: 1fr 1fr; gap: 8px; margin-bottom: 7px; }}
  .grid-3 {{ display: grid; grid-template-columns: repeat(3, 1fr); gap: 8px; margin-bottom: 7px; }}
  .card {{
    background: #f8f8fc;
    border: 1px solid #e1e2ec;
    border-radius: 7px;
    padding: 7px 10px;
  }}
  .card.white {{ background: #ffffff; }}
  .card.navy-left {{ border-left: 3.5px solid #1a1a50; }}
  .card.accent-left {{ border-left: 3.5px solid #eb8b3a; }}
  .card.green-left {{ border-left: 3.5px solid #32896e; background: #f3fbf8; }}
  .card-tag {{
    font-size: 6.8pt;
    font-weight: 800;
    color: #eb8b3a;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    margin-bottom: 2px;
  }}
  .price-big {{ font-size: 15pt; font-weight: 800; color: #1a1a50; margin: 3px 0; }}
  .price-sub {{ font-size: 7.6pt; color: #60627a; margin-bottom: 5px; }}
  table {{ width: 100%; border-collapse: collapse; margin: 4px 0 8px; font-size: 7.6pt; }}
  th {{ background: #1a1a50; color: #ffffff; text-align: left; padding: 4.5px 6px; font-weight: 700; }}
  td {{ padding: 4.2px 6px; border-bottom: 1px solid #e1e2ec; vertical-align: top; }}
  tr:nth-child(even) td {{ background: #fafafe; }}
  .row-win td {{ background: #effaf5 !important; font-weight: 700; color: #114b3c; }}
  .badge {{
    display: inline-block;
    padding: 1.5px 6px;
    border-radius: 999px;
    font-size: 6.7pt;
    font-weight: 700;
    background: #eef0fa;
    color: #1a1a50;
  }}
  .badge.orange {{ background: #fff0e2; color: #b45309; }}
  .badge.green {{ background: #dff5ec; color: #115e46; }}
  .callout {{
    background: #fff7ed;
    border: 1px solid #f7c99d;
    border-left: 4px solid #eb8b3a;
    border-radius: 7px;
    padding: 7px 10px;
    font-size: 7.8pt;
    margin: 5px 0;
  }}
  .callout-navy {{
    background: #eef0fa;
    border: 1px solid #cbd0eb;
    border-left: 4px solid #1a1a50;
    border-radius: 7px;
    padding: 8px 11px;
    font-size: 8.2pt;
    margin: 7px 0;
  }}
  ul.compact {{ margin: 3px 0 0; padding-left: 14px; }}
  ul.compact li {{ margin-bottom: 2.5px; font-size: 7.9pt; }}
  code {{
    background: #eef0f7;
    color: #1a1a50;
    padding: 1px 4px;
    border-radius: 4px;
    font-size: 7.4pt;
    font-family: Consolas, monospace;
  }}
</style>
</head>
<body>

<!-- PAGE 1: COMMERCIAL STRATEGY & HYBRID PACKAGING -->
<section class="page">
  <div class="hero">
    <div class="logo-pill"><img src="{logo_uri}" alt="PrathamOne EduOS" /></div>
    <p class="eyebrow" style="color:#f6ba86;">Commercial Sales &amp; Packaging Playbook &middot; {BLUEPRINT_VERSION}</p>
    <h1>Module-Wise Sales &amp; Pricing Blueprint for Coaching Institutes</h1>
    <p>How sales teams and channel partners land cost-conscious coaching institutes fast with <strong>modular entry packs (starting &#8377;9,999/yr)</strong>, expand via OTA module unlocks without reinstalling software, and naturally convert <strong>3+ pack buyers into the &#8377;24,999/yr Unlimited Professional Suite</strong>.</p>
    <div class="pill-row">
      <span class="pill accent">Entry Base: &#8377;9,999/yr</span>
      <span class="pill">5 Modular Value Packs (&#8377;3,999&ndash;&#8377;5,999)</span>
      <span class="pill">Pro Suite Bundle: &#8377;24,999/yr (Save 34%)</span>
      <span class="pill">Built-In module.* Cryptographic Gate</span>
    </div>
  </div>

  <div class="stat-row">
    <div class="stat-box"><span class="stat-num">33 Modules</span><span class="stat-label">Mapped into Base + 5 Add-On Packs</span></div>
    <div class="stat-box"><span class="stat-num">&#8377;9,999 / yr</span><span class="stat-label">Lowest Friction Campus Core Entry</span></div>
    <div class="stat-box"><span class="stat-num">34% Savings</span><span class="stat-label">Bundled Pro (&#8377;24,999 vs &#8377;37,993)</span></div>
    <div class="stat-box"><span class="stat-num">35%&ndash;50%</span><span class="stat-label">Channel Partner Payout on Packs &amp; Suites</span></div>
  </div>

  <h2>1. Why Sell Module-Wise Instead of One Price Fits All?</h2>
  <div class="grid-3">
    <div class="card white accent-left">
      <div class="card-tag">Pain-First Land</div>
      <h3>Eliminate Buyer Paralysis</h3>
      <p style="font-size:7.9pt;">Small tuitions (80&ndash;200 students) only ask for <strong>Fee Receipts + Pending Tracking</strong> or <strong>Admissions Follow-up</strong>. Pitching 33 screens upfront creates "too complex" objections. Selling 1 priority pack closes in 48 hours.</p>
    </div>
    <div class="card white navy-left">
      <div class="card-tag">Price Anchoring</div>
      <h3>Make &#8377;24,999 Feel Cheap</h3>
      <p style="font-size:7.9pt;">When unbundled Core + 5 Packs + BI total <strong>&#8377;37,993/yr</strong>, showing the full <strong>Professional Institute Suite at &#8377;24,999/yr</strong> creates an unmistakable <strong>&#8377;12,994/yr savings anchor</strong>.</p>
    </div>
    <div class="card white green-left">
      <div class="card-tag">OTA Expand Revenue</div>
      <h3>Instant License Key Upsell</h3>
      <p style="font-size:7.9pt;">All 33 modules ship inside one signed desktop binary (<code>v1.202.0</code>). Upselling Teacher Payroll or EduBoard requires <strong>zero site visit or reinstall</strong>&mdash;just refresh the signed Ed25519 key.</p>
    </div>
  </div>

  <h2>2. Flagship Published Editions (prathamone.com/pricing Anchor)</h2>
  <table>
    <thead>
      <tr>
        <th style="width:20%;">Edition</th>
        <th style="width:17%;">Annual / Perpetual (Excl. 18% GST)</th>
        <th style="width:18%;">Capacity &amp; Topology</th>
        <th style="width:27%;">Included Module Scope</th>
        <th style="width:18%;">Best Buyer Fit</th>
      </tr>
    </thead>
    <tbody>
      <tr>
        <td><strong>Campus Core Base</strong><br /><span class="badge">Modular Entry SKU</span></td>
        <td><strong>&#8377;9,999 / yr</strong><br />&#8377;19,999 Perpetual</td>
        <td>Up to 150 active students &middot; 1 PC</td>
        <td>Dashboard, Student Master, Academic Structure, Staff/RBAC, Settings, Vault Backups, Training Lab</td>
        <td>Solo tutors &amp; micro coaching rooms migrating off registers</td>
      </tr>
      <tr>
        <td><strong>Starter Campus</strong><br /><span class="badge orange">Website Entry Tier</span></td>
        <td><strong>&#8377;14,999 / yr</strong><br />&#8377;29,999 Perpetual</td>
        <td>Up to 250 active students &middot; 1 PC</td>
        <td>Campus Core + Pack 1 (9-Tab CRM &amp; Forms) + Pack 2 (Fee Ledger &amp; Receipts) + Daily Attendance</td>
        <td>Single-branch local tuitions fixing fee leakage &amp; enquiries</td>
      </tr>
      <tr class="row-win">
        <td><strong>Professional Institute</strong><br /><span class="badge green">Most Popular &middot; Save 34%</span></td>
        <td><strong>&#8377;24,999 / yr</strong><br />&#8377;49,999 Perpetual</td>
        <td>Unlimited students &middot; Multi-device Campus LAN/Wi-Fi</td>
        <td><strong>Complete 33-Module OS:</strong> Base + All 5 Value Packs (CRM, Fees, Attendance, Exams, Payroll, EduBoard, Student Portal)</td>
        <td>Established JEE/NEET/UPSC &amp; Board coaching (150&ndash;2,500+ students)</td>
      </tr>
      <tr>
        <td><strong>Enterprise Network</strong><br /><span class="badge">Multi-Branch</span></td>
        <td><strong>Custom Quote</strong><br />(&#8377;75,000+/yr base + per-branch)</td>
        <td>Multi-branch rollup &middot; Unlimited LAN + Off-campus sync</td>
        <td>All 33 modules + Custom Receipt/ID Templates + Off-Campus Encrypted Vault Replication + Biometric Guidance + 4-hr SLA</td>
        <td>Franchise brands, school-integrated chains &amp; mega hubs</td>
      </tr>
    </tbody>
  </table>

  <div class="callout">
    <strong>Mandatory Trial &amp; Data Protection Rule:</strong> Every installer starts with a hardware-anchored <strong>30-Day Full Evaluation</strong> (<code>max_students=100</code>, <code>max_staff=25</code>, <code>seats=10</code>). If unrenewed after expiry, PrathamOne transitions to read-only <em>Evaluation Mode</em> (read/reports/backups stay open; billing/payroll writes pause)&mdash;<strong>coaching institutes never lose access to historical student records or fee receipts.</strong>
  </div>
</section>

<!-- PAGE 2: MODULAR PACKS & A-LA-CARTE PRICING MATRIX -->
<section class="page">
  <p class="eyebrow">Page 2 &middot; Unbundled SKU Rate Card (Excl. 18% GST)</p>
  <h2>3. À-La-Carte Module Pack Pricing (Land &amp; Expand Menu)</h2>
  <p>Reps first anchor <strong>Campus Core OS (&#8377;9,999/yr)</strong> as the mandatory data &amp; security foundation (Rule 010 View-First + DPAPI Sealed DB Vault), then stack only the modules solving the director&rsquo;s immediate operational bleeding.</p>

  <table>
    <thead>
      <tr>
        <th style="width:21%;">SKU / Module Pack</th>
        <th style="width:15%;">Annual / Perpetual</th>
        <th style="width:26%;">Included Modules (User-Facing)</th>
        <th style="width:20%;">Primary Director Pain Solved</th>
        <th style="width:18%;">Backend Key(s)</th>
      </tr>
    </thead>
    <tbody>
      <tr>
        <td><strong>BASE: Campus Core OS</strong><br /><span class="badge">Mandatory Foundation</span></td>
        <td><strong>&#8377;9,999 / yr</strong><br />&#8377;19,999 Perp</td>
        <td>Dashboard, Students Master (360&deg; dossier), Academic Structure, Staff/Users (7-Role RBAC), Settings, Housekeeping (<code>.edu v3</code> vault), Training Lab (<code>PA001-DEMO</code>)</td>
        <td>Stops Excel fragmentation &amp; staff accidental overwrites; secures PII on local PC</td>
        <td><code>students</code>, <code>academic_management</code>, <code>staff</code>, <code>administration</code>, <code>housekeeping</code>, <code>training</code></td>
      </tr>
      <tr>
        <td><strong>PACK 1: Admissions &amp; Growth CRM</strong><br /><span class="badge orange">Front-Desk Win</span></td>
        <td><strong>+&#8377;3,999 / yr</strong><br />+&#8377;7,999 Perp</td>
        <td>9-Tab Admissions &amp; CRM (Leads, Kanban, Follow-up Centre, Counselling/Demo, Campaigns), Forms &amp; KYC Print Studio, 1-Click Bulk Import/Export</td>
        <td>Stops walk-in &amp; phone enquiry leakage; converts leads in 1 click without double typing</td>
        <td><code>crm</code>, <code>forms</code>, <code>data_management</code></td>
      </tr>
      <tr>
        <td><strong>PACK 2: Revenue &amp; Fee Control</strong><br /><span class="badge orange">Highest ROI Pack</span></td>
        <td><strong>+&#8377;5,999 / yr</strong><br />+&#8377;11,999 Perp</td>
        <td>Fees &amp; Installments (PDC, Razorpay-ready hooks, Immutable Receipts), Concessions, Scholarships, Daily Expenses &amp; Cashbook, Budgeting &amp; Forecasting, Fee Matrix</td>
        <td>Eliminates cash counter leakage, backdated receipt fraud, &amp; missed due-date follow-ups</td>
        <td><code>billing</code>, <code>accounting</code>, <code>reports</code>, <code>dashboard</code></td>
      </tr>
      <tr>
        <td><strong>PACK 3: Attendance, Schedule &amp; Comms</strong></td>
        <td><strong>+&#8377;3,999 / yr</strong><br />+&#8377;7,999 Perp</td>
        <td>High-Speed QR/Kiosk Attendance (60 scans/min), Weekly Timetable &amp; Rescheduling, Planning &amp; Tasks, WhatsApp / SMS Parent Alerts &amp; Broadcasts</td>
        <td>Cuts manual roll-call waste; notifies parents on absent days &amp; prevents room clashes</td>
        <td><code>attendance</code>, <code>planning</code>, <code>communication</code></td>
      </tr>
      <tr>
        <td><strong>PACK 4: Exams, Homework &amp; Payroll</strong><br /><span class="badge orange">Competitive Prep</span></td>
        <td><strong>+&#8377;5,999 / yr</strong><br />+&#8377;11,999 Perp</td>
        <td>Examinations (JEE/NEET negative marking), Results &amp; Rank Report Cards, Homework Studio &amp; Submissions, Teacher Session Payroll (<code>SES-YYYYMM-XXXX</code> vouchers)</td>
        <td>Ends monthly faculty per-lecture/per-hour payout disputes &amp; manual rank sheet errors</td>
        <td><code>examinations</code>, <code>homework</code>, <code>payroll</code></td>
      </tr>
      <tr>
        <td><strong>PACK 5: Smart Classroom &amp; Portal</strong></td>
        <td><strong>+&#8377;4,999 / yr</strong><br />+&#8377;9,999 Perp</td>
        <td>Interactive EduBoard (vector greenboard/whiteboard + PDF), Courses &amp; Digital Library (SmritiBooks), Video Studio, 9-Tab Student Portal, CodeX Privacy Studio</td>
        <td>Replaces &#8377;1L+ smartboard OEM software &amp; gives students read-only access on LAN/portal</td>
        <td><code>eduboard</code>, <code>study_materials</code>, <code>video_studio</code>, <code>developer_tools</code></td>
      </tr>
      <tr>
        <td><strong>ADD-ON: Executive BI &amp; LAN Booster</strong></td>
        <td><strong>+&#8377;2,999 / yr</strong><br />+&#8377;5,999 Perp</td>
        <td>Reports &amp; Executive Intelligence Analytics + Unlimited Campus Wi-Fi/LAN HTTPS Device Seats + 500 Student Capacity Boost</td>
        <td>Unlocks multi-counselor/accountant LAN access &amp; director financial intelligence drills</td>
        <td><code>premium_analytics</code> + <code>seats: unlimited</code></td>
      </tr>
      <tr class="row-win">
        <td><strong>ALL-IN-ONE: Professional Institute</strong></td>
        <td><strong>&#8377;24,999 / yr</strong><br />&#8377;49,999 Perp</td>
        <td><strong>All 33 Modules + Unlimited Students + Unlimited Campus LAN</strong> (vs &#8377;37,993/yr à-la-carte total &rarr; <strong>&#8377;12,994 Instant Savings</strong>)</td>
        <td>Single predictable campus license; removes every departmental friction point</td>
        <td><code>all</code> modules + unlimited capacities</td>
      </tr>
    </tbody>
  </table>

  <div class="grid-2">
    <div class="card navy-left">
      <div class="card-tag">Rule of 3 Upsell Trigger</div>
      <h3>Exact Moment Reps Flip to Professional (&#8377;24,999)</h3>
      <p style="font-size:8pt;">Notice the pricing math: <strong>Core (&#8377;9,999) + Fee Pack (&#8377;5,999) + Exam/Payroll (&#8377;5,999) + CRM (&#8377;3,999) = &#8377;25,996/yr</strong>. The second a director picks 3 packs, the rep says: <em>&ldquo;Sir, your 3 modules total &#8377;25,996, whereas our full 33-module Professional Suite with EduBoard, Attendance &amp; Unlimited Students costs &#8377;24,999 &mdash; &#8377;997 less!&rdquo;</em></p>
    </div>
    <div class="card green-left">
      <div class="card-tag">Upgrade Credit Policy</div>
      <h3>100% Pro-Rata Modular Upgrade Rule</h3>
      <p style="font-size:8pt;">Any coaching institute starting on Campus Core (&#8377;9,999) or Starter (&#8377;14,999) can add individual packs anytime by paying only the difference (pro-rated for remaining days, or full delta for Perpetual). Zero re-data entry, zero downtime&mdash;unlocked OTA via License Hub.</p>
    </div>
  </div>
</section>

<!-- PAGE 3: FULL 33-MODULE TO COMMERCIAL SKU MAPPING -->
<section class="page">
  <p class="eyebrow">Page 3 &middot; Complete Product Inventory &amp; Cryptographic License Mapping</p>
  <h2>4. All 33 PrathamOne Modules Mapped to Commercial Packs &amp; Sales Hooks</h2>
  <p>PrathamOne EduOS enforces module entitlements cryptographically at the API gateway (<code>_ROUTE_MODULES</code> inside signed Ed25519 artifacts). No hacked UI URL can bypass locked packs.</p>

  <table>
    <thead>
      <tr>
        <th style="width:6%;">#</th>
        <th style="width:23%;">Module Name (33 Canonical)</th>
        <th style="width:19%;">Pillar Group</th>
        <th style="width:18%;">Commercial Pack SKU</th>
        <th style="width:16%;">API Entitlement Flag</th>
        <th style="width:18%;">Key ROI / Sales Hook</th>
      </tr>
    </thead>
    <tbody>
      <tr><td>01&ndash;03</td><td>Students, Academic Structure, Dashboard</td><td>Core Foundation</td><td><strong>Base: Campus Core</strong></td><td><code>students</code>, <code>academic_management</code></td><td>Single canonical roster; 0 duplicates</td></tr>
      <tr><td>04&ndash;07</td><td>Users/RBAC, Settings, Housekeeping, Training Lab</td><td>Security &amp; Ops</td><td><strong>Base: Campus Core</strong></td><td><code>staff</code>, <code>administration</code>, <code>housekeeping</code></td><td>View-First + <code>PA001-DEMO</code> safe drill</td></tr>
      <tr><td>08&ndash;09</td><td>Software Licensing, Releases &amp; Audit</td><td>Security &amp; Ops</td><td><strong>Included in All</strong></td><td>Always exempt / built-in</td><td>Sealed DPAPI DB + Signed upgrades</td></tr>
      <tr><td>10&ndash;12</td><td>Admissions CRM, Forms &amp; KYC, Import/Export</td><td>Growth &amp; Onboarding</td><td><strong>Pack 1: CRM Pack</strong></td><td><code>crm</code>, <code>forms</code>, <code>data_management</code></td><td>48-hr Excel import; 1-click lead convert</td></tr>
      <tr><td>13&ndash;18</td><td>Fees/Installments, Concessions, Scholarships, Expenses, Budgeting, Staff Directory</td><td>Revenue &amp; Control</td><td><strong>Pack 2: Fee Control</strong></td><td><code>billing</code>, <code>accounting</code>, <code>reports</code></td><td>Zero counter leakage; immutable receipts</td></tr>
      <tr><td>19&ndash;22</td><td>Attendance (QR/Kiosk), Timetable, Planning/Tasks, Communication</td><td>Campus Operations</td><td><strong>Pack 3: Ops &amp; Comms</strong></td><td><code>attendance</code>, <code>planning</code>, <code>communication</code></td><td>60 scans/min QR + WhatsApp alerts</td></tr>
      <tr><td>23&ndash;26</td><td>Examinations, Results &amp; Report Cards, Homework Studio, Teacher Payroll</td><td>Academic &amp; Faculty</td><td><strong>Pack 4: Academic+Pay</strong></td><td><code>examinations</code>, <code>homework</code>, <code>payroll</code></td><td>Auto-vouchers end teacher pay disputes</td></tr>
      <tr><td>27&ndash;31</td><td>EduBoard, Courses &amp; Digital Library, Video Studio, Student Portal, CodeX Privacy</td><td>Classroom &amp; LMS</td><td><strong>Pack 5: Smart Class</strong></td><td><code>eduboard</code>, <code>study_materials</code>, <code>video_studio</code></td><td>Saves &#8377;1L+ on smartboard software</td></tr>
      <tr><td>32&ndash;33</td><td>Reports &amp; Executive BI, Master Catalogues</td><td>Intelligence</td><td><strong>BI Booster / Pro</strong></td><td><code>premium_analytics</code>, <code>reports</code></td><td>Live collection vs forecast drilldown</td></tr>
    </tbody>
  </table>

  <h2>5. How Cryptographic Module Unlocks Work During Upsells</h2>
  <div class="grid-3">
    <div class="card white navy-left">
      <div class="card-tag">Step 1 &middot; Same Binary</div>
      <h3>One Installer Ships Everything</h3>
      <p style="font-size:7.9pt;">Every customer installs <code>PrathamOne_EduOS_Setup_{BLUEPRINT_VERSION}.exe</code>. UI screens and backend routers for all 33 modules are pre-installed and DPAPI/SCRAM secured locally.</p>
    </div>
    <div class="card white accent-left">
      <div class="card-tag">Step 2 &middot; Ed25519 Artifact</div>
      <h3>Per-Module Claim Enforcement</h3>
      <p style="font-size:7.9pt;">Signed license payloads specify <code>entitlements["module.&lt;key&gt;"] = true/false</code> plus <code>max_students</code>, <code>max_staff</code>, and <code>seats</code>. Unlicensed API prefixes return <code>HTTP 423 Locked</code>.</p>
    </div>
    <div class="card white green-left">
      <div class="card-tag">Step 3 &middot; Zero Downtime</div>
      <h3>60-Second Add-On Activation</h3>
      <p style="font-size:7.9pt;">Once payment clears for an add-on pack, HQ updates the institute&rsquo;s entitlement manifest; the campus PC auto-refreshes via daily check or manual refresh&mdash;modules unlock immediately.</p>
    </div>
  </div>

  <div class="callout-navy">
    <strong>Recommended Per-Seat &amp; Hardware Add-On Rules:</strong> Campus Core &amp; Starter allow <strong>1 Windows Host PC</strong>. Adding <strong>Unlimited Campus LAN/Wi-Fi Multi-Device Access</strong> (so receptionist, accountant, and faculty rooms connect via browser on campus Wi-Fi) is bundled inside <strong>Professional Institute (&#8377;24,999/yr)</strong> or available as the <strong>&#8377;2,999/yr BI &amp; LAN Booster</strong>.
  </div>
</section>

<!-- PAGE 4: 4 COACHING SEGMENTS & 3-STAGE SALES EXECUTION -->
<section class="page">
  <p class="eyebrow">Page 4 &middot; Segment Playbooks &amp; Sales Field Execution</p>
  <h2>6. Coaching Institute Segmentation: Which Modules to Pitch First</h2>

  <table>
    <thead>
      <tr>
        <th style="width:20%;">Coaching Segment</th>
        <th style="width:16%;">Student Size &amp; Hubs</th>
        <th style="width:22%;">Primary Bleeding Pain</th>
        <th style="width:22%;">Recommended Entry Offer</th>
        <th style="width:20%;">90-Day Upsell Path</th>
      </tr>
    </thead>
    <tbody>
      <tr>
        <td><strong>Tier A: Local Tuitions &amp; Commerce Batches</strong></td>
        <td>50&ndash;250 Students<br />Tier 2/3 Cities</td>
        <td>Fee defaults forgotten, Excel receipt errors, no parent absentee alert</td>
        <td><strong>Starter Campus (&#8377;14,999/yr)</strong> or Core + Pack 2 Fees (&#8377;15,998/yr)</td>
        <td>Add Pack 3 (WhatsApp &amp; QR Attendance) or flip to <strong>Pro (&#8377;24,999)</strong></td>
      </tr>
      <tr>
        <td><strong>Tier B: JEE / NEET / UPSC / CET Academies</strong></td>
        <td>250&ndash;1,200 Students<br />Kota, Pune, Patna, Hyd</td>
        <td>Negative-marking rank delays, faculty hourly payout arguments, lead leaks</td>
        <td><strong>Professional Institute (&#8377;24,999/yr or &#8377;49,999 Perp)</strong> directly</td>
        <td>Multi-year lock-in or <strong>Perpetual Upgrade</strong> + 2nd Branch Enterprise</td>
      </tr>
      <tr>
        <td><strong>Tier C: Hybrid / Smart-Board Centres</strong></td>
        <td>100&ndash;600 Students<br />State Boards &amp; Olympiad</td>
        <td>Paying &#8377;1L+ for classroom board software &amp; unsafe PDF sharing</td>
        <td><strong>Core + Pack 5 Smart Class (&#8377;14,998/yr)</strong> &rarr; Anchor to Pro (&#8377;24,999)</td>
        <td>Bundle Fees + Exams via <strong>Professional Institute Suite</strong></td>
      </tr>
      <tr>
        <td><strong>Tier D: Multi-Branch Brands &amp; Chains</strong></td>
        <td>1,200&ndash;5,000+ Students<br />Multi-City Campuses</td>
        <td>Zero branch visibility, franchise fee leakage, staff data theft fears</td>
        <td><strong>Enterprise Network</strong> (&#8377;75,000+/yr + Custom per branch)</td>
        <td>Off-campus vault replication, CodeX privacy &amp; biometric rollout</td>
      </tr>
    </tbody>
  </table>

  <h2>7. Three-Step Field Sales Funnel (From Cold Visit to Paid Close)</h2>
  <div class="grid-3">
    <div class="card white accent-left">
      <div class="card-tag">Day 0 &middot; Hook (15 Min)</div>
      <h3>Live Wi-Fi-Off Demo</h3>
      <ul class="compact">
        <li>Install <code>Setup_{BLUEPRINT_VERSION}.exe</code> or run live laptop demo.</li>
        <li>Turn <strong>Wi-Fi OFF live</strong> in front of the Director while collecting a dummy fee receipt + printing PDF.</li>
        <li>Open CodeX masking + View-First lock to crush staff fraud &amp; data poaching fears.</li>
        <li>Leave active 30-day free trial (100 students) on their office Windows PC.</li>
      </ul>
    </div>
    <div class="card white navy-left">
      <div class="card-tag">Day 2 &middot; Land (48 Hrs)</div>
      <h3>Guided Import &amp; Priority Pack</h3>
      <ul class="compact">
        <li>Help receptionist paste existing Excel student list into <code>/import-export</code>.</li>
        <li>Pick the #1 urgent module pack (usually Fees + CRM = <strong>Starter &#8377;14,999/yr</strong>).</li>
        <li>If they ask for Payroll + Exams + LAN, show <strong>3-Pack Savings Math</strong> &rarr; close <strong>Pro &#8377;24,999/yr</strong>.</li>
        <li>Collect payment + activate signed Ed25519 key in 5 minutes.</li>
      </ul>
    </div>
    <div class="card white green-left">
      <div class="card-tag">Day 45&ndash;90 &middot; Expand</div>
      <h3>Quarterly Value Upgrade</h3>
      <ul class="compact">
        <li>Trigger 1: Institute hits <strong>200+ students</strong> &rarr; upgrade capacity to Unlimited Pro.</li>
        <li>Trigger 2: First faculty month-end &rarr; demo sequential <code>SES-YYYYMM</code> vouchers (+Pack 4).</li>
        <li>Trigger 3: Director wants laptop/tablet counter access &rarr; enable Campus LAN HTTPS.</li>
        <li>Pitch <strong>Perpetual Buyout (&#8377;49,999)</strong> before annual renewal.</li>
      </ul>
    </div>
  </div>

  <h2>8. Director Objection Handling Scripts (Field Cheat Sheet)</h2>
  <table>
    <thead>
      <tr>
        <th style="width:27%;">Director Objection</th>
        <th style="width:73%;">Exact High-Converting Counter-Pitch</th>
      </tr>
    </thead>
    <tbody>
      <tr>
        <td><em>&ldquo;We only need fee receipts right now; why pay for 33 modules?&rdquo;</em></td>
        <td>&ldquo;Bilkul sahi Sir &mdash; start with <strong>Campus Core + Fee Pack (&#8377;15,998/yr)</strong> or <strong>Starter (&#8377;14,999/yr)</strong>. You don&rsquo;t pay for Exam or EduBoard until you turn them on later with 100% pro-rata credit.&rdquo;</td>
      </tr>
      <tr>
        <td><em>&ldquo;Other coaching apps cost &#8377;500&ndash;&#8377;1,000/month.&rdquo;</em></td>
        <td>&ldquo;Watch closely: cheap per-student apps jump to <strong>&#8377;4,000&ndash;&#8377;7,500/month</strong> once you cross 250 students (&#8377;1.68L&ndash;&#8377;3.15L in 3 years) AND store your student mobile numbers on external servers. PrathamOne costs &#8377;1,250&ndash;&#8377;2,083/mo equivalent and never touches external clouds.&rdquo;</td>
      </tr>
      <tr>
        <td><em>&ldquo;What if we buy Perpetual and change our office PC after 2 years?&rdquo;</em></td>
        <td>&ldquo;Your license transfers seamlessly to replacement campus hardware within 1 business day via Customer Hub verification, and your <code>.edu v3</code> encrypted backup restores every receipt in minutes.&rdquo;</td>
      </tr>
    </tbody>
  </table>
</section>

<!-- PAGE 5: 3-YEAR TCO & CHANNEL PARTNER PAYOUT ECONOMICS -->
<section class="page">
  <p class="eyebrow">Page 5 &middot; Customer ROI &amp; Channel Partner Payout Matrix</p>
  <h2>9. 3-Year Total Cost of Ownership (TCO) Comparison</h2>
  <table>
    <thead>
      <tr>
        <th style="width:26%;">Financial / Risk Dimension (300 Students)</th>
        <th style="width:25%;">Modular Path: Core + 2 Packs</th>
        <th style="width:27%;">Bundled Pro Suite (Annual vs Perp)</th>
        <th style="width:22%;">Typical Cloud SaaS</th>
      </tr>
    </thead>
    <tbody>
      <tr>
        <td><strong>Year 1 Investment (Excl. GST)</strong></td>
        <td>&#8377;14,999 &ndash; &#8377;19,998</td>
        <td class="row-win">&#8377;24,999 Annual / &#8377;49,999 Perp</td>
        <td>&#8377;48,000 &ndash; &#8377;90,000</td>
      </tr>
      <tr>
        <td><strong>Year 2 + Year 3 Recurring Cost</strong></td>
        <td>&#8377;29,998 &ndash; &#8377;39,996 (if unchanged)</td>
        <td class="row-win">&#8377;49,998 Annual / <strong>&#8377;0 Perpetual</strong></td>
        <td>&#8377;1,20,000 &ndash; &#8377;2,25,000+</td>
      </tr>
      <tr class="row-win">
        <td><strong>3-Year Total Cost</strong></td>
        <td>&#8377;44,997 &ndash; &#8377;59,994</td>
        <td><strong>&#8377;49,999 (Perp) to &#8377;74,997 (Ann)</strong></td>
        <td style="background:#fff1f2 !important;color:#be123c !important;">&#8377;1,68,000 to &#8377;3,15,000+</td>
      </tr>
      <tr>
        <td><strong>Database &amp; Privacy Ownership</strong></td>
        <td>100% Local PostgreSQL + DPAPI Sealed Vault</td>
        <td>100% Local + CodeX Privacy Studio</td>
        <td>Shared Vendor Cloud Risk</td>
      </tr>
      <tr>
        <td><strong>Non-Payment / Internet Cut Impact</strong></td>
        <td>Reverts to Read-Only Evaluation (zero lockout)</td>
        <td>Offline LAN works even with Wi-Fi OFF</td>
        <td>Instant Account Lockout</td>
      </tr>
    </tbody>
  </table>

  <h2>10. Channel Partner &amp; District Distributor Payout Matrix (Modular &amp; Suite)</h2>
  <p>Territory protection is strictly locked to <strong>1 Partner per 6-digit PIN Code</strong> and <strong>1 Master Distributor per District</strong>. Commissions apply to initial licenses, modular pack upsells, AND Year-2+ renewals (excl. 18% GST).</p>
  <table>
    <thead>
      <tr>
        <th style="width:27%;">SKU / Edition Sold (Excl. GST)</th>
        <th style="width:16%;">Base Payout (35%)</th>
        <th style="width:19%;">Qtr Target 6&ndash;10 Deals (+10% = 45%)</th>
        <th style="width:20%;">Super Achiever 11+ Deals (+15% = 50%)</th>
        <th style="width:18%;">District Override (7%)</th>
      </tr>
    </thead>
    <tbody>
      <tr>
        <td><strong>Campus Core Base (&#8377;9,999/yr)</strong></td>
        <td>&#8377;3,500</td>
        <td>&#8377;4,500 / deal</td>
        <td>&#8377;5,000 / deal</td>
        <td>&#8377;700 / deal</td>
      </tr>
      <tr>
        <td><strong>Individual Pack Add-On (&#8377;3,999&ndash;&#8377;5,999)</strong></td>
        <td>&#8377;1,400 &ndash; &#8377;2,100</td>
        <td>&#8377;1,800 &ndash; &#8377;2,700</td>
        <td>&#8377;2,000 &ndash; &#8377;3,000</td>
        <td>&#8377;280 &ndash; &#8377;420</td>
      </tr>
      <tr>
        <td><strong>Starter Campus &mdash; Annual (&#8377;14,999)</strong></td>
        <td>&#8377;5,250</td>
        <td>&#8377;6,750 / deal</td>
        <td>&#8377;7,500 / deal</td>
        <td>&#8377;1,050 / deal</td>
      </tr>
      <tr>
        <td><strong>Starter Campus &mdash; Perpetual (&#8377;29,999)</strong></td>
        <td>&#8377;10,500</td>
        <td>&#8377;13,500 / deal</td>
        <td>&#8377;15,000 / deal</td>
        <td>&#8377;2,100 / deal</td>
      </tr>
      <tr class="row-win">
        <td><strong>Professional Institute &mdash; Annual (&#8377;24,999)</strong></td>
        <td>&#8377;8,750</td>
        <td>&#8377;11,250 / deal</td>
        <td><strong>&#8377;12,500 / deal</strong></td>
        <td>&#8377;1,750 / deal</td>
      </tr>
      <tr class="row-win">
        <td><strong>Professional Institute &mdash; Perpetual (&#8377;49,999)</strong></td>
        <td>&#8377;17,500</td>
        <td>&#8377;22,500 / deal</td>
        <td><strong>&#8377;25,000 / deal</strong></td>
        <td>&#8377;3,500 / deal</td>
      </tr>
    </tbody>
  </table>

  <div class="callout">
    <strong>Monthly Income Example for a PIN-Code Partner:</strong> Closing just <strong>4 Professional Annual (&#8377;24,999) + 2 Professional Perpetual (&#8377;49,999)</strong> institutes + <strong>4 Modular Add-Ons</strong> in a quarter qualifies for the <strong>45% Slab</strong> (~&#8377;90,000+ quarterly earnings) PLUS <strong>15%&ndash;20% Year-2 recurring trail</strong> on renewals!
  </div>
</section>

<!-- PAGE 6: 48-HOUR ONBOARDING & GOVERNANCE SUMMARY -->
<section class="page">
  <p class="eyebrow">Page 6 &middot; Operational Execution &amp; Discount Governance</p>
  <h2>11. Discount Guardrails &amp; Quote Approval Policy</h2>
  <div class="grid-2">
    <div class="card white accent-left">
      <div class="card-tag">Protect Margin Integrity</div>
      <h3>No Blanket Price Cutting</h3>
      <ul class="compact">
        <li><strong>Never slash list price arbitrarily:</strong> If an institute pushes back on &#8377;24,999, <em>remove packs</em> and drop down to <strong>Starter (&#8377;14,999)</strong> or <strong>Campus Core (&#8377;9,999)</strong> instead of discounting Pro to &#8377;15k.</li>
        <li><strong>Perpetual Anchor Bonus:</strong> Offer complimentary <strong>1-day Excel migration &amp; LAN HTTPS setup</strong> on Perpetual deals instead of cash discounts.</li>
        <li><strong>Multi-Branch Slab:</strong> 2&ndash;4 campuses receive 15% network discount; 5+ campuses require Founder / MD approval on Enterprise quotes.</li>
      </ul>
    </div>
    <div class="card white navy-left">
      <div class="card-tag">Security Proof Closes Deals ({BLUEPRINT_VERSION})</div>
      <h3>v1.202.0 Trust Differentiators</h3>
      <ul class="compact">
        <li><strong>Zero-Plaintext Sealed DB Vault:</strong> Credentials sealed inside OS DPAPI (<code>vault.dpapi</code>) + compiled <code>.pyd</code> pepper + PostgreSQL <code>scram-sha-256</code>.</li>
        <li><strong>View-First Rule 010:</strong> Every form opens locked in read-only mode so receptionists cannot silently alter fee ledgers.</li>
        <li><strong>Authenticode Signed Binaries:</strong> All 4 executables signed by <em>Smritisys &amp; AITDL Networks</em> with DigiCert timestamps + non-destructive upgrades.</li>
      </ul>
    </div>
  </div>

  <h2>12. Next Actions to Operationalize Module-Wise Licensing</h2>
  <table>
    <thead>
      <tr>
        <th style="width:12%;">Track</th>
        <th style="width:36%;">Action Item</th>
        <th style="width:24%;">Owner</th>
        <th style="width:28%;">Outcome</th>
      </tr>
    </thead>
    <tbody>
      <tr>
        <td><strong>SKU Setup</strong></td>
        <td>Publish Base Core (&#8377;9,999) &amp; 5 Modular Pack SKUs inside HQ Control Plane license generator</td>
        <td>Product / Licensing Ops</td>
        <td>Auto-generate signed Ed25519 keys with exact <code>module.*</code> booleans</td>
      </tr>
      <tr>
        <td><strong>Quote Sheet</strong></td>
        <td>Equip Channel Partners with the 1-Page Modular Configurator + 3-Pack Savings Calculator</td>
        <td>Channel Sales Desk</td>
        <td>Higher close velocity on small tuitions + 34% bundle upsell conversion</td>
      </tr>
      <tr>
        <td><strong>Website</strong></td>
        <td>Add optional &ldquo;Need specific modules only? Start at &#8377;9,999/yr&rdquo; expandable table on <code>/pricing/</code></td>
        <td>Growth / Web Team</td>
        <td>Captures budget-sensitive inbound leads without diluting &#8377;24,999 flagship</td>
      </tr>
    </tbody>
  </table>

  <div class="card" style="background:#1a1a50;color:#ffffff;border:none;margin-top:14px;padding:14px 16px;">
    <p class="eyebrow" style="color:#f6ba86;margin-bottom:4px;">Commercial &amp; Channel Licensing Desk</p>
    <h3 style="color:#ffffff;font-size:13pt;margin-bottom:6px;">Launch Module-Wise Coaching Sales Across India With Protected Territories</h3>
    <p style="color:#d8daee;font-size:8.4pt;margin-bottom:8px;">
      <strong>Portal:</strong> https://prathamone.com/pricing/ &middot; https://prathamone.com/partners/<br />
      <strong>Sales &amp; Partner Desk:</strong> +91 9323 023 007 &middot; +91 9324 117 007 &middot; partners@prathamone.com (8 AM&ndash;8 PM IST)<br />
      <strong>Author &amp; System Architect:</strong> Jawahar R. Mallah &middot; <strong>Founder &amp; MD:</strong> Pushpa M &middot; <strong>SmritiSys &amp; AITDL Networks</strong>
    </p>
  </div>
</section>

</body>
</html>
"""


def build_blueprint_pdf(pdf_path: Path) -> None:
    """Render the 6-page HTML blueprint into A4 PDF with branded headers, footers, and metadata."""
    html = build_blueprint_pdf_html()
    temp_pdf = pdf_path.with_suffix(".raw.pdf")
    mark_uri = _file_b64_uri(OFFICIAL_MARK_SVG, "image/svg+xml")
    mark_img = f'<img src="{mark_uri}" style="height:12px;width:auto;vertical-align:-2px;margin-right:6px;" />'

    header_html = f"""
    <div style="width:100%;font-family:'Segoe UI',sans-serif;font-size:7.5pt;color:#60627a;
                padding:0 14mm 4px 14mm;border-bottom:1px solid #e1e2ec;
                display:flex;justify-content:space-between;align-items:center;">
      <span style="display:flex;align-items:center;">{mark_img}<strong style="color:#1a1a50;">PrathamOne EduOS</strong>&nbsp;&middot; Module-Wise Sales &amp; Pricing Blueprint ({BLUEPRINT_VERSION})</span>
      <span style="color:#eb8b3a;font-weight:700;">Land Modular &middot; Expand OTA &middot; prathamone.com</span>
    </div>
    """

    footer_html = """
    <div style="width:100%;font-family:'Segoe UI',sans-serif;font-size:7.2pt;color:#60627a;
                padding:4px 14mm 0 14mm;border-top:1px solid #e1e2ec;
                display:flex;justify-content:space-between;align-items:center;">
      <span><strong style="color:#1a1a50;">Author:</strong> Jawahar R. Mallah (System Architect) &middot; SmritiSys &amp; AITDL Networks &middot; +91 9323 023 007</span>
      <span style="font-weight:700;color:#1a1a50;">Page <span class="pageNumber"></span> of <span class="totalPages"></span></span>
    </div>
    """

    with sync_playwright() as pw:
        browser = pw.chromium.launch()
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
            "title": f"PrathamOne EduOS {BLUEPRINT_VERSION} — Module-Wise Coaching Institute Sales & Pricing Blueprint",
            "author": "Jawahar R. Mallah (SmritiSys & AITDL Networks)",
            "subject": "Modular SKU pricing, Starter/Professional/Enterprise packaging, TCO, and Channel Partner commission economics",
            "keywords": "PrathamOne EduOS, Coaching ERP Pricing, Module-Wise Sales, TCO, Channel Partners, SmritiSys",
            "creator": "SmritiSys & AITDL Networks (https://prathamone.com/)",
        }
    )
    doc.save(str(pdf_path))
    doc.close()
    temp_pdf.unlink(missing_ok=True)


def build_blueprint_pptx(pptx_path: Path) -> None:
    """Generate a 10-slide widescreen PPTX presentation covering module-wise sales & pricing."""
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    prs.core_properties.title = f"PrathamOne EduOS {BLUEPRINT_VERSION} — Module-Wise Sales & Pricing Blueprint"
    prs.core_properties.author = "Jawahar R. Mallah"
    prs.core_properties.subject = "Coaching Institute Modular Packaging, Pricing Matrix, Upsell Triggers & Partner Economics"

    blank = prs.slide_layouts[6]
    total = 10
    logo_w = 2.40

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
    _tb(
        s1, 0.6, 0.07, 8.2, 0.28,
        f"PRATHAMONE EduOS  ·  COMMERCIAL SALES & PRICING BLUEPRINT ({BLUEPRINT_VERSION})",
        size=9, color=WHITE, bold=True, anchor=MSO_ANCHOR.MIDDLE,
    )
    _tb(
        s1, 9.0, 0.07, 3.73, 0.28,
        "SmritiSys & AITDL Networks  ·  prathamone.com",
        size=9, color=RGBColor(246, 186, 134), bold=True, align=PP_ALIGN.RIGHT, anchor=MSO_ANCHOR.MIDDLE,
    )
    _card(s1, 0.6, 0.72, 12.133, 6.02, fill=WHITE, border=ORANGE, radius_pt=1.5)
    _add_svg_picture(s1, prs, svg_part, fallback_png, 1.0, 1.08, 3.6)
    _tb(s1, 1.0, 2.05, 11.2, 0.30, "LAND MODULAR (₹9,999/YR)  ·  EXPAND VIA OTA KEYS  ·  CONVERT TO ₹24,999 PRO SUITE", size=10.5, color=ORANGE_DEEP, bold=True)
    _tb(s1, 1.0, 2.40, 11.0, 1.25, "Module-Wise Sales & Pricing\nBlueprint for Coaching Institutes", size=30, color=NAVY, bold=True)
    _tb(
        s1, 1.0, 3.88, 11.0, 1.05,
        "Complete field playbook for closing local tuitions, JEE/NEET/UPSC academies, hybrid classrooms, and multi-branch networks — combining modular Base + 5 Add-On Packs with 34% bundle savings and 35%–50% Channel Partner payouts.",
        size=13, color=MUTED,
    )
    _card(s1, 1.0, 5.32, 11.3, 0.98, fill=NAVY_SOFT, border=NAVY)
    _tb(
        s1, 1.25, 5.48, 10.8, 0.66,
        f"Prepared by Jawahar R. Mallah (System Architect)  |  Leadership: Pushpa M (MD)  |  SmritiSys & AITDL Networks  |  Baseline {BLUEPRINT_VERSION}",
        size=10.5, color=NAVY, bold=True,
    )

    # SLIDE 2: WHY MODULE-WISE SELLING WINS
    s2 = prs.slides.add_slide(blank)
    _chrome_bp(
        s2, prs, "01 · Commercial Strategy",
        "Why Hybrid Module-Wise Packaging Wins More Coaching Deals",
        "Removes upfront resistance for smaller academies while anchoring the full suite at 34% savings.",
        2, total, logo_w, svg_part, fallback_png,
    )
    _feature_card(
        s2, 0.6, 1.92, 3.85, 3.45,
        "01 · Low-Friction Land",
        "Start With One Bleeding Pain",
        "Tuitions under 200 students hesitate at full ERPs. Selling Campus Core (₹9,999/yr) + 1 Priority Pack (Fees or CRM = ₹13,998–₹15,998/yr) closes deals inside 48 hours.",
        ORANGE,
    )
    _feature_card(
        s2, 4.74, 1.92, 3.85, 3.45,
        "02 · Psychological Anchoring",
        "3+ Packs = Auto-Upgrade to Pro",
        "Unbundled Core + all 5 packs + BI total ₹37,993/yr. Once a buyer selects 3 packs (₹25,996+), upgrading to Unlimited Professional Suite (₹24,999/yr) is cheaper and unlocks all 33 modules.",
        NAVY,
    )
    _feature_card(
        s2, 8.88, 1.92, 3.85, 3.45,
        "03 · Zero-Reinstall Expansion",
        "Cryptographic OTA Unlock",
        "All 33 modules ship inside one signed desktop binary. Backend enforces module.* claims inside signed Ed25519 keys — add-on upsells unlock remotely in 60 seconds.",
        EMERALD,
    )
    _card(s2, 0.6, 5.60, 12.133, 1.05, fill=AMBER_BG, border=ORANGE)
    _tb(
        s2, 0.85, 5.82, 11.6, 0.62,
        "Golden Pricing Rule: Never discount ₹24,999 recklessly. When a budget buyer hesitates, de-scope modules down to ₹9,999–₹15,998 so your per-module margin stays intact for future upsells.",
        size=11.5, color=NAVY, bold=True,
    )

    # SLIDE 3: FLAGSHIP EDITIONS (PRATHAMONE.COM ANCHOR)
    s3 = prs.slides.add_slide(blank)
    _chrome_bp(
        s3, prs, "02 · Published Editions & Capacity Tiers",
        "4 Core Tiers: From Micro-Campus Core to Multi-Branch Enterprise",
        "Synced with https://prathamone.com/pricing/ (all prices exclude 18% GST; includes non-destructive upgrades).",
        3, total, logo_w, svg_part, fallback_png,
    )
    rows_s3 = [
        ["Edition Tier", "Annual Price", "Perpetual", "Capacity & Network", "Included Scope", "Ideal Buyer"],
        ["Campus Core Base", "₹9,999 / yr", "₹19,999", "Up to 150 students · 1 PC", "Students, Academics, Staff RBAC, Vault Backups", "Solo tutors leaving paper"],
        ["Starter Campus", "₹14,999 / yr", "₹29,999", "Up to 250 students · 1 PC", "Core + CRM Pack + Fee Ledger Pack + Attendance", "Local single-branch tuitions"],
        ["Professional Institute", "₹24,999 / yr", "₹49,999", "Unlimited Students + LAN", "Complete 33 Modules (All 5 Packs + EduBoard + Payroll)", "JEE/NEET/UPSC & Board hubs"],
        ["Enterprise Network", "Custom (₹75k+)", "Custom", "Multi-branch + Off-campus sync", "All 33 + Custom Templates + Biometrics + 4-hr SLA", "Franchises & multi-city chains"],
    ]
    tbl3 = s3.shapes.add_table(5, 6, Inches(0.6), Inches(1.90), Inches(12.133), Inches(3.85)).table
    _style_table(tbl3, [2.05, 1.35, 1.25, 2.25, 3.05, 2.183], rows_s3, highlight_row=3, font_size=9.5)
    _card(s3, 0.6, 5.95, 12.133, 0.72, fill=NAVY_SOFT, border=NAVY)
    _tb(
        s3, 0.85, 6.10, 11.6, 0.42,
        "Built-In Risk Reversal: 30-Day Full Evaluation (100 students / 25 staff / 10 LAN seats) · Post-expiry auto-reverts to Read-Only mode so institute records are never held hostage.",
        size=10.5, color=NAVY, bold=True,
    )

    # SLIDE 4: A-LA-CARTE MODULE PACK MENU
    s4 = prs.slides.add_slide(blank)
    _chrome_bp(
        s4, prs, "03 · Unbundled Modular SKU Rate Card",
        "Base Nucleus + 5 Value Packs + Scale Booster (À-La-Carte Pricing)",
        "Sell Base + 1 or 2 high-pain packs immediately, then trigger OTA expansion across Quarters 1–3.",
        4, total, logo_w, svg_part, fallback_png,
    )
    rows_s4 = [
        ["Modular Pack SKU", "Annual / Perp", "User-Facing Modules Included", "Primary Pain Solved", "License Flags"],
        ["Base: Campus Core OS", "₹9,999 / ₹19,999", "Dashboard, Students, Academics, Staff RBAC, Housekeeping", "Eliminates Excel mess & PII leak", "students, staff, housekeeping"],
        ["Pack 1: Admissions CRM", "+₹3,999 / +₹7,999", "9-Tab CRM Pipeline, Forms/KYC Print, 1-Click Bulk Import", "Stops lead & follow-up leakage", "crm, forms, data_management"],
        ["Pack 2: Fee Control", "+₹5,999 / +₹11,999", "Installments, Concessions, Scholarships, Cashbook, Budgets", "Stops cash counter & PDC fraud", "billing, accounting, reports"],
        ["Pack 3: Attendance & Comms", "+₹3,999 / +₹7,999", "QR/Kiosk Attendance, Timetable, Planning, WhatsApp/SMS", "Instant absent parent SMS/WA alerts", "attendance, planning, communication"],
        ["Pack 4: Exams & Payroll", "+₹5,999 / +₹11,999", "JEE/NEET Exams, Rank Cards, Homework, Faculty Payroll", "Ends teacher hourly payout fights", "examinations, homework, payroll"],
        ["Pack 5: Smart Class + LMS", "+₹4,999 / +₹9,999", "EduBoard, Courses/Library, Video Studio, Student Portal", "Saves ₹1L+ smartboard software", "eduboard, study_materials, video_studio"],
        ["BI & Campus LAN Booster", "+₹2,999 / +₹5,999", "Executive Intelligence BI + Unlimited LAN/Wi-Fi Devices", "Multi-desk LAN + 500 cap boost", "premium_analytics + unlimited seats"],
    ]
    tbl4 = s4.shapes.add_table(8, 5, Inches(0.6), Inches(1.85), Inches(12.133), Inches(4.85)).table
    _style_table(tbl4, [2.35, 1.55, 3.70, 2.45, 2.083], rows_s4, font_size=8.8)

    # SLIDE 5: 3-PACK PRICING ANCHOR & UPGRADE MATH
    s5 = prs.slides.add_slide(blank)
    _chrome_bp(
        s5, prs, "04 · Pricing Psychology & Upgrade Math",
        "How À-La-Carte Pricing Drives Instant Professional Suite Conversion",
        "Show buyers modular choice first — then reveal the 34% savings inside Professional Institute.",
        5, total, logo_w, svg_part, fallback_png,
    )
    _feature_card(
        s5, 0.6, 1.92, 3.85, 3.30,
        "Scenario A · Small Tuition",
        "Base + Fee Pack = ₹15,998/yr",
        "Perfect when budget is strictly ~₹15k/yr (or pitch Starter Campus at ₹14,999/yr including CRM + Attendance up to 250 students). Zero wasted spend for the buyer.",
        ORANGE,
    )
    _feature_card(
        s5, 4.74, 1.92, 3.85, 3.30,
        "Scenario B · The Flip Point",
        "Base + 3 Packs = ₹25,996/yr",
        "As soon as a director chooses Fees (₹5,999) + Exams/Payroll (₹5,999) + CRM (₹3,999) on top of Core (₹9,999), their à-la-carte total exceeds ₹24,999!",
        NAVY,
    )
    _feature_card(
        s5, 8.88, 1.92, 3.85, 3.30,
        "Scenario C · Suite Savings",
        "Pro Bundle = ₹24,999/yr",
        "Full unbundled stack = ₹37,993/yr (₹75,993 Perp). Professional Suite = ₹24,999/yr (₹49,999 Perp) → ₹12,994/yr saved (34% OFF) + Unlimited Students + LAN.",
        EMERALD, bg=EMERALD_BG,
    )
    _card(s5, 0.6, 5.45, 12.133, 1.22, fill=WHITE, border=ORANGE)
    _tb(s5, 0.85, 5.58, 11.6, 0.30, "100% PRO-RATA EXPANSION POLICY (ZERO PENALTY TO START SMALL)", size=10, color=ORANGE_DEEP, bold=True)
    _tb(
        s5, 0.85, 5.90, 11.6, 0.65,
        "Institutes starting on Campus Core (₹9,999) or Starter (₹14,999) receive 100% pro-rata credit of their remaining subscription days (or full difference on Perpetual) when adding any Pack or upgrading to Professional (₹24,999).",
        size=11, color=INK,
    )

    # SLIDE 6: TECHNICAL MODULE ENFORCEMENT ARCHITECTURE
    s6 = prs.slides.add_slide(blank)
    _chrome_bp(
        s6, prs, "05 · Engineering Enforcement (v1.202.0 Ready)",
        "How Ed25519 Signed Keys Unlock & Lock Modules Without Reinstalling",
        "Verified directly in backend/app/api/v1/endpoints/license.py (_ROUTE_MODULES).",
        6, total, logo_w, svg_part, fallback_png,
    )
    _feature_card(
        s6, 0.6, 1.95, 3.85, 3.20,
        "1 · Unified Binary",
        "One Setup EXE for All Tiers",
        "All buyers install PrathamOne_EduOS_Setup_v1.202.0.exe with Zero-Plaintext DPAPI Vault & SCRAM-SHA-256 preconfigured.",
        NAVY,
    )
    _feature_card(
        s6, 4.74, 1.95, 3.85, 3.20,
        "2 · Signed Claims",
        "module.<key> API Gate",
        "Ed25519 artifact payload sets true/false per module prefix (billing, payroll, crm, eduboard, examinations, premium_analytics).",
        ORANGE,
    )
    _feature_card(
        s6, 8.88, 1.95, 3.85, 3.20,
        "3 · Tamper-Proof Lock",
        "HTTP 423 + Seat Quotas",
        "Unlicensed module routes return 423 Locked; student & staff limits enforce strictly via signed lease claims on hardware node ID.",
        EMERALD,
    )
    _card(s6, 0.6, 5.38, 12.133, 1.28, fill=NAVY, border=ORANGE)
    _tb(s6, 0.88, 5.52, 11.5, 0.30, "CUSTOMER SECURITY TRUST HOOK IN SALES PITCHES (v1.202.0 EXCLUSIVE)", size=10, color=RGBColor(246, 186, 134), bold=True)
    _tb(
        s6, 0.88, 5.86, 11.5, 0.68,
        "Zero-Plaintext .env (Windows DPAPI vault.dpapi) + PostgreSQL SCRAM-SHA-256 + View-First Rule 010 + CodeX Numeric Masking = airtight proof that neither third-party clouds nor junior staff can steal student leads.",
        size=11.5, color=WHITE,
    )

    # SLIDE 7: 4 COACHING SEGMENTS TARGET MATRIX
    s7 = prs.slides.add_slide(blank)
    _chrome_bp(
        s7, prs, "06 · Segment-Wise Field Playbook",
        "Matching Modules & Offers to India's 4 Coaching Institute Segments",
        "Lead with the pain each segment feels most urgently on Day 1.",
        7, total, logo_w, svg_part, fallback_png,
    )
    rows_s7 = [
        ["Coaching Segment", "Size & Cities", "Primary Bleeding Pain", "Entry Pitch", "90-Day Expansion"],
        ["1. Local Tuitions & Commerce", "50–250 Students · Tier 2/3", "Fee defaults, manual receipts, absent calls", "Starter (₹14,999/yr) or Core + Fees", "+Attendance/WA Pack → Pro (₹24,999)"],
        ["2. JEE / NEET / UPSC Prep", "250–1,200 Students · Hubs", "Negative marking tests, faculty payout fights", "Pro Institute (₹24,999/yr) direct", "Perpetual (₹49,999) + Branch #2"],
        ["3. Hybrid Smart Classrooms", "100–600 Students · State/K12", "Expensive ₹1L+ smartboard software + PDF leaks", "Core + Smart Class (₹14,998/yr)", "Bundle Fees + Exams via Pro Suite"],
        ["4. Multi-Branch Franchises", "1,200–5,000+ · Multi-City", "Zero branch visibility, franchise fee audits", "Enterprise (₹75k+/yr + branches)", "Off-campus replication + Biometrics"],
    ]
    tbl7 = s7.shapes.add_table(5, 5, Inches(0.6), Inches(1.92), Inches(12.133), Inches(3.85)).table
    _style_table(tbl7, [2.35, 2.05, 2.75, 2.55, 2.433], rows_s7, highlight_row=2, font_size=9.5)
    _card(s7, 0.6, 5.95, 12.133, 0.72, fill=AMBER_BG, border=ORANGE)
    _tb(
        s7, 0.85, 6.10, 11.6, 0.42,
        "Live Demo Tip: Turn Wi-Fi OFF during fee receipt creation & report card generation. Show 48-hour Excel data import via /import-export + safe staff practice inside PA001-DEMO.",
        size=10.5, color=NAVY, bold=True,
    )

    # SLIDE 8: 3-YEAR TCO & OBJECTION HANDLING
    s8 = prs.slides.add_slide(blank)
    _chrome_bp(
        s8, prs, "07 · ROI Proof & Objection Handling",
        "Crushing Cloud SaaS Objections With 3-Year TCO Math",
        "Every coaching institute paying ₹4,000–₹7,500/mo on cloud SaaS saves ₹1.5L–₹2.4L+ over 36 months.",
        8, total, logo_w, svg_part, fallback_png,
    )
    rows_s8 = [
        ["Cost / Risk Factor (300 Students)", "Cloud Coaching SaaS", "Modular Path (Core + 2 Packs)", "Pro Institute (Annual / Perpetual)"],
        ["Year 1 Spend", "₹48,000 – ₹90,000", "₹15,998 – ₹19,998", "₹24,999 Ann / ₹49,999 Perp"],
        ["Year 2 + Year 3 Spend", "₹1,20,000 – ₹2,25,000", "₹31,996 – ₹39,996", "₹49,998 Ann / ₹0 Perpetual"],
        ["3-Year Total Cost", "₹1,68,000 – ₹3,15,000+", "₹47,994 – ₹59,994", "₹49,999 (Perp) – ₹74,997 (Ann)"],
        ["Internet Cut / Payment Delay", "Campus blackout + Lockout", "100% Offline · Read-Only Mode", "100% Offline LAN · Zero Lockout"],
    ]
    tbl8 = s8.shapes.add_table(5, 4, Inches(0.6), Inches(1.88), Inches(12.133), Inches(3.20)).table
    _style_table(tbl8, [3.05, 2.95, 2.95, 3.183], rows_s8, highlight_row=3, font_size=9.5)

    _card(s8, 0.6, 5.25, 12.133, 1.45, fill=WHITE, border=NAVY)
    _tb(s8, 0.85, 5.38, 11.6, 0.28, "TOP 2 DIRECTOR OBJECTIONS & EXACT REBUTTALS", size=9.8, color=ORANGE_DEEP, bold=True)
    _tb(
        s8, 0.85, 5.68, 11.6, 0.90,
        "• \"We already use Classplus/Teachmint.\" → PrathamOne does not force discarding video apps; it is the financial brain (fees, PDCs, faculty payroll, offline QR attendance) that reaches 100% parents on WhatsApp.\n"
        "• \"Staff will corrupt fee records.\" → View-First Rule 010 keeps every ledger read-only by default; Edit Mode requires role unlock & full audit trail.",
        size=10, color=INK,
    )

    # SLIDE 9: CHANNEL PARTNER & DISTRICT COMMISSION MATRIX
    s9 = prs.slides.add_slide(blank)
    _chrome_bp(
        s9, prs, "08 · Channel Partner & Territory Economics",
        "PIN-Code Exclusive (35%–50% Payout) & District Override (7%)",
        "Synced with https://prathamone.com/partners/ — applies to initial licenses, add-on packs & renewals.",
        9, total, logo_w, svg_part, fallback_png,
    )
    rows_s9 = [
        ["Plan / Modular SKU (Excl. GST)", "Base (35%)", "6–10 Deals/Qtr (45%)", "11+ Deals/Qtr (50%)", "District Override (7%)"],
        ["Campus Core Base (₹9,999 / yr)", "₹3,500", "₹4,500 / deal", "₹5,000 / deal", "₹700 / deal"],
        ["Modular Pack Add-On (₹3,999–₹5,999)", "₹1,400–₹2,100", "₹1,800–₹2,700", "₹2,000–₹3,000", "₹280–₹420"],
        ["Starter Campus Annual (₹14,999)", "₹5,250", "₹6,750 / deal", "₹7,500 / deal", "₹1,050 / deal"],
        ["Starter Campus Perpetual (₹29,999)", "₹10,500", "₹13,500 / deal", "₹15,000 / deal", "₹2,100 / deal"],
        ["Professional Annual (₹24,999)", "₹8,750", "₹11,250 / deal", "₹12,500 / deal", "₹1,750 / deal"],
        ["Professional Perpetual (₹49,999)", "₹17,500", "₹22,500 / deal", "₹25,000 / deal", "₹3,500 / deal"],
    ]
    tbl9 = s9.shapes.add_table(7, 5, Inches(0.6), Inches(1.88), Inches(12.133), Inches(3.95)).table
    _style_table(tbl9, [3.65, 1.95, 2.25, 2.25, 2.033], rows_s9, highlight_row=6, font_size=9.5)
    _card(s9, 0.6, 5.98, 12.133, 0.72, fill=EMERALD_BG, border=EMERALD)
    _tb(
        s9, 0.85, 6.13, 11.6, 0.42,
        "Year-2+ Recurring Wealth: Active PIN-Code Partners earn 15%–20% renewal trail on every annual license & add-on pack, plus 30-day lead lock inside partners.prathamone.com.",
        size=10.5, color=NAVY, bold=True,
    )

    # SLIDE 10: 48-HOUR GO-LIVE & EXECUTION ROADMAP
    s10 = prs.slides.add_slide(blank)
    _chrome_bp(
        s10, prs, "09 · Closing & Rollout Roadmap",
        "48-Hour Rapid Onboarding & Action Plan to Scale Modular Sales",
        "Move prospects from live Wi-Fi-off trial to paid production receipts inside two days.",
        10, total, logo_w, svg_part, fallback_png,
    )
    _card(s10, 0.6, 1.92, 12.133, 4.75, fill=NAVY, border=ORANGE, radius_pt=1.5)
    _tb(s10, 1.0, 2.20, 11.2, 0.35, "EXECUTION CHECKLIST FOR FOUNDER, SALES & CHANNEL PARTNERS", size=10.5, color=RGBColor(246, 186, 134), bold=True)
    roadmap_txt = (
        "1. Lead With Pain, Not Complexity: Pitch Campus Core (₹9,999/yr) + 1 urgent pack (Fees ₹5,999 or CRM ₹3,999) for budget academies.\n"
        "2. Flip at 3 Packs: Whenever a prospect selects 3+ packs (₹25,996+), convert cleanly into Professional Institute (₹24,999/yr — 34% bundle savings).\n"
        "3. Onboard in 48 Hours: Day 1 install v1.202.0 (DPAPI sealed vault) + Day 2 1-click Excel import (/import-export) + PA001-DEMO staff drill.\n"
        "4. Configure Control Plane SKUs: Map Base + Pack 1..5 to signed Ed25519 module.* booleans for zero-visit OTA upsell unlocks.\n"
        "5. Mobilize PIN-Code Partners: Equip regional reps with 35%–50% payout sheets, Wi-Fi-Off live demo scripts & 100% pro-rata upgrade policy."
    )
    _tb(s10, 1.0, 2.72, 11.2, 2.95, roadmap_txt, size=12, color=WHITE)
    _tb(
        s10, 1.0, 5.98, 11.2, 0.40,
        "Sales & Partner Desk: +91 9323 023 007  ·  partners@prathamone.com  ·  https://prathamone.com/pricing/  ·  SmritiSys & AITDL Networks",
        size=10.5, color=RGBColor(200, 204, 232), bold=True,
    )

    prs.save(str(pptx_path))
    fallback_png.unlink(missing_ok=True)


def main() -> None:
    COMMERCIAL_DIR.mkdir(parents=True, exist_ok=True)
    pdf_out = COMMERCIAL_DIR / PDF_NAME
    pptx_out = COMMERCIAL_DIR / PPTX_NAME

    build_blueprint_pdf(pdf_out)
    build_blueprint_pptx(pptx_out)

    print(f"Sales & Pricing Blueprint PDF generated : {pdf_out} ({pdf_out.stat().st_size} bytes)")
    print(f"Sales & Pricing Blueprint PPTX generated: {pptx_out} ({pptx_out.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
