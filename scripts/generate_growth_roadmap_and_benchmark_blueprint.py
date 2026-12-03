#!/usr/bin/env python3
# /**
#  * @file        generate_growth_roadmap_and_benchmark_blueprint.py
#  * @project     PrathamOne Academy Coaching Institute Management System
#  * @module      scripts
#  *
#  * @author      Jawahar R. Mallah
#  * @organization Smritisys & AITDL Networks
#  * @client      Prashant Academy Coaching Institute
#  * @copyright   Copyright (c) 2026 PrathamOne EduOS
#  * @license     Proprietary
#  *
#  * @version     1.203.0
#  * @created     2026-12-03
#  * @updated     2026-12-03
#  *
#  * @description Generates PrathamOne EduOS India Competitive Benchmark & 90-Day Strategic Growth Blueprint (PDF + PPTX).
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
    WHITE,
    _add_svg_picture,
    _card,
    _feature_card,
    _file_b64_uri,
    _rasterize_svg,
    _rect,
    _tb,
)

BLUEPRINT_VERSION = "v1.203.0"
PDF_NAME = f"PrathamOne_EduOS_India_Benchmark_And_90Day_Growth_Blueprint_{BLUEPRINT_VERSION}.pdf"
PPTX_NAME = f"PrathamOne_EduOS_India_Benchmark_And_90Day_Growth_Blueprint_{BLUEPRINT_VERSION}.pptx"


def _chrome_v3(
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
    """Apply consistent v1.203.0 header bar, title block, SVG brand mark, and author footer."""
    _rect(slide, 0, 0, 13.333, 7.5, BG_LIGHT)

    _rect(slide, 0, 0, 13.333, 0.42, NAVY)
    _rect(slide, 0, 0.42, 13.333, 0.04, ORANGE)
    _tb(
        slide,
        0.6,
        0.07,
        8.2,
        0.28,
        f"PRATHAMONE EduOS  ·  India Market Benchmark & 90-Day Growth Blueprint ({BLUEPRINT_VERSION})",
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


def _style_table(
    tbl,
    col_widths: list[float],
    rows: list[list[str]],
    highlight_row: int | None = None,
    font_size: float = 9.3,
) -> None:
    """Apply clean table formatting with navy headers and emerald win-row emphasis."""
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
            p.font.bold = (r_idx == 0) or (c_idx == 0) or (highlight_row is not None and r_idx == highlight_row)
            if r_idx == 0:
                p.font.color.rgb = WHITE
            elif highlight_row is not None and r_idx == highlight_row:
                p.font.color.rgb = EMERALD if c_idx == len(row) - 1 else NAVY
            else:
                p.font.color.rgb = NAVY if c_idx == 0 else INK


def build_pdf_html() -> str:
    """Build the 6-page A4 Strategic Growth & India Competitor Benchmark HTML blueprint."""
    logo_uri = _file_b64_uri(OFFICIAL_LOGO_SVG, "image/svg+xml")

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<title>PrathamOne EduOS {BLUEPRINT_VERSION} &mdash; India Benchmark &amp; 90-Day Growth Blueprint</title>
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
    font-size: 7.4pt;
    font-weight: 800;
    letter-spacing: 0.11em;
    text-transform: uppercase;
  }}
  h1 {{ margin: 0 0 6px; color: #1a1a50; font-size: 18.5pt; line-height: 1.14; letter-spacing: -0.02em; }}
  h2 {{
    margin: 6px 0 5px;
    color: #1a1a50;
    font-size: 11.8pt;
    line-height: 1.2;
    border-left: 4px solid #eb8b3a;
    padding-left: 8px;
  }}
  h3 {{ margin: 0 0 3px; color: #1a1a50; font-size: 9.3pt; }}
  p {{ margin: 0 0 5px; color: #343652; }}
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
    margin-bottom: 7px;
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
  .stat-num {{ display: block; font-size: 13pt; font-weight: 800; color: #1a1a50; }}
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
  table {{ width: 100%; border-collapse: collapse; margin: 4px 0 8px; font-size: 7.5pt; }}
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
    padding: 7px 10px;
    font-size: 7.8pt;
    margin: 5px 0;
  }}
  ul.compact {{ margin: 3px 0 0; padding-left: 14px; }}
  ul.compact li {{ margin-bottom: 2.5px; font-size: 7.7pt; }}
  code {{
    background: #eef0f7;
    color: #1a1a50;
    padding: 1px 4px;
    border-radius: 4px;
    font-size: 7.2pt;
    font-family: Consolas, monospace;
  }}
</style>
</head>
<body>

<!-- PAGE 1: EXECUTIVE SCORECARD & STRATEGIC BASELINE -->
<section class="page">
  <div class="hero">
    <div class="logo-pill"><img src="{logo_uri}" alt="PrathamOne EduOS" /></div>
    <p class="eyebrow" style="color:#f6ba86;">Executive Strategy &amp; Competitive Benchmark &middot; {BLUEPRINT_VERSION}</p>
    <h1>India Competitive Rating &amp; 90-Day Strategic Growth Blueprint</h1>
    <p>An objective benchmark of <strong>PrathamOne EduOS {BLUEPRINT_VERSION}</strong> (with Zero-Plaintext DPAPI Sealed DB Vault &amp; Modular Licensing) against leading Indian coaching platforms, alongside the exact 90-day engineering and Go-To-Market roadmap to move from <strong>8.6 / 10</strong> to <strong>9.4 / 10</strong>.</p>
    <div class="pill-row">
      <span class="pill accent">Current Score: 8.6 / 10</span>
      <span class="pill">90-Day Target: 9.4 / 10</span>
      <span class="pill">Live Baseline: v1.203.0 Signed</span>
      <span class="pill">3 High-ROI Product Tracks</span>
    </div>
  </div>

  <div class="stat-row">
    <div class="stat-box"><span class="stat-num">9.5 / 10</span><span class="stat-label">Offline Reliability &amp; DB Vault Security</span></div>
    <div class="stat-box"><span class="stat-num">9.2 / 10</span><span class="stat-label">3-Year TCO (Save &#8377;1.5L&ndash;2.4L)</span></div>
    <div class="stat-box"><span class="stat-num">6.5 / 10</span><span class="stat-label">Mobile Parent Reach (Gap #1)</span></div>
    <div class="stat-box"><span class="stat-num">7.0 / 10</span><span class="stat-label">Multi-Branch Cloud Sync (Gap #2)</span></div>
  </div>

  <h2>1. Executive Verdict: Where PrathamOne Leads vs Where Gaps Remain</h2>
  <div class="grid-2">
    <div class="card green-left">
      <div class="card-tag">Category Leader Today (9.2&ndash;9.5 / 10)</div>
      <h3>Campus Financial Control &amp; Data Sovereignty</h3>
      <p style="font-size:7.8pt;">Zero Indian SME coaching ERP matches PrathamOne&rsquo;s security and offline depth: DPAPI <code>vault.dpapi</code> + PostgreSQL <code>scram-sha-256</code> + 53 Cython <code>.pyd</code> binaries + View-First Rule 010 + CodeX masking + deterministic fee/payroll ledgers inside a signed desktop binary at &#8377;24,999/yr unlimited.</p>
    </div>
    <div class="card accent-left">
      <div class="card-tag">Primary Score Ceiling (6.5&ndash;7.5 / 10)</div>
      <h3>Off-Campus Parent Access &amp; Chain Rollups</h3>
      <p style="font-size:7.8pt;">Cloud-native rivals (Classplus, TuitionDesk, Fedena) currently score higher on <strong>off-campus parent mobile access</strong>, <strong>multi-city owner dashboards</strong>, and <strong>30-second SaaS browser signups</strong>. Closing those three gaps cleanly pushes PrathamOne to <strong>9.4 / 10</strong>.</p>
    </div>
  </div>

  <h2>2. Week-1 Immediate Unblock Checklist (Zero Code Drift)</h2>
  <table>
    <thead>
      <tr>
        <th style="width:18%;">Priority Action</th>
        <th style="width:36%;">Exact Artifact / Target</th>
        <th style="width:24%;">Owner &amp; Trigger</th>
        <th style="width:22%;">Business Impact</th>
      </tr>
    </thead>
    <tbody>
      <tr class="row-win">
        <td><strong>1. Merge Control Plane PR #18</strong></td>
        <td><code>smritisystems/smritisys-website#18</code> (<code>0038_prathamone_commercial_editions.sql</code> + <code>ws</code> advisory fix)</td>
        <td>Repo Admin merges &amp; runs <code>deploy-d1-operations.yml</code></td>
        <td>Enables automated Starter vs Pro SKU minting on <code>smritisys.com</code></td>
      </tr>
      <tr>
        <td><strong>2. In-App Upgrade Matrix UI</strong></td>
        <td>Enhance <code>/license-activation</code> (<code>LicenseActivation.tsx</code>) to display live active vs locked packs + upgrade button</td>
        <td>Frontend Engineering (Week 1)</td>
        <td>Turns Starter &amp; <code>MODULE_LOCKED</code> clicks into immediate self-serve upsells</td>
      </tr>
      <tr>
        <td><strong>3. Dual-Target Hosted CI</strong></td>
        <td>Wire <code>npm run build:hygiene</code> &amp; clean Postgres test env inside <code>verify_market_readiness.py --target hosted</code></td>
        <td>Release / QA Engineering (Week 1)</td>
        <td>Enforces Rule 017 green parity across both Desktop and Hosted builds</td>
      </tr>
    </tbody>
  </table>
</section>

<!-- PAGE 2: INDIA COMPETITOR BENCHMARK MATRIX -->
<section class="page">
  <p class="eyebrow">Page 2 &middot; Live 2025&ndash;2026 Market Comparison</p>
  <h2>3. India Coaching Software Competitive Benchmark Scorecard</h2>
  <p>Evaluated against actual Indian market pricing and product architectures (verified December 2026).</p>

  <table>
    <thead>
      <tr>
        <th style="width:17%;">Dimension</th>
        <th style="width:20%;">PrathamOne EduOS (v1.203.0)</th>
        <th style="width:16%;">Classplus</th>
        <th style="width:15%;">Teachmint</th>
        <th style="width:16%;">Fedena / MyClassCampus</th>
        <th style="width:16%;">TuitionDesk / Local CRM</th>
      </tr>
    </thead>
    <tbody>
      <tr>
        <td><strong>Pricing Model (India)</strong></td>
        <td><strong>&#8377;14,999 Starter / &#8377;24,999 Pro (yr)</strong> or &#8377;49,999 Perp</td>
        <td>&#8377;29,999 (1 yr) / &#8377;39,999 (2 yrs) + app add-ons</td>
        <td>Quote-based or hardware-tied (&#8377;1L&ndash;2L+ Teachmint X)</td>
        <td>Fedena: &#8377;50k&ndash;1.5L+/yr; MCC: &#8377;100&ndash;200/student/yr</td>
        <td>Free (&le;10 students) to &#8377;99&ndash;1,499+/mo tiers</td>
      </tr>
      <tr class="row-win">
        <td><strong>Offline / Internet Cut</strong></td>
        <td><strong>9.5 / 10:</strong> Runs 100% offline on Campus PC + Wi-Fi LAN</td>
        <td>3.0 / 10: Total cloud blackout when internet drops</td>
        <td>5.0 / 10: Hardware works locally; cloud LMS needs web</td>
        <td>4.0 / 10: Browser SaaS stalls without internet</td>
        <td>4.0 / 10: Cloud/mobile SaaS dependent</td>
      </tr>
      <tr class="row-win">
        <td><strong>Data Security &amp; Privacy</strong></td>
        <td><strong>9.5 / 10:</strong> DPAPI vault, SCRAM, .pyd, View-First, CodeX</td>
        <td>6.0 / 10: Vendor cloud; student phones hosted externally</td>
        <td>6.5 / 10: Standard cloud SaaS tenant</td>
        <td>6.5 / 10: Multi-tenant shared cloud DB</td>
        <td>5.5 / 10: Standard lightweight SMB SaaS</td>
      </tr>
      <tr>
        <td><strong>Fee &amp; Payroll Depth</strong></td>
        <td><strong>9.2 / 10:</strong> Installments, PDC, immutable receipts, faculty vouchers</td>
        <td>5.5 / 10: Built for online course sales + PG cut</td>
        <td>6.5 / 10: School fee tracking; lighter coaching payroll</td>
        <td>8.2 / 10: Strong school ERP accounting modules</td>
        <td>7.5 / 10: Good partial fee tracking for small tutors</td>
      </tr>
      <tr>
        <td><strong>Smart Classroom Tools</strong></td>
        <td><strong>8.7 / 10:</strong> Built-in vector EduBoard + Video Studio + Library</td>
        <td>7.5 / 10: Live video classes &amp; encrypted streaming</td>
        <td>9.0 / 10: Native interactive flat-panel OS (costly HW)</td>
        <td>5.5 / 10: ERP focus, minimal classroom canvas</td>
        <td>4.0 / 10: Admin/fee focus only</td>
      </tr>
      <tr>
        <td><strong>Parent Mobile App</strong></td>
        <td><strong>6.5 / 10:</strong> LAN Student Portal + WhatsApp alerts (Gap #1)</td>
        <td><strong>9.5 / 10:</strong> White-label iOS &amp; Android Play Store app</td>
        <td>8.5 / 10: Mature mobile app ecosystem</td>
        <td>8.0 / 10: White-label parent app (extra cost)</td>
        <td>7.5 / 10: Mobile-first notification flow</td>
      </tr>
      <tr class="row-win">
        <td><strong>Weighted Score (/10)</strong></td>
        <td><strong>8.6 / 10 (Campus Control Leader)</strong></td>
        <td><strong>7.6 / 10</strong> (Online Course Leader)</td>
        <td><strong>7.5 / 10</strong> (Smart-Panel Leader)</td>
        <td><strong>7.4 / 10</strong> (School ERP)</td>
        <td><strong>7.1 / 10</strong> (Micro-Tutor App)</td>
      </tr>
    </tbody>
  </table>

  <h2>4. Strategic Positioning: Never Fight the Wrong Battle</h2>
  <div class="callout">
    <strong>Core GTM Insight:</strong> Do <em>not</em> pitch PrathamOne EduOS as a YouTuber Play-Store app replacement against Classplus. Pitch PrathamOne as the <strong>Campus Financial, Payroll &amp; Privacy Brain</strong> that replaces messy Excel/Tally counters, eliminates &#8377;1.5L&ndash;2.4L in cloud rent, and prevents staff or competitors from poaching student phone numbers.
  </div>
</section>

<!-- PAGE 3: HONEST GAPS & PRODUCT ROADMAP TO 9.4/10 -->
<section class="page">
  <p class="eyebrow">Page 3 &middot; Engineering Roadmap (Days 1&ndash;90)</p>
  <h2>5. Closing the 3 Competitive Gaps (Raising Score from 8.6 &rarr; 9.4 / 10)</h2>
  <p>We do <strong>not</strong> need to sacrifice offline sovereignty to neutralize cloud SaaS competitors. Build three thin, privacy-preserving edge layers on top of PrathamOne&rsquo;s existing local database:</p>

  <div class="grid-3">
    <div class="card white accent-left">
      <div class="card-tag">Track A &middot; Close Gap #1 (6.5 &rarr; 9.0)</div>
      <h3>WhatsApp &amp; Mobile Snapshot Relay</h3>
      <ul class="compact">
        <li><strong>Problem:</strong> Parents at home cannot open campus-only LAN Student Portal.</li>
        <li><strong>Solution:</strong> Publish signed, expiring mobile web snapshot links (receipt PDF, attendance calendar, report card) dispatched over WhatsApp.</li>
        <li><strong>Why It Beats Apps:</strong> Zero Play Store fee, zero parent app install friction, raw student list stays local.</li>
      </ul>
    </div>
    <div class="card white navy-left">
      <div class="card-tag">Track B &middot; Close Gap #2 (7.0 &rarr; 9.0)</div>
      <h3>Multi-Branch Director Cloud Rollup</h3>
      <ul class="compact">
        <li><strong>Problem:</strong> 3&ndash;15 branch owners want central fee/admission telemetry on their phone.</li>
        <li><strong>Solution:</strong> Leverage <code>APP_RUNTIME_TARGET=hosted</code> as a central aggregator receiving encrypted nightly branch KPI digests.</li>
        <li><strong>Revenue Unlock:</strong> Unlocks &#8377;75,000&ndash;&#8377;2,00,000/yr Enterprise Network contracts.</li>
      </ul>
    </div>
    <div class="card white green-left">
      <div class="card-tag">Track C &middot; Close Gap #3 (7.5 &rarr; 9.0)</div>
      <h3>5-Min LAN QR &amp; In-App Plan UI</h3>
      <ul class="compact">
        <li><strong>Problem:</strong> Extra laptops need LAN HTTPS setup &amp; locked modules need visual plan comparison.</li>
        <li><strong>Solution:</strong> Add 1-click LAN QR + cert card in setup wizard AND live Starter-vs-Pro comparison table inside <code>/license-activation</code>.</li>
        <li><strong>Outcome:</strong> Cuts onboarding support calls by &gt;50% and lifts self-serve upgrades.</li>
      </ul>
    </div>
  </div>

  <h2>6. Score Impact Projection Across 90 Days</h2>
  <table>
    <thead>
      <tr>
        <th style="width:28%;">Capability Category</th>
        <th style="width:16%;">Current (v1.203.0)</th>
        <th style="width:18%;">After Days 1&ndash;30 (Quick Wins)</th>
        <th style="width:18%;">After Days 31&ndash;90 (Tracks A+B)</th>
        <th style="width:20%;">Competitive Result</th>
      </tr>
    </thead>
    <tbody>
      <tr><td><strong>Security &amp; Offline Sovereignty</strong></td><td>9.5 / 10</td><td>9.5 / 10</td><td><strong>9.6 / 10</strong></td><td>Unmatched across India</td></tr>
      <tr><td><strong>Packaging &amp; Upgrade Flow</strong></td><td>7.8 / 10</td><td><strong>9.0 / 10</strong> (PR #18 + In-App UI)</td><td><strong>9.4 / 10</strong> (Automated renewals)</td><td>Matches top SaaS self-serve UX</td></tr>
      <tr><td><strong>Parent &amp; Student Reach</strong></td><td>6.5 / 10</td><td>7.2 / 10</td><td><strong>9.0 / 10</strong> (WhatsApp Portal Links)</td><td>Neutralizes Classplus mobile edge</td></tr>
      <tr><td><strong>Multi-Branch Enterprise Sync</strong></td><td>7.0 / 10</td><td>7.5 / 10</td><td><strong>9.0 / 10</strong> (Hosted Branch Rollup)</td><td>Competes directly with Entab/Fedena</td></tr>
      <tr class="row-win"><td><strong>Overall Market Rating</strong></td><td><strong>8.6 / 10</strong></td><td><strong>8.9 / 10</strong></td><td><strong>9.4 / 10</strong></td><td><strong>Clear #1 Physical/Hybrid Coaching OS</strong></td></tr>
    </tbody>
  </table>
</section>

<!-- PAGE 4: PRICING DISCIPLINE & PACKAGING ARCHITECTURE -->
<section class="page">
  <p class="eyebrow">Page 4 &middot; Refined Commercial Packaging Strategy</p>
  <h2>7. Pricing Recommendations: Simplify Field Selling, Automate Upgrades</h2>
  <p>Market analysis confirms that over-fragmenting into 6 tiny &#8377;3,999 packs hurts field velocity and partner economics. Standardize on <strong>3 clean field packages</strong> + <strong>3 post-sale expansion packs</strong>:</p>

  <table>
    <thead>
      <tr>
        <th style="width:22%;">Recommended SKU Tier</th>
        <th style="width:16%;">List Price (Excl. GST)</th>
        <th style="width:28%;">Exact Included Entitlement Scope</th>
        <th style="width:18%;">Sales Channel Rule</th>
        <th style="width:16%;">Upgrade Trigger</th>
      </tr>
    </thead>
    <tbody>
      <tr>
        <td><strong>Campus Core</strong><br /><span class="badge">Self-Serve Online Only</span></td>
        <td><strong>&#8377;9,999 / yr</strong><br />&#8377;19,999 Perp</td>
        <td>&le;150 students, 1 PC: Core Master, Academics, Staff RBAC, Backups</td>
        <td>Website checkout only (no field visits)</td>
        <td>Hits 150 students or needs Fees/CRM</td>
      </tr>
      <tr>
        <td><strong>Starter Campus</strong><br /><span class="badge orange">Field Entry Floor</span></td>
        <td><strong>&#8377;14,999 / yr</strong><br />&#8377;29,999 Perp</td>
        <td>&le;250 students, 1 PC: Core + Admissions CRM + Fees/Receipts + Attendance</td>
        <td><strong>Minimum partner field ticket (&#8377;5,250&ndash;7,500 payout)</strong></td>
        <td>Exceeds 250 students or needs LAN / Payroll</td>
      </tr>
      <tr class="row-win">
        <td><strong>Professional Institute</strong><br /><span class="badge green">Flagship Anchor (34% Off)</span></td>
        <td><strong>&#8377;24,999 / yr</strong><br />&#8377;49,999 Perp</td>
        <td><strong>Unlimited students + LAN HTTPS + All 33 Modules</strong> (Exams, Payroll, EduBoard, Library, CodeX)</td>
        <td>Primary pitch for all 150+ student coaching hubs</td>
        <td>Expansion to Branch #2+ or Perpetual buyout</td>
      </tr>
      <tr>
        <td><strong>3 Expansion Packs</strong><br /><span class="badge">Starter Add-On Upsells</span></td>
        <td><strong>+&#8377;4,999&ndash;5,999/yr</strong></td>
        <td>1) Exams + Faculty Payroll (&#8377;5,999) &middot; 2) EduBoard + LMS (&#8377;4,999) &middot; 3) LAN Booster (&#8377;2,999)</td>
        <td>OTA upgrade inside <code>/license-activation</code> (Pro-Rata Credit)</td>
        <td>Selecting 2+ add-ons auto-flips to Pro &#8377;24,999</td>
      </tr>
      <tr>
        <td><strong>Enterprise Network</strong></td>
        <td><strong>&#8377;75,000+/yr</strong></td>
        <td>Multi-branch central rollup, off-campus vault replication, biometrics &amp; 4-hr SLA</td>
        <td>Direct HQ Engineering + District Distributor</td>
        <td>Annual branch count expansion</td>
      </tr>
    </tbody>
  </table>

  <div class="callout-navy">
    <strong>Why This Beats TuitionDesk &amp; Classplus Simultaneously:</strong> TuitionDesk attracts micro-tutors (&lt;50 students) with &#8377;99&ndash;&#8377;999/mo cloud apps, while Classplus takes &#8377;29,999/yr+. PrathamOne dominates the <strong>100&ndash;2,000 student profitable core</strong> by landing at &#8377;14,999 Starter and flipping cleanly to &#8377;24,999 Unlimited Professional.
  </div>
</section>

<!-- PAGE 5: REGIONAL GTM & CHANNEL PARTNER ROLLOUT -->
<section class="page">
  <p class="eyebrow">Page 5 &middot; Pan-India Regional Growth &amp; Channel Execution</p>
  <h2>8. Target City Wave &amp; PIN-Code Channel Acceleration</h2>
  <div class="grid-2">
    <div class="card white navy-left">
      <div class="card-tag">Wave 1 &amp; Wave 2 Hub Strategy</div>
      <h3>Where to Win Fast Without Heavy Brand Ad Spend</h3>
      <ul class="compact">
        <li><strong>Wave 1 (Days 1&ndash;45) &mdash; Tier 2 Regional Powerhouses:</strong> Pune, Nashik, Nagpur, Surat, Indore, Jaipur, Patna, Lucknow. High concentration of 150&ndash;800 student boards &amp; CET coaching institutes suffering Excel/Tally fee leakage.</li>
        <li><strong>Wave 2 (Days 45&ndash;90) &mdash; Competitive Exam Mega Hubs:</strong> Kota, Sikar, Hyderabad, Delhi-NCR, Chandigarh. Lead with Teacher Session Payroll (<code>SES-YYYYMM</code> vouchers), negative-marking rank sheets &amp; DPAPI lead-theft protection.</li>
      </ul>
    </div>
    <div class="card white accent-left">
      <div class="card-tag">Partner Economics Optimization</div>
      <h3>3 Rules to Activate High-Velocity PIN Partners</h3>
      <ul class="compact">
        <li><strong>PIN-Code Exclusivity Proof:</strong> Show live PIN-vacancy lookup + 30-day deal lock inside <code>partners.prathamone.com</code>.</li>
        <li><strong>Bundle Sales Kits:</strong> Arm partners with the 15-min Wi-Fi-Off live script + <code>PA001-DEMO</code> pre-seeded dataset + v1.203.0 Authenticode proof.</li>
        <li><strong>6-Deal Quarterly Sprint:</strong> Highlight that deal #6 triggers retroactive <strong>+10% bonus (45% payout)</strong> across ALL deals in that quarter &mdash; turning &#8377;8,750/deal into &#8377;11,250/deal!</li>
      </ul>
    </div>
  </div>

  <h2>9. High-Converting Sales Triggers for Existing Installs &amp; Trials</h2>
  <table>
    <thead>
      <tr>
        <th style="width:22%;">Customer Signal</th>
        <th style="width:26%;">Exact Automated / Partner Action</th>
        <th style="width:26%;">Recommended Offer</th>
        <th style="width:26%;">Expected Revenue Lift</th>
      </tr>
    </thead>
    <tbody>
      <tr>
        <td><strong>Trial Day 21 (Active Usage)</strong></td>
        <td>Check <code>students &gt; 60</code> or receipts printed; partner books 10-min closing check-in</td>
        <td>Starter Annual (&#8377;14,999) or Pro Annual (&#8377;24,999)</td>
        <td>Prevents silent Day-30 drop to Evaluation Mode</td>
      </tr>
      <tr>
        <td><strong>Clicks Locked Module (<code>423</code>)</strong></td>
        <td>UI renders <code>MODULE_LOCKED</code> Upgrade Card with pro-rata difference</td>
        <td>Pro-Rata Pack Add-on or 34% Off Pro Suite Flip</td>
        <td>Converts &#8377;14,999 Starter buyers to &#8377;24,999 Pro</td>
      </tr>
      <tr>
        <td><strong>Approaching 250 Student Cap</strong></td>
        <td>Quota warning triggers WhatsApp outreach before admission season peak</td>
        <td>1-Click Upgrade to Unlimited Professional (&#8377;24,999)</td>
        <td>+&#8377;10,000 ARR expansion with zero new CAC</td>
      </tr>
      <tr>
        <td><strong>Month-11 Annual Renewal</strong></td>
        <td>Highlight 3-Year Perpetual savings (&#8377;49,999 once vs &#8377;24,999/yr)</td>
        <td>Perpetual Buyout (&#8377;49,999) + Complimentary LAN checkup</td>
        <td>2&times; cash inflow upfront + permanent lock-in</td>
      </tr>
    </tbody>
  </table>
</section>

<!-- PAGE 6: 90-DAY MASTER EXECUTION ROADMAP & KPI TARGETS -->
<section class="page">
  <p class="eyebrow">Page 6 &middot; 90-Day Milestone Execution Matrix</p>
  <h2>10. Sequenced 90-Day Master Plan (Engineering, GTM &amp; Ops)</h2>
  <table>
    <thead>
      <tr>
        <th style="width:14%;">Window</th>
        <th style="width:28%;">Engineering &amp; Infrastructure</th>
        <th style="width:30%;">Commercial &amp; Channel GTM</th>
        <th style="width:28%;">Exit Success Criteria</th>
      </tr>
    </thead>
    <tbody>
      <tr class="row-win">
        <td><strong>Days 1&ndash;15</strong><br />Stabilize &amp; Unlock</td>
        <td>Merge <code>smritisys-website</code> PR #18 &amp; apply D1 <code>0038</code>; fix <code>--target hosted</code> hygiene + CI DB config</td>
        <td>Train PIN-Code Partners on Module-Wise Sales Blueprint (PDF/PPTX); update <code>prathamone.com/pricing/</code> FAQ</td>
        <td>Starter vs Pro keys mint cleanly via <code>smritisys.com</code>; both <code>desktop</code> &amp; <code>hosted</code> pass</td>
      </tr>
      <tr>
        <td><strong>Days 16&ndash;45</strong><br />Conversion Boosters</td>
        <td>Ship In-App Plan Matrix inside <code>/license-activation</code> + 1-Click Campus Wi-Fi LAN QR setup wizard</td>
        <td>Wave-1 Tier-2 city partner drives (Pune, Nashik, Nagpur, Surat, Indore) pitching &#8377;14,999 Starter &rarr; &#8377;24,999 Pro</td>
        <td>First modular Starter-to-Pro OTA upgrade completed cleanly without reinstall</td>
      </tr>
      <tr>
        <td><strong>Days 46&ndash;75</strong><br />Parent &amp; Cloud Bridge</td>
        <td>Build tokenized Parent Mobile Web Snapshot + WhatsApp receipt/result dispatch relay</td>
        <td>Win Classplus/TuitionDesk skeptics needing off-campus parent updates without buying mobile apps</td>
        <td>Score improves from <strong>8.6 &rarr; 9.1 / 10</strong>; &lt;2% churn on renewals</td>
      </tr>
      <tr>
        <td><strong>Days 76&ndash;90</strong><br />Enterprise Scale</td>
        <td>Launch Encrypted Nightly Branch Summary Sync into <code>APP_RUNTIME_TARGET=hosted</code> Owner Hub</td>
        <td>Close multi-branch franchise deals (3&ndash;10 branches) in Kota, Hyderabad &amp; Delhi-NCR at &#8377;75,000+/yr</td>
        <td><strong>9.4 / 10 product parity</strong>; repeatable Enterprise + Channel revenue engine</td>
      </tr>
    </tbody>
  </table>

  <div class="card" style="background:#1a1a50;color:#ffffff;border:none;margin-top:12px;padding:14px 16px;">
    <p class="eyebrow" style="color:#f6ba86;margin-bottom:4px;">Governance &amp; Strategic Ownership</p>
    <h3 style="color:#ffffff;font-size:12.8pt;margin-bottom:6px;">Execute Disciplined Offline-First Growth Across India</h3>
    <p style="color:#d8daee;font-size:8.4pt;margin-bottom:6px;">
      <strong>Current Live Baseline:</strong> PrathamOne EduOS <code>{BLUEPRINT_VERSION}</code> (Authenticode Signed, Zero-Plaintext DPAPI Vault, Module-Gated API &amp; UI)<br />
      <strong>Author &amp; System Architect:</strong> Jawahar R. Mallah &middot; <strong>Founder &amp; Managing Director:</strong> Pushpa M &middot; <strong>SmritiSys &amp; AITDL Networks</strong><br />
      <strong>Portal &amp; Partner Desk:</strong> https://prathamone.com/ &middot; +91 9323 023 007 &middot; partners@prathamone.com
    </p>
  </div>
</section>

</body>
</html>
"""


def build_pdf(pdf_path: Path) -> None:
    """Render the 6-page growth & benchmark HTML blueprint into branded A4 PDF."""
    html = build_pdf_html()
    temp_pdf = pdf_path.with_suffix(".raw.pdf")
    mark_uri = _file_b64_uri(OFFICIAL_MARK_SVG, "image/svg+xml")
    mark_img = f'<img src="{mark_uri}" style="height:12px;width:auto;vertical-align:-2px;margin-right:6px;" />'

    header_html = f"""
    <div style="width:100%;font-family:'Segoe UI',sans-serif;font-size:7.5pt;color:#60627a;
                padding:0 14mm 4px 14mm;border-bottom:1px solid #e1e2ec;
                display:flex;justify-content:space-between;align-items:center;">
      <span style="display:flex;align-items:center;">{mark_img}<strong style="color:#1a1a50;">PrathamOne EduOS</strong>&nbsp;&middot; India Benchmark &amp; 90-Day Growth Blueprint ({BLUEPRINT_VERSION})</span>
      <span style="color:#eb8b3a;font-weight:700;">8.6 &rarr; 9.4 / 10 Roadmap &middot; prathamone.com</span>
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
            margin={"top": "19mm", "bottom": "18mm", "left": "13mm", "right": "13mm"},
        )
        browser.close()

    doc = fitz.open(str(temp_pdf))
    doc.set_metadata(
        {
            "title": f"PrathamOne EduOS {BLUEPRINT_VERSION} — India Competitive Benchmark & 90-Day Growth Blueprint",
            "author": "Jawahar R. Mallah (SmritiSys & AITDL Networks)",
            "subject": "Competitive rating vs Indian coaching platforms, 90-day product roadmap, and regional GTM execution",
            "keywords": "PrathamOne EduOS, Classplus, Teachmint, Fedena, Coaching ERP Benchmark, 90-Day Roadmap",
            "creator": "SmritiSys & AITDL Networks (https://prathamone.com/)",
        }
    )
    doc.save(str(pdf_path))
    doc.close()
    temp_pdf.unlink(missing_ok=True)


def build_pptx(pptx_path: Path) -> None:
    """Generate a 10-slide widescreen PPTX executive deck covering India benchmarking and 90-day roadmap."""
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    prs.core_properties.title = f"PrathamOne EduOS {BLUEPRINT_VERSION} — India Benchmark & 90-Day Growth Blueprint"
    prs.core_properties.author = "Jawahar R. Mallah"
    prs.core_properties.subject = "Market positioning vs Indian coaching software and 90-day engineering & GTM roadmap"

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
        f"PRATHAMONE EduOS  ·  INDIA COMPETITIVE BENCHMARK & GROWTH BLUEPRINT ({BLUEPRINT_VERSION})",
        size=9, color=WHITE, bold=True, anchor=MSO_ANCHOR.MIDDLE,
    )
    _tb(
        s1, 9.0, 0.07, 3.73, 0.28,
        "SmritiSys & AITDL Networks  ·  prathamone.com",
        size=9, color=RGBColor(246, 186, 134), bold=True, align=PP_ALIGN.RIGHT, anchor=MSO_ANCHOR.MIDDLE,
    )
    _card(s1, 0.6, 0.72, 12.133, 6.02, fill=WHITE, border=ORANGE, radius_pt=1.5)
    _add_svg_picture(s1, prs, svg_part, fallback_png, 1.0, 1.08, 3.6)
    _tb(s1, 1.0, 2.05, 11.2, 0.30, "CURRENT RATING: 8.6 / 10  ·  90-DAY TARGET: 9.4 / 10  ·  INDIA COACHING MARKET", size=10.5, color=ORANGE_DEEP, bold=True)
    _tb(s1, 1.0, 2.40, 11.0, 1.25, "India Market Benchmark &\n90-Day Strategic Growth Blueprint", size=30, color=NAVY, bold=True)
    _tb(
        s1, 1.0, 3.88, 11.0, 1.05,
        "Honest benchmark against Classplus, Teachmint, Fedena, MyClassCampus & TuitionDesk — plus the exact technical, pricing, and channel roadmap to capture Tier-2/3 & Enterprise coaching hubs.",
        size=13, color=MUTED,
    )
    _card(s1, 1.0, 5.32, 11.3, 0.98, fill=NAVY_SOFT, border=NAVY)
    _tb(
        s1, 1.25, 5.48, 10.8, 0.66,
        f"Prepared by Jawahar R. Mallah (System Architect)  |  Leadership: Pushpa M (MD)  |  SmritiSys & AITDL Networks  |  Baseline {BLUEPRINT_VERSION}",
        size=10.5, color=NAVY, bold=True,
    )

    # SLIDE 2: EXECUTIVE SCORECARD SUMMARY
    s2 = prs.slides.add_slide(blank)
    _chrome_v3(
        s2, prs, "01 · Executive Rating Overview",
        "PrathamOne EduOS Scores 8.6 / 10 Today — With Clear Path to 9.4 / 10",
        "Unmatched offline & DB vault security; only 3 off-campus cloud/onboarding gaps constrain the score.",
        2, total, logo_w, svg_part, fallback_png,
    )
    _feature_card(
        s2, 0.6, 1.92, 3.85, 3.35,
        "9.5 / 10 · #1 In India",
        "Security & Offline Sovereignty",
        "DPAPI vault.dpapi, SCRAM-SHA-256, 53 compiled .pyd binaries, Authenticode signing, View-First Rule 010 & offline LAN HTTPS.",
        EMERALD, bg=EMERALD_BG,
    )
    _feature_card(
        s2, 4.74, 1.92, 3.85, 3.35,
        "9.2 / 10 · 3-Yr ROI Leader",
        "Coaching Depth & TCO",
        "9-tab CRM, Fee/PDC ledger, Faculty Payroll vouchers, QR attendance, Exams & EduBoard at ₹24,999/yr (saves ₹1.5L–2.4L+ vs SaaS).",
        NAVY,
    )
    _feature_card(
        s2, 8.88, 1.92, 3.85, 3.35,
        "6.5–7.5 / 10 · Closing Next",
        "3 Fixable Market Gaps",
        "1) Off-campus parent mobile links, 2) Multi-branch hosted rollup dashboard, 3) 5-min QR LAN setup & in-app plan upgrade matrix.",
        ORANGE,
    )
    _card(s2, 0.6, 5.50, 12.133, 1.12, fill=NAVY, border=ORANGE)
    _tb(
        s2, 0.88, 5.75, 11.5, 0.62,
        "Bottom Line: PrathamOne is already India's strongest campus-first operating OS for 100–2,000 student institutes. Closing the 3 cloud-bridge gaps takes overall market score to 9.4 / 10.",
        size=11.5, color=WHITE, bold=True,
    )

    # SLIDE 3: INDIA COMPETITOR BENCHMARK TABLE
    s3 = prs.slides.add_slide(blank)
    _chrome_v3(
        s3, prs, "02 · Competitor Benchmark Matrix",
        "Head-to-Head vs Classplus, Teachmint, Fedena, MyClassCampus & TuitionDesk",
        "Benchmarked against verified 2025–2026 Indian coaching market pricing and deployment models.",
        3, total, logo_w, svg_part, fallback_png,
    )
    rows_s3 = [
        ["Platform", "Pricing Model (India)", "Offline / LAN", "Security & Lead Privacy", "Strength / Weak Spot", "Rating"],
        ["PrathamOne EduOS", "₹14,999–24,999/yr (₹49,999 Perp)", "9.5 / 10 (100% Native)", "9.5 / 10 (DPAPI + SCRAM)", "Campus Brain / Parent mobile link next", "8.6 / 10"],
        ["Classplus", "₹29,999 (1y) / ₹39,999 (2y)", "3.0 / 10 (Cloud only)", "6.0 / 10 (Vendor cloud)", "Mobile course app / No campus payroll", "7.6 / 10"],
        ["Teachmint", "₹1L–2L+ HW / Enterprise Quote", "5.0 / 10 (Panel HW)", "6.5 / 10 (Cloud LMS)", "Teachmint X panels / High hardware lock", "7.5 / 10"],
        ["Fedena / MCC", "₹50k–1.5L/yr or ₹100–200/stu/yr", "4.0 / 10 (Web SaaS)", "6.5 / 10 (Shared SaaS)", "School ERP breadth / Costly at scale", "7.4 / 10"],
        ["TuitionDesk", "₹0 (≤10 stu) to ₹1,499/mo", "4.0 / 10 (Cloud SaaS)", "5.5 / 10 (Light SaaS)", "Solo tutor fees / Lacks ERP + EduBoard", "7.1 / 10"],
    ]
    tbl3 = s3.shapes.add_table(6, 6, Inches(0.6), Inches(1.88), Inches(12.133), Inches(4.15)).table
    _style_table(tbl3, [2.05, 2.35, 1.75, 2.15, 2.75, 1.083], rows_s3, highlight_row=1, font_size=9.1)
    _card(s3, 0.6, 6.18, 12.133, 0.55, fill=AMBER_BG, border=ORANGE)
    _tb(s3, 0.85, 6.29, 11.6, 0.32, "Positioning Rule: Don't fight Classplus on YouTuber course apps. Win 100–2,000 student academies on fees, payroll, privacy & ₹2L TCO savings.", size=10.5, color=NAVY, bold=True)

    # SLIDE 4: IMMEDIATE WEEK-1 UNBLOCK PRIORITIES
    s4 = prs.slides.add_slide(blank)
    _chrome_v3(
        s4, prs, "03 · Immediate Priorities (Days 1–7)",
        "Three Urgent Operational Actions Before Scaling Field Campaigns",
        "Unblock automated SKU issuance, self-serve upgrade UI, and hosted CI test parity.",
        4, total, logo_w, svg_part, fallback_png,
    )
    _feature_card(
        s4, 0.6, 1.92, 3.85, 3.40,
        "Action 01 · Control Plane",
        "Merge smritisys-website PR #18",
        "Resolve transitive ws advisory, merge PR #18, and run deploy-d1-operations.yml (confirm_production=true) so Starter/Pro/Enterprise SKUs auto-mint.",
        ORANGE,
    )
    _feature_card(
        s4, 4.74, 1.92, 3.85, 3.40,
        "Action 02 · Frontend UX",
        "In-App Module Matrix UI",
        "Upgrade /license-activation (LicenseActivation.tsx) to show live Active vs Locked modules + 1-click Pro upgrade request / WhatsApp CTA.",
        NAVY,
    )
    _feature_card(
        s4, 8.88, 1.92, 3.85, 3.40,
        "Action 03 · Dual-Target CI",
        "Sync --target hosted Checks",
        "Wire build:hygiene and clean Postgres staging credentials inside verify_market_readiness.py --target hosted per Rule 017 governance.",
        EMERALD,
    )
    _card(s4, 0.6, 5.55, 12.133, 1.05, fill=NAVY_SOFT, border=NAVY)
    _tb(
        s4, 0.85, 5.76, 11.6, 0.62,
        "Already Live Today: PrathamOne EduOS v1.203.0 (Signed Desktop + DPAPI Vault + Module Entitlements + Webone /downloads & offline .lic fix).",
        size=11, color=NAVY, bold=True,
    )

    # SLIDE 5: GAP #1 & #2 TECHNICAL SOLUTIONS
    s5 = prs.slides.add_slide(blank)
    _chrome_v3(
        s5, prs, "04 · Product Roadmap Tracks (Days 16–90)",
        "Bridging Offline Sovereignty With Mobile Parent Reach & Chain Visibility",
        "Add thin encrypted cloud relays without forcing raw institute PII onto third-party servers.",
        5, total, logo_w, svg_part, fallback_png,
    )
    _feature_card(
        s5, 0.6, 1.92, 5.9, 2.35,
        "Track A · Days 45–75 (Neutralizes Classplus)",
        "WhatsApp & Tokenized Parent Snapshot Links",
        "Publish expiring read-only mobile web views for fee receipts, absent alerts, and rank report cards via WhatsApp. Zero Play Store fee, zero login friction, raw student list stays offline.",
        ORANGE,
    )
    _feature_card(
        s5, 6.83, 1.92, 5.9, 2.35,
        "Track B · Days 75–90 (Unlocks ₹75k+ Deals)",
        "Multi-Branch Hosted Executive Rollup Hub",
        "Connect multiple offline desktop campuses to an APP_RUNTIME_TARGET=hosted Director Hub via encrypted nightly KPI & collection digests.",
        NAVY,
    )
    _feature_card(
        s5, 0.6, 4.50, 5.9, 2.15,
        "Track C · Days 15–30 (Cuts Support Calls 50%)",
        "1-Click Campus Wi-Fi LAN QR Setup Card",
        "Generate an instant QR code + local HTTPS cert installer card in the post-install wizard so receptionists connect laptops in <2 minutes.",
        EMERALD,
    )
    _feature_card(
        s5, 6.83, 4.50, 5.9, 2.15,
        "Score Lift Projection",
        "8.6 / 10 Today → 9.4 / 10 at Day 90",
        "Parent Reach jumps 6.5 → 9.0, Multi-Branch jumps 7.0 → 9.0, and Onboarding jumps 7.5 → 9.0 while retaining #1 security & TCO lead.",
        NAVY, bg=NAVY_SOFT,
    )

    # SLIDE 6: PRICING REFINEMENT RECOMMENDATIONS
    s6 = prs.slides.add_slide(blank)
    _chrome_v3(
        s6, prs, "05 · Commercial & Packaging Refinement",
        "Keep 3 Simple Field Plans — Use Modular Packs Strictly for Post-Sale Upsell",
        "Protects PIN-Code Partner ticket sizes while winning hesitant first-time buyers.",
        6, total, logo_w, svg_part, fallback_png,
    )
    rows_s6 = [
        ["SKU Package", "List Price", "Recommended Policy", "Channel Partner Rule", "Upgrade Path"],
        ["Campus Core (150 Stu)", "₹9,999 / yr", "Self-serve web only (no field visits)", "Web / referral only", "Needs Fees/CRM → Starter/Pro"],
        ["Starter Campus (250 Stu)", "₹14,999 / yr", "Minimum Field Partner ticket size", "35%–50% payout (₹5.25k–7.5k)", "Hits 250 cap or adds LAN"],
        ["Professional Institute", "₹24,999 / yr", "Primary pitch (34% bundle savings)", "₹8.75k–12.5k Ann / ₹17.5k–25k Perp", "Perpetual buyout / Branch #2"],
        ["3 Upgrade Packs (OTA)", "+₹2.9k–5.9k/yr", "Exams+Payroll / EduBoard+LMS / LAN", "100% Pro-Rata Credit applied", "Selecting 2+ packs flips to Pro"],
        ["Enterprise Network", "₹75,000+ / yr", "Multi-branch Hosted Rollup + SLA", "HQ + District Distributor (7%)", "Annual branch expansion"],
    ]
    tbl6 = s6.shapes.add_table(6, 5, Inches(0.6), Inches(1.88), Inches(12.133), Inches(4.05)).table
    _style_table(tbl6, [2.35, 1.55, 3.05, 2.75, 2.433], rows_s6, highlight_row=3, font_size=9.2)
    _card(s6, 0.6, 6.12, 12.133, 0.58, fill=EMERALD_BG, border=EMERALD)
    _tb(s6, 0.85, 6.24, 11.6, 0.34, "Pro-Rata Promise on prathamone.com/pricing/: Guarantee 100% credit toward Professional within 90 days so zero prospects delay buying Starter.", size=10.5, color=NAVY, bold=True)

    # SLIDE 7: REGIONAL CITY WAVE STRATEGY
    s7 = prs.slides.add_slide(blank)
    _chrome_v3(
        s7, prs, "06 · Pan-India City & Hub Rollout",
        "Wave 1 (Tier-2 Hubs) Before Wave 2 (Mega Test-Prep Cities)",
        "Prioritize high-pain, low-competition coaching clusters where Director ROI closes fastest.",
        7, total, logo_w, svg_part, fallback_png,
    )
    _feature_card(
        s7, 0.6, 1.95, 5.9, 3.45,
        "Wave 1 (Days 1–45) · Highest Velocity",
        "Tier-2 Regional Tuition & CET Hubs",
        "Target Cities: Pune, Nashik, Nagpur, Surat, Indore, Jaipur, Patna, Lucknow.\n\nBuyer Pain: 150–800 student centres bleeding fees to manual registers & Excel errors.\nWinning Pitch: Starter ₹14,999/yr + Pro ₹24,999/yr Wi-Fi-Off live demo.",
        ORANGE,
    )
    _feature_card(
        s7, 6.83, 1.95, 5.9, 3.45,
        "Wave 2 (Days 46–90) · High Ticket Size",
        "Competitive Exam & Multi-Branch Hubs",
        "Target Cities: Kota, Sikar, Hyderabad, Delhi-NCR, Chandigarh.\n\nBuyer Pain: Monthly faculty per-hour payout disputes, rank card errors, student lead poaching by rival staff.\nWinning Pitch: Teacher Session Payroll + CodeX Masking + Enterprise Rollup.",
        NAVY,
    )
    _card(s7, 0.6, 5.65, 12.133, 0.95, fill=AMBER_BG, border=ORANGE)
    _tb(s7, 0.85, 5.88, 11.6, 0.48, "Channel Leverage: Recruit 1 Exclusive District Distributor per target hub (7% override) + 1 Partner per 6-digit coaching PIN Code (45% payout at 6+ quarterly deals).", size=10.8, color=NAVY, bold=True)

    # SLIDE 8: EXPANSION TRIGGERS & RETENTION LOOP
    s8 = prs.slides.add_slide(blank)
    _chrome_v3(
        s8, prs, "07 · Customer Lifecycle & Expansion Loops",
        "Four Built-In Triggers Converting Trials → Starters → Pro → Perpetual",
        "Turn usage telemetry and lock-events into predictable expansion revenue.",
        8, total, logo_w, svg_part, fallback_png,
    )
    rows_s8 = [
        ["Customer Trigger Event", "Automated / Partner Action", "Target Conversion Offer", "Impact"],
        ["Trial Day 21 Active Usage", "Partner 10-min review + Excel completeness check", "Starter ₹14,999 or Pro ₹24,999 Annual", "Stops Day-30 Evaluation drop"],
        ["Clicks Locked Module (HTTP 423)", "In-app Upgrade card calculates exact pro-rata delta", "Pack Add-on or 34% Off Pro Bundle", "Self-serve upgrade velocity"],
        ["Reaches 220 / 250 Student Cap", "Banner + WhatsApp nudge ahead of admission rush", "Unlimited Professional (₹24,999/yr)", "+₹10,000 ARR, ₹0 new CAC"],
        ["Month-11 Renewal Notice", "Present 3-Year TCO Perpetual Buyout proposal", "Professional Perpetual (₹49,999 once)", "2× upfront cash + permanent lock"],
    ]
    tbl8 = s8.shapes.add_table(5, 4, Inches(0.6), Inches(1.92), Inches(12.133), Inches(3.85)).table
    _style_table(tbl8, [2.75, 3.85, 3.05, 2.483], rows_s8, highlight_row=2, font_size=9.5)
    _card(s8, 0.6, 6.00, 12.133, 0.68, fill=NAVY_SOFT, border=NAVY)
    _tb(s8, 0.85, 6.16, 11.6, 0.36, "Zero Hostage Retention: Even unrenewed installs keep read/reports/backup access — preserving partner goodwill for win-back upgrades.", size=10.5, color=NAVY, bold=True)

    # SLIDE 9: 90-DAY MASTER MILESTONE SCHEDULE
    s9 = prs.slides.add_slide(blank)
    _chrome_v3(
        s9, prs, "08 · 90-Day Sequenced Execution Plan",
        "Day-by-Day Alignment Across Engineering, Channel Partners & Website",
        "Clear exit metrics at Day 15, Day 45, Day 75, and Day 90.",
        9, total, logo_w, svg_part, fallback_png,
    )
    rows_s9 = [
        ["Horizon", "Engineering & Infra Track", "Sales & Partner GTM Track", "Verified Exit Metric"],
        ["Days 1–15", "Merge smritisys PR #18 + D1 0038; fix --target hosted CI", "Roll out v1.202/v1.203 Sales PDF/PPTX to PIN Partners", "Starter/Pro minting + Dual CI pass"],
        ["Days 16–45", "Ship In-App Plan Matrix + Campus LAN QR Setup Card", "Wave-1 Tier-2 city demo sprints (Wi-Fi-Off proof)", "First OTA Starter → Pro upgrades"],
        ["Days 46–75", "Launch WhatsApp Tokenized Parent Snapshot Links", "Target Classplus/TuitionDesk skeptics with zero app fee", "Rating hits 9.1 / 10; <2% churn"],
        ["Days 76–90", "Launch Encrypted Branch Summary Push to Hosted Hub", "Close 3–10 branch chains in Kota, Hyd & NCR (₹75k+)", "Rating hits 9.4 / 10 nationwide"],
    ]
    tbl9 = s9.shapes.add_table(5, 4, Inches(0.6), Inches(1.92), Inches(12.133), Inches(4.05)).table
    _style_table(tbl9, [1.45, 3.75, 3.85, 3.083], rows_s9, highlight_row=1, font_size=9.4)
    _card(s9, 0.6, 6.12, 12.133, 0.56, fill=EMERALD_BG, border=EMERALD)
    _tb(s9, 0.85, 6.24, 11.6, 0.32, "Governance Mandate: Every release follows Rule 018 Full Gate 1–4 builds + Authenticode signing + Rule 013 non-destructive upgrades.", size=10.2, color=NAVY, bold=True)

    # SLIDE 10: CLOSING ACTION CARD
    s10 = prs.slides.add_slide(blank)
    _chrome_v3(
        s10, prs, "09 · Executive Call to Action",
        "Next Three Moves to Lock India's Coaching ERP Market",
        "Built on PrathamOne EduOS v1.203.0 — Ready for Pan-India Scale.",
        10, total, logo_w, svg_part, fallback_png,
    )
    _card(s10, 0.6, 1.92, 12.133, 4.75, fill=NAVY, border=ORANGE, radius_pt=1.5)
    _tb(s10, 1.0, 2.20, 11.2, 0.35, "PRIORITY DECISION CHECKLIST", size=10.5, color=RGBColor(246, 186, 134), bold=True)
    summary_txt = (
        "1. Approve & Merge smritisys-website PR #18 (enabling Starter ₹14,999 vs Pro ₹24,999 automated serial entitlements in production D1).\n"
        "2. Authorize Week-1 Frontend Build of the In-App Plan & Module Matrix on /license-activation + 100% Pro-Rata policy on prathamone.com/pricing/.\n"
        "3. Greenlight Track A (WhatsApp Parent Snapshot Relay) & Track B (Hosted Multi-Branch Rollup) to lift market rating from 8.6 → 9.4 / 10.\n"
        "4. Activate Wave-1 Tier-2 PIN-Code Partners (35%–50% payout) armed with v1.203.0 Signed Installer + Wi-Fi-Off Live Demo Kit."
    )
    _tb(s10, 1.0, 2.75, 11.2, 2.85, summary_txt, size=12, color=WHITE)
    _tb(
        s10, 1.0, 5.98, 11.2, 0.40,
        "Author: Jawahar R. Mallah  ·  Founder & MD: Pushpa M  ·  SmritiSys & AITDL Networks  ·  +91 9323 023 007  ·  https://prathamone.com/",
        size=10.2, color=RGBColor(200, 204, 232), bold=True,
    )

    prs.save(str(pptx_path))
    fallback_png.unlink(missing_ok=True)


def main() -> None:
    COMMERCIAL_DIR.mkdir(parents=True, exist_ok=True)
    pdf_out = COMMERCIAL_DIR / PDF_NAME
    pptx_out = COMMERCIAL_DIR / PPTX_NAME

    build_pdf(pdf_out)
    build_pptx(pptx_out)

    print(f"Growth & Benchmark Blueprint PDF generated : {pdf_out} ({pdf_out.stat().st_size} bytes)")
    print(f"Growth & Benchmark Blueprint PPTX generated: {pptx_out} ({pptx_out.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
