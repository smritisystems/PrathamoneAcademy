# /**
#  * @file        generate_market_pitch_collateral.py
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
#  * @created     2026-12-03
#  * @updated     2026-12-03
#  *
#  * @description Generates PrathamOne EduOS Data Sovereignty Brochure (4-page A4 PDF) and 10-Slide Market Pitch Deck (PPTX with native Bar Chart) anchored to config.py and prathamone.com branding (#1A1A50 / #EB8B3A).
#  */

from __future__ import annotations

import re
import shutil
import sys
from pathlib import Path

import fitz
from playwright.sync_api import sync_playwright
from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_DATA_LABEL_POSITION, XL_LEGEND_POSITION
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.opc.package import Part
from pptx.opc.packuri import PackURI
from pptx.util import Inches, Pt

SCRIPT_DIR = Path(__file__).resolve().parent
ROOT = SCRIPT_DIR.parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from generate_prathamone_collateral import (  # noqa: E402
    AMBER_BG,
    AUTHOR_LINE,
    BG_LIGHT,
    BORDER,
    CODEX_IMG_PATH,
    COMMERCIAL_DIR,
    CONTACT_LINE,
    EMERALD,
    EMERALD_BG,
    FONT_BODY,
    INK,
    MUTED,
    NAVY,
    NAVY_DEEP,
    NAVY_SOFT,
    OFFICIAL_LOGO_PNG,
    OFFICIAL_LOGO_SVG,
    OFFICIAL_MARK_SVG,
    ORANGE,
    ORANGE_DEEP,
    ROSE,
    WEBONE_BROCHURES_DIR,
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


def _read_config_meta() -> tuple[str, str]:
    """Read authoritative VERSION and TAGLINE directly from backend/app/core/config.py."""
    cfg_path = ROOT / "backend" / "app" / "core" / "config.py"
    text = cfg_path.read_text(encoding="utf-8")
    ver_m = re.search(r'VERSION:\s*str\s*=\s*"([^"]+)"', text)
    tag_m = re.search(r'TAGLINE:\s*str\s*=\s*"([^"]+)"', text)
    version = ver_m.group(1).strip() if ver_m else "1.207.0"
    tagline = tag_m.group(1).strip() if tag_m else "COACHING MANAGEMENT. SIMPLIFIED."
    return f"v{version.lstrip('v')}", tagline


PRODUCT_VERSION, TAGLINE = _read_config_meta()
MARKET_PDF_NAME = f"PrathamOne_EduOS_Data_Sovereignty_Brochure_{PRODUCT_VERSION}.pdf"
MARKET_PPTX_NAME = f"PrathamOne_EduOS_Market_Pitch_Deck_{PRODUCT_VERSION}.pptx"


def build_sovereignty_pdf_html() -> str:
    """Construct the 4-page A4 Data Sovereignty Executive Brochure matching #1A1A50/#EB8B3A branding."""
    logo_uri = (
        _file_b64_uri(OFFICIAL_LOGO_SVG, "image/svg+xml")
        if OFFICIAL_LOGO_SVG.exists()
        else _file_b64_uri(OFFICIAL_LOGO_PNG, "image/png")
    )
    codex_uri = _file_b64_uri(CODEX_IMG_PATH, "image/jpeg") if CODEX_IMG_PATH.exists() else ""
    codex_panel = (
        f'<div class="media-card"><img src="{codex_uri}" alt="CodeX Privacy Studio" />'
        f'<span>Actual CodeX Masking &amp; PIN-Protected Reveal Screen inside PrathamOne {PRODUCT_VERSION}</span></div>'
        if codex_uri
        else ""
    )

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<title>PrathamOne EduOS {PRODUCT_VERSION} &mdash; Data Sovereignty Brochure</title>
<style>
  @page {{
    size: A4 portrait;
    margin: 20mm 14mm 19mm 14mm;
  }}
  * {{ box-sizing: border-box; }}
  body {{
    font-family: "Segoe UI", -apple-system, BlinkMacSystemFont, sans-serif;
    color: #262740;
    background: #ffffff;
    margin: 0;
    padding: 0;
    font-size: 8.8pt;
    line-height: 1.42;
  }}
  .page {{ page-break-after: always; break-after: page; }}
  .page:last-child {{ page-break-after: auto; break-after: auto; }}

  .hero {{
    background: linear-gradient(135deg, #1a1a50 0%, #101039 100%);
    color: #ffffff;
    padding: 18px 20px 16px 20px;
    border-radius: 10px;
    border-bottom: 4px solid #eb8b3a;
    margin-bottom: 12px;
  }}
  .logo-pill {{
    display: inline-block;
    background: #ffffff;
    padding: 6px 12px;
    border-radius: 7px;
    margin-bottom: 10px;
  }}
  .logo-pill img {{ height: 32px; width: auto; display: block; }}
  .eyebrow {{
    font-size: 7.4pt;
    font-weight: 700;
    letter-spacing: 0.1em;
    text-transform: uppercase;
    color: #b45309;
    margin: 0 0 3px 0;
  }}
  .hero h1 {{
    font-size: 18pt;
    line-height: 1.15;
    margin: 0 0 7px 0;
    color: #ffffff;
    letter-spacing: -0.02em;
  }}
  .hero p {{
    font-size: 9pt;
    color: #d7d8ec;
    margin: 0 0 10px 0;
    max-width: 96%;
  }}
  .pill-row {{ display: flex; flex-wrap: wrap; gap: 6px; }}
  .pill {{
    display: inline-block;
    font-size: 7.2pt;
    font-weight: 700;
    padding: 3px 8px;
    border-radius: 99px;
    background: rgba(255,255,255,0.12);
    border: 1px solid rgba(255,255,255,0.22);
    color: #ffffff;
  }}
  .pill.accent {{ background: #eb8b3a; border-color: #eb8b3a; color: #11113c; }}

  h2 {{ font-size: 13pt; color: #1a1a50; margin: 0 0 6px 0; line-height: 1.2; }}
  h3 {{ font-size: 9.8pt; color: #1a1a50; margin: 0 0 4px 0; }}
  p.muted {{ color: #60627a; margin: 0 0 8px 0; font-size: 8.5pt; }}

  .stat-row {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 8px; margin-bottom: 10px; }}
  .stat-box {{
    background: #f8f8fc;
    border: 1px solid #e1e2ec;
    border-top: 3px solid #eb8b3a;
    border-radius: 7px;
    padding: 8px 9px;
    text-align: center;
  }}
  .stat-num {{ font-size: 12.2pt; font-weight: 800; color: #1a1a50; display: block; }}
  .stat-label {{ font-size: 7.1pt; color: #60627a; font-weight: 600; }}

  .grid-2 {{ display: grid; grid-template-columns: 1fr 1fr; gap: 10px; margin-bottom: 9px; }}
  .grid-3 {{ display: grid; grid-template-columns: repeat(3, 1fr); gap: 9px; margin-bottom: 9px; }}
  .card {{
    background: #f8f8fc;
    border: 1px solid #e1e2ec;
    border-radius: 8px;
    padding: 10px 11px;
  }}
  .card.white {{ background: #ffffff; }}
  .card.navy-left {{ border-left: 4px solid #1a1a50; }}
  .card.accent-left {{ border-left: 4px solid #eb8b3a; }}
  .card.green-left {{ border-left: 4px solid #32896e; }}
  .card-tag {{
    font-size: 7pt;
    font-weight: 700;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    color: #b45309;
    margin-bottom: 3px;
  }}

  ul.compact {{ margin: 4px 0 0 0; padding-left: 14px; font-size: 8pt; color: #363856; }}
  ul.compact li {{ margin-bottom: 2.5px; }}

  table {{
    width: 100%;
    border-collapse: collapse;
    margin-bottom: 9px;
    font-size: 8pt;
  }}
  th {{
    background: #1a1a50;
    color: #ffffff;
    text-align: left;
    padding: 6px 8px;
    font-weight: 700;
    border: 1px solid #1a1a50;
  }}
  td {{
    padding: 5.5px 8px;
    border: 1px solid #e1e2ec;
    vertical-align: top;
  }}
  tr:nth-child(even) td {{ background: #fafafe; }}
  .col-win {{ background: #f2faf6 !important; font-weight: 700; color: #165943; }}
  .col-risk {{ background: #fff7f5 !important; color: #7f1d1d; }}

  .callout-green {{
    background: #f2faf6;
    border: 1px solid #b9e2cf;
    border-left: 4px solid #32896e;
    border-radius: 7px;
    padding: 8px 11px;
    font-size: 8pt;
    margin-bottom: 8px;
  }}
  .callout-amber {{
    background: #fff7ed;
    border: 1px solid #fed7aa;
    border-left: 4px solid #eb8b3a;
    border-radius: 7px;
    padding: 8px 11px;
    font-size: 8pt;
    margin-bottom: 8px;
  }}

  .media-card {{
    background: #ffffff;
    border: 1px solid #d5d7e8;
    border-radius: 8px;
    padding: 6px;
    margin-bottom: 8px;
    text-align: center;
  }}
  .media-card img {{ width: 100%; max-height: 170px; object-fit: contain; border-radius: 5px; display: block; margin: 0 auto 4px auto; }}
  .media-card span {{ font-size: 7.4pt; font-weight: 700; color: #1a1a50; }}

  .price-val {{ font-size: 13.5pt; font-weight: 800; color: #1a1a50; margin: 2px 0; }}
  .pricing-card {{ border: 1.5px solid #d7d9ea; border-radius: 8px; padding: 9px; background: #ffffff; }}
  .pricing-card.featured {{ border: 2px solid #eb8b3a; background: #fffcf7; }}

  .author-box {{
    border: 1px solid #d5d7ea;
    background: #f7f8fd;
    border-radius: 8px;
    padding: 10px 12px;
  }}
  .monogram {{
    display: inline-block;
    width: 24px;
    height: 24px;
    line-height: 24px;
    text-align: center;
    border-radius: 6px;
    background: #1a1a50;
    color: #ffffff;
    font-weight: 800;
    font-size: 8.5pt;
    margin-right: 6px;
  }}
  code {{
    font-family: Consolas, monospace;
    background: #eef0f9;
    padding: 1px 4px;
    border-radius: 3px;
    font-size: 7.5pt;
    color: #1a1a50;
  }}
</style>
</head>
<body>

<!-- PAGE 1: COVER & EXECUTIVE THESIS -->
<section class="page">
  <div class="hero">
    <div class="logo-pill"><img src="{logo_uri}" alt="PrathamOne EduOS" /></div>
    <p class="eyebrow" style="color:#f6ba86;">Executive Field Brief &amp; Whitepaper &middot; Coaching Institute Edition {PRODUCT_VERSION}</p>
    <h1>Your Student Data Belongs in Your Campus &mdash; Not on a Vendor&rsquo;s Server.</h1>
    <p>Why India&rsquo;s leading offline &amp; hybrid coaching institutes are moving away from vendor-hosted per-student cloud subscriptions to <strong>PrathamOne EduOS</strong> (<em>{TAGLINE}</em>).</p>
    <div class="pill-row">
      <span class="pill accent">100% Offline-First Campus OS</span>
      <span class="pill">Zero Per-Student Tax</span>
      <span class="pill">AES-256-GCM .edu v3 Vaults</span>
      <span class="pill">CodeX Lead Masking</span>
      <span class="pill">DPDP Act By Design</span>
      <span class="pill">3-Year Price Lock</span>
    </div>
  </div>

  <div class="stat-row">
    <div class="stat-box"><span class="stat-num">33 Modules</span><span class="stat-label">Unified Coaching Suite</span></div>
    <div class="stat-box"><span class="stat-num">&lt; 5 ms LAN</span><span class="stat-label">Zero ISP Latency</span></div>
    <div class="stat-box"><span class="stat-num">&#8377;24,999/yr</span><span class="stat-label">Unlimited Students (3-Yr Lock)</span></div>
    <div class="stat-box"><span class="stat-num">0 External Cloud</span><span class="stat-label">Campus PC Data Vault</span></div>
  </div>

  <div class="grid-2">
    <div class="card white accent-left">
      <div class="card-tag">Problem &middot; Vendor-Hosted Cloud Lock-In</div>
      <h3>Your Admissions Pipeline &amp; Ledgers on Someone Else&rsquo;s PC</h3>
      <ul class="compact">
        <li><strong>Hostage on Delayed Renewal:</strong> Unpaid cloud bills freeze reception fee counters overnight.</li>
        <li><strong>Internal Enquiry Poaching:</strong> Counsellors bulk-export student phone numbers from shared web tabs.</li>
        <li><strong>Wi-Fi Cut = Front Desk Freeze:</strong> Monsoon or fiber outages stall fee receipts and QR attendance.</li>
        <li><strong>Compounding Student Tax:</strong> Adding 200 new students silently inflates monthly cloud invoices.</li>
      </ul>
    </div>
    <div class="card white green-left">
      <div class="card-tag">Solution &middot; Campus-Owned Offline Architecture</div>
      <h3>One Signed Windows Installer. Permanent Data Ownership.</h3>
      <ul class="compact">
        <li><strong>Physical Campus Possession:</strong> Embedded PostgreSQL runs directly on your Windows 10/11 host PC.</li>
        <li><strong>Campus Wi-Fi HTTPS + QR:</strong> Counsellors, cashiers &amp; faculty connect over local Wi-Fi in milliseconds.</li>
        <li><strong>View-First + CodeX Protection:</strong> Masked student/parent numbers &amp; PIN-audited exports stop poaching.</li>
        <li><strong>Permanent Read &amp; .edu v3 Backups:</strong> Triple-key AES-256-GCM archives stay readable forever.</li>
      </ul>
    </div>
  </div>

  <div class="author-box">
    <div class="card-tag">Executive Governance &amp; Authenticode Delivery ({PRODUCT_VERSION})</div>
    <p style="font-size:8pt;color:#60627a;margin-bottom:6px;">Published by SmritiSys &amp; AITDL Networks &middot; Authenticode-Signed Windows 64-bit Installer (95.09 MiB, Release 3 Dec 2026) &middot; Automated pre-upgrade snapshots &amp; isolated logs.</p>
    <div class="grid-2" style="margin-bottom:0;">
      <div class="card white">
        <p style="margin-bottom:2px;"><span class="monogram">JM</span><strong>Jawahar R. Mallah</strong></p>
        <p style="font-size:7.5pt;color:#eb8b3a;font-weight:700;margin-bottom:2px;">System Architect &amp; Principal Systems Engineer</p>
        <p style="font-size:7.5pt;color:#474963;margin:0;">Architect of PrathamOne EduOS&rsquo;s 33-module SSOT engine, 52 Cython compiled modules &amp; <code>.edu v3</code> vault security.</p>
      </div>
      <div class="card white">
        <p style="margin-bottom:2px;"><span class="monogram">PM</span><strong>Pushpa M</strong></p>
        <p style="font-size:7.5pt;color:#eb8b3a;font-weight:700;margin-bottom:2px;">Founder &amp; Managing Director, SmritiSys &amp; AITDL Networks</p>
        <p style="font-size:7.5pt;color:#474963;margin:0;">Directs customer data-sovereignty guarantees, zero-server-access pledge &amp; nationwide campus onboarding.</p>
      </div>
    </div>
  </div>
</section>

<!-- PAGE 2: THE 4 RISKS OF VENDOR CLOUD VS CAMPUS VAULT -->
<section class="page">
  <p class="eyebrow">01 &middot; Architecture &amp; Risk Analysis</p>
  <h2>4 Risks of Vendor-Hosted Cloud Software vs. Campus-Owned Architecture.</h2>
  <p class="muted">A side-by-side comparison every coaching director should demand before uploading student leads and fee ledgers to external SaaS servers.</p>

  <table>
    <thead>
      <tr>
        <th style="width:22%;">Operational Risk</th>
        <th style="width:39%;">Vendor-Hosted Cloud Subscription</th>
        <th style="width:39%;">PrathamOne EduOS (Campus Vault)</th>
      </tr>
    </thead>
    <tbody>
      <tr>
        <td><strong>1. Data Ownership &amp; Vendor Lock-In</strong></td>
        <td class="col-risk">Your student registers sit inside a vendor&rsquo;s multi-tenant cloud database; delayed payments or price hikes can lock account access cleanly out of your hands.</td>
        <td class="col-win">Runs on embedded local PostgreSQL with zero vendor cloud access. Even after any subscription window, you keep permanent read access and portable AES-256-GCM <code>.edu v3</code> vault exports.</td>
      </tr>
      <tr>
        <td><strong>2. Lead Leakage &amp; Staff Privacy</strong></td>
        <td class="col-risk">Counsellors logged into web CRMs can screenshot, copy-paste, or export Excel lead lists straight to rival institutes before resigning.</td>
        <td class="col-win"><code>CodeX Privacy Studio</code> masks phone numbers across screens; View-First Rule 010 locks edits by default; admin PIN verification + immutable logs audit every export.</td>
      </tr>
      <tr>
        <td><strong>3. Internet Outage &amp; Peak Hour Lag</strong></td>
        <td class="col-risk">ISP fiber cuts or peak admission-season cloud latency stall front-desk receipts, parent confirmations, and attendance roll calls.</td>
        <td class="col-win">100% Wi-Fi-off capable. Turn external Internet off and PrathamOne keeps printing fee receipts, tracking attendance, and serving LAN desks at &lt;5 ms.</td>
      </tr>
      <tr>
        <td><strong>4. Compounding Per-Student Cloud Tax</strong></td>
        <td class="col-risk">Per-student/month ERP tiers escalate silently from &#8377;50k to &#8377;1L+/yr as batch strength crosses thresholds or multi-user seats grow.</td>
        <td class="col-win">Predictable flat campus licensing (Unlimited students on Pro) + <strong>3-Year Price Lock</strong> + <strong>100% Pro-Rata Upgrade Credit</strong> from Starter to Pro anytime.</td>
      </tr>
    </tbody>
  </table>

  {codex_panel}

  <div class="callout-green">
    <strong>DPDP Act 2023 Compliance-by-Design Advantage:</strong> Because minor student KYC records, guardian phone numbers, and fee receipts never leave your physical campus network for third-party analytics clouds, institutes avoid multi-tenant cloud breach exposure while still sending optional E2EE Statement PDF links when online.
  </div>
</section>

<!-- PAGE 3: 33-MODULE COACHING OS & HONEST 3-YEAR TCO -->
<section class="page">
  <p class="eyebrow">02 &middot; Operational Depth &amp; Real 3-Year TCO</p>
  <h2>33 Coaching Modules &amp; Transparent Pricing Across India&rsquo;s Real Market.</h2>
  <p class="muted">Purpose-built back-office accounting and academic rigour that course-selling creator apps do not cover &mdash; at a fraction of per-student cloud ERPs.</p>

  <div class="grid-3">
    <div class="card navy-left">
      <div class="card-tag">Admissions &amp; Academics</div>
      <h3>9-Tab CRM, Exams &amp; EduBoard</h3>
      <ul class="compact">
        <li>Follow-up pipelines &amp; lead attribution</li>
        <li>Negative marking tests (<code>+4 / &minus;1</code>) &amp; ranks</li>
        <li>QR attendance &amp; offline Study Packs</li>
        <li>Interactive EduBoard canvas &amp; PDFs</li>
      </ul>
    </div>
    <div class="card accent-left">
      <div class="card-tag">SmritiBooks Finance</div>
      <h3>Fees, Payroll &amp; Budgeting</h3>
      <ul class="compact">
        <li>Fee matrices &amp; immutable receipts</li>
        <li>4-stage maker-checker concessions</li>
        <li>Lecture-wise &amp; hourly faculty payroll</li>
        <li>Drawer cashbook &amp; variance budgets</li>
      </ul>
    </div>
    <div class="card green-left">
      <div class="card-tag">Scale &amp; Governance</div>
      <h3>Multi-Branch &amp; Vault Security</h3>
      <ul class="compact">
        <li>7-Role granular RBAC &amp; audit logs</li>
        <li>1-click Excel roster cleanup &amp; import</li>
        <li>E2EE parent Statement PDF relays</li>
        <li>HMAC-SHA256 Zero-PII Director Hub</li>
      </ul>
    </div>
  </div>

  <div class="grid-3" style="grid-template-columns: repeat(4, 1fr);">
    <div class="pricing-card">
      <div class="card-tag">Campus Core</div>
      <div class="price-val">&#8377;9,999<span style="font-size:7.5pt;color:#60627a;">/yr</span></div>
      <p style="font-size:7.4pt;color:#60627a;margin:0;">Single PC &le;150 active students (self-serve tuition tier).</p>
    </div>
    <div class="pricing-card">
      <div class="card-tag">Starter Campus</div>
      <div class="price-val">&#8377;14,999<span style="font-size:7.5pt;color:#60627a;">/yr</span></div>
      <p style="font-size:7.4pt;color:#60627a;margin:0;">&le;250 students &middot; <strong>&#8377;39,999 Perpetual</strong> &middot; Unlimited LAN seats.</p>
    </div>
    <div class="pricing-card featured">
      <div class="card-tag">Pro Unlimited &#9733;</div>
      <div class="price-val">&#8377;24,999<span style="font-size:7.5pt;color:#60627a;">/yr</span></div>
      <p style="font-size:7.4pt;color:#60627a;margin:0;"><strong>3-Yr Price Lock</strong> &middot; Unlimited students &middot; <strong>&#8377;69,999 Perpetual</strong>.</p>
    </div>
    <div class="pricing-card">
      <div class="card-tag">Enterprise Hub</div>
      <div class="price-val">&#8377;74,999<span style="font-size:7.5pt;color:#60627a;">/5-Br</span></div>
      <p style="font-size:7.4pt;color:#60627a;margin:0;">Or <strong>&#8377;19,999/yr</strong> per extra branch (20% loyalty rate).</p>
    </div>
  </div>

  <table>
    <thead>
      <tr>
        <th style="width:28%;">3-Year Market Comparison (300&ndash;500 Students, Excl. GST)</th>
        <th style="width:24%;">PrathamOne Pro (Annual / Perpetual)</th>
        <th style="width:24%;">Per-Student Cloud ERPs (e.g. Proctur-model / Fedena / Campus 365)</th>
        <th style="width:24%;">Course-Selling Creator Apps (e.g. Classplus-model)</th>
      </tr>
    </thead>
    <tbody>
      <tr>
        <td><strong>3-Year Total Software Outflow</strong></td>
        <td class="col-win"><strong>&#8377;69,999 &ndash; &#8377;74,997</strong> (Unlimited students &amp; staff)</td>
        <td><strong>&#8377;1,44,000 &ndash; &#8377;3,00,000+</strong> (Per-student scaling / annual ERP tiers)</td>
        <td>&#8377;59,998 &ndash; &#8377;1,05,000+ (with iOS app, gateway &amp; SMS/WA add-ons)</td>
      </tr>
      <tr>
        <td><strong>Back-Office Payroll &amp; Cashbook</strong></td>
        <td class="col-win">Full lecture payroll, cashbook, concessions &amp; budgets included</td>
        <td>Varies cleanly by higher tier / add-on modules</td>
        <td>Not built for offline faculty payroll or double-entry cashbook</td>
      </tr>
      <tr>
        <td><strong>Wi-Fi-Off Operation &amp; Data Sovereignty</strong></td>
        <td class="col-win">100% Native Local PostgreSQL + Encrypted Vaults</td>
        <td class="col-risk">Cloud-only; unavailable during internet cuts</td>
        <td class="col-risk">Cloud-only; primary focus is online video streaming</td>
      </tr>
    </tbody>
  </table>
</section>

<!-- PAGE 4: 15-MINUTE WI-FI OFF DEMO & CHANNEL PARTNER CHARTER -->
<section class="page">
  <p class="eyebrow">03 &middot; Evaluation, Guarantees &amp; Authorized Partner Opportunity</p>
  <h2>Prove It Yourself: Book a 15-Minute &ldquo;Wi-Fi Off&rdquo; Live Campus Demo.</h2>
  <p class="muted">Never buy coaching software from edited marketing slides. Evaluate PrathamOne EduOS offline on your own desk for 30 days risk-free.</p>

  <div class="grid-2">
    <div class="card white navy-left">
      <div class="card-tag">Why Directors Say Yes in 15 Minutes</div>
      <h3>4 Guarantees Baked Into Your Contract</h3>
      <ul class="compact">
        <li><strong>3-Year Price-Lock:</strong> Renew before expiry to hold exact Year-1 pricing across Years 1&ndash;3.</li>
        <li><strong>100% Pro-Rata Upgrade Credit:</strong> Start at &#8377;14,999 Starter &amp; apply full unused balance toward Unlimited Pro anytime.</li>
        <li><strong>+2 Months Free Loyalty Reward:</strong> Both campuses gain 2 extra months on Director-to-Director referrals.</li>
        <li><strong>Authenticode-Verified Setup:</strong> Single 95.09 MiB EXE signed by SmritiSys &amp; AITDL Networks.</li>
      </ul>
    </div>
    <div class="card white accent-left">
      <div class="card-tag">Authorized Channel Partner Opportunity</div>
      <h3>Min 2 Partners/PIN &middot; Star Tiers (3&#9733;&ndash;5&#9733;) &middot; 50% Hard Cap</h3>
      <ul class="compact">
        <li><strong>Min 2 Partners / PIN Code (2&ndash;3 seats)</strong> + 30-day deal lock protects your closed pipeline.</li>
        <li><strong>Sales &amp; Service (Recommended):</strong> 3&#9733; <strong>35%</strong> &rarr; 4&#9733; <strong>40%</strong> &rarr; 5&#9733; <strong>45%</strong> (+5% Dist = <strong>50% Cap</strong>).</li>
        <li><strong>Sales-Only Partner:</strong> 3&#9733; <strong>30%</strong> &rarr; 4&#9733; <strong>35%</strong> &rarr; 5&#9733; <strong>40%</strong> (pairs w/ Service Partner delivery).</li>
        <li><strong>Service &amp; Impl Partner (0 Quota):</strong> 3&#9733;&ndash;5&#9733; <strong>20%&ndash;25%</strong> Ref + up to <strong>10%</strong> setup + 100% LAN/AMC + <strong>15%&ndash;20%</strong> Y2+ renewals.</li>
      </ul>
    </div>
  </div>

  <div class="callout-amber">
    <strong>Zero-Risk Onboarding Path:</strong> Step 1 &rarr; Download signed <code>Setup_{PRODUCT_VERSION}.exe</code> (30-day evaluation + <code>PA001-DEMO</code> training sandbox) &middot; Step 2 &rarr; 1-click Excel import with engineering assistance &middot; Step 3 &rarr; Connect staff laptops over Wi-Fi HTTPS.
  </div>

  <div class="author-box" style="background:#1a1a50;color:#ffffff;border:none;margin-top:8px;">
    <p class="eyebrow" style="color:#f6ba86;margin-bottom:4px;">Schedule Your Live Offline Walkthrough</p>
    <h2 style="color:#ffffff;margin-bottom:6px;">Turn Wi-Fi OFF During the Demo. Keep Total Campus Control ON.</h2>
    <p style="color:#d7d8ec;font-size:8.8pt;margin-bottom:10px;">Ask our engineering specialist to disconnect external Wi-Fi live on your call &mdash; watch admissions, fee receipts, CodeX privacy, and reports keep running at LAN speed.</p>
    <div class="grid-2" style="margin-bottom:0;">
      <div style="background:rgba(255,255,255,0.08);padding:9px 11px;border-radius:7px;">
        <strong style="color:#f6ba86;font-size:7.8pt;text-transform:uppercase;">Director Demo &amp; Partner Desk</strong><br />
        <span style="font-size:8.6pt;">Phone / WhatsApp: <strong>+91 9323 023 007 &middot; +91 9324 117 007</strong><br />Daily Hours: <strong>8 AM &ndash; 8 PM IST</strong> &middot; <strong>08779-123-007</strong><br />Web: <strong>https://prathamone.com/downloads/</strong> &middot; <strong>partners@prathamone.com</strong></span>
      </div>
      <div style="background:rgba(255,255,255,0.08);padding:9px 11px;border-radius:7px;">
        <strong style="color:#f6ba86;font-size:7.8pt;text-transform:uppercase;">Authorship &amp; Copyright</strong><br />
        <span style="font-size:8.4pt;"><strong>Author &amp; System Architect:</strong> Jawahar R. Mallah<br /><strong>Founder &amp; MD:</strong> Pushpa M<br /><strong>SmritiSys &amp; AITDL Networks</strong> &middot; &copy; 2026 PrathamOne EduOS ({PRODUCT_VERSION})</span>
      </div>
    </div>
  </div>
</section>

</body>
</html>
"""


def build_sovereignty_pdf(pdf_path: Path) -> None:
    """Render the 4-page Data Sovereignty A4 PDF cleanly using Playwright Chromium."""
    html_content = build_sovereignty_pdf_html()
    temp_pdf = pdf_path.with_suffix(".raw.pdf")
    mark_uri = _file_b64_uri(OFFICIAL_MARK_SVG, "image/svg+xml") if OFFICIAL_MARK_SVG.exists() else ""
    mark_img = f'<img src="{mark_uri}" style="height:12px;width:auto;vertical-align:-2px;margin-right:6px;" />' if mark_uri else ""

    header_html = f"""
    <div style="width:100%;font-family:'Segoe UI',sans-serif;font-size:7.4pt;color:#60627a;
                padding:0 14mm 4px 14mm;border-bottom:1px solid #e1e2ec;
                display:flex;justify-content:space-between;align-items:center;">
      <span style="display:flex;align-items:center;">{mark_img}<strong style="color:#1a1a50;">PrathamOne EduOS</strong>&nbsp;&middot; Data Sovereignty Brief ({PRODUCT_VERSION})</span>
      <span>100% Offline-First Campus Architecture &middot; prathamone.com</span>
    </div>"""

    footer_html = f"""
    <div style="width:100%;font-family:'Segoe UI',sans-serif;font-size:7.4pt;color:#60627a;
                padding:4px 14mm 0 14mm;border-top:1px solid #e1e2ec;
                display:flex;justify-content:space-between;align-items:center;">
      <span>Author: Jawahar R. Mallah &middot; MD: Pushpa M &middot; SmritiSys &amp; AITDL Networks &middot; +91 9323 023 007</span>
      <span style="font-weight:700;color:#1a1a50;">Page <span class="pageNumber"></span> of <span class="totalPages"></span></span>
    </div>"""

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
            margin={"top": "20mm", "right": "14mm", "bottom": "19mm", "left": "14mm"},
        )
        browser.close()

    doc = fitz.open(str(temp_pdf))
    doc.set_metadata(
        {
            "title": f"PrathamOne EduOS {PRODUCT_VERSION} — Data Sovereignty Executive Brochure",
            "author": "Jawahar R. Mallah (System Architect) | Pushpa M (MD) | SmritiSys & AITDL Networks",
            "subject": "Campus-Owned Coaching Operating System vs Vendor Cloud Lock-In",
            "creator": "PrathamOne EduOS Collateral Generator (Playwright + PyMuPDF)",
        }
    )
    doc.save(str(pdf_path))
    doc.close()
    temp_pdf.unlink(missing_ok=True)


def build_market_pitch_pptx(pptx_path: Path) -> None:
    """Build a 10-slide 16:9 widescreen Pitch Deck with native bar chart and official PrathamOne assets."""
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    prs.core_properties.title = f"PrathamOne EduOS {PRODUCT_VERSION} — Market Pitch & Data Sovereignty Deck"
    prs.core_properties.author = "Jawahar R. Mallah (System Architect) | Pushpa M (Founder & MD)"
    prs.core_properties.company = "SmritiSys & AITDL Networks"

    blank = prs.slide_layouts[6]
    total = 10

    logo_w = 2.15
    fallback_png = _rasterize_svg(OFFICIAL_LOGO_SVG, COMMERCIAL_DIR / "_tmp_mkt_logo.png", width_px=1400)
    svg_bytes = OFFICIAL_LOGO_SVG.read_bytes()
    svg_part = Part(PackURI("/ppt/media/image_mkt_logo.svg"), "image/svg+xml", prs.part.package, svg_bytes)

    # SLIDE 1: TITLE SLIDE
    s1 = prs.slides.add_slide(blank)
    _rect(s1, 0, 0, 13.333, 7.5, BG_LIGHT)
    _rect(s1, 0, 0, 13.333, 0.42, NAVY)
    _rect(s1, 0, 0.42, 13.333, 0.04, ORANGE)
    _tb(s1, 0.6, 0.07, 8.2, 0.28, f"PRATHAMONE EduOS  ·  {TAGLINE}  ({PRODUCT_VERSION})", size=9, color=WHITE, bold=True, anchor=MSO_ANCHOR.MIDDLE)
    _tb(s1, 9.0, 0.07, 3.73, 0.28, "https://prathamone.com/  ·  +91 9323 023 007", size=9, color=RGBColor(246, 186, 134), bold=True, align=PP_ALIGN.RIGHT, anchor=MSO_ANCHOR.MIDDLE)

    _card(s1, 0.6, 0.72, 12.133, 6.02, fill=WHITE, border=ORANGE, radius_pt=1.5)
    _add_svg_picture(s1, prs, svg_part, fallback_png, 1.0, 1.10, 4.0)
    _tb(s1, 1.0, 2.15, 7.2, 0.30, f"DATA SOVEREIGNTY & MARKET PITCH DECK · {PRODUCT_VERSION}", size=10.2, color=ORANGE_DEEP, bold=True)
    _tb(s1, 1.0, 2.48, 7.25, 1.25, "Your Student Data Belongs in Your Campus — Not on a Vendor's Server.", size=26, color=NAVY, bold=True)
    _tb(s1, 1.0, 3.82, 7.1, 0.95, "India's 33-module offline-first Coaching Operating System: native Windows host + campus Wi-Fi HTTPS, zero per-student cloud tax, CodeX lead protection & encrypted .edu v3 vaults.", size=12, color=MUTED)

    stats = [("33", "Unified Modules"), ("0 Cloud", "Zero Cloud Lock-In"), ("3-Yr Lock", "₹24,999 Unlimited"), ("₹1.5L+", "3-Yr TCO Saved")]
    for idx, (val, lbl) in enumerate(stats):
        bx = 1.0 + idx * 1.75
        _card(s1, bx, 4.95, 1.60, 1.35, fill=BG_LIGHT, border=BORDER)
        _rect(s1, bx, 4.95, 1.60, 0.06, NAVY if idx % 2 == 0 else ORANGE)
        _tb(s1, bx + 0.06, 5.14, 1.48, 0.52, val, size=17.5, color=NAVY, bold=True, align=PP_ALIGN.CENTER)
        _tb(s1, bx + 0.06, 5.72, 1.48, 0.42, lbl, size=9, color=MUTED, bold=True, align=PP_ALIGN.CENTER)

    _card(s1, 8.55, 1.05, 3.80, 5.25, fill=NAVY, border=NAVY)
    _tb(s1, 8.85, 1.28, 3.20, 0.30, "AUTHOR & LEADERSHIP", size=9.5, color=RGBColor(246, 186, 134), bold=True)
    _rect(s1, 8.85, 1.64, 3.20, 0.015, RGBColor(70, 74, 132))
    _tb(s1, 8.85, 1.85, 3.20, 0.32, "Jawahar R. Mallah", size=14.5, color=WHITE, bold=True)
    _tb(s1, 8.85, 2.18, 3.20, 0.32, "System Architect & Principal Systems Engineer", size=9.5, color=RGBColor(246, 186, 134), bold=True)
    _tb(s1, 8.85, 2.50, 3.20, 0.85, "Architect of 33-module offline SSOT engine, CodeX privacy, 52 Cython modules & .edu v3 security.", size=9.2, color=RGBColor(215, 218, 238))
    _rect(s1, 8.85, 3.45, 3.20, 0.015, RGBColor(70, 74, 132))
    _tb(s1, 8.85, 3.65, 3.20, 0.32, "Pushpa M", size=14.5, color=WHITE, bold=True)
    _tb(s1, 8.85, 3.98, 3.20, 0.32, "Founder & Managing Director", size=9.5, color=RGBColor(246, 186, 134), bold=True)
    _tb(s1, 8.85, 4.30, 3.20, 0.80, "Oversees institutional data sovereignty, 3-Year Price-Lock & nationwide coaching delivery.", size=9.2, color=RGBColor(215, 218, 238))
    _rect(s1, 8.85, 5.20, 3.20, 0.015, RGBColor(70, 74, 132))
    _tb(s1, 8.85, 5.38, 3.20, 0.72, "SmritiSys & AITDL Networks\nDesk: +91 9323 023 007  (8 AM–8 PM IST)\nPortal: https://prathamone.com/", size=9.2, color=WHITE, bold=True)

    _rect(s1, 0.6, 6.95, 12.133, 0.015, BORDER)
    _tb(s1, 0.6, 7.01, 10.9, 0.32, AUTHOR_LINE, size=8.2, color=MUTED, anchor=MSO_ANCHOR.MIDDLE)
    _tb(s1, 11.6, 7.01, 1.133, 0.32, f"Slide 01 / {total:02d}", size=8.8, color=NAVY, bold=True, align=PP_ALIGN.RIGHT, anchor=MSO_ANCHOR.MIDDLE)

    # SLIDE 2: THE HIDDEN COST OF CLOUD COACHING APPS
    s2 = prs.slides.add_slide(blank)
    _chrome(s2, prs, "01 · Industry Problem", "The Hidden Risks of Vendor-Hosted Cloud Coaching Tools", "Four structural pain points Indian coaching directors report with multi-tenant cloud subscriptions.", 2, total, logo_w, svg_part, fallback_png)
    s2_cards = [
        ("Risk 01 · Lock-In", "Vendor Server Hostage", "Delayed renewal payments or steep Year-2 SaaS hikes can freeze reception access to years of student ledgers.", NAVY),
        ("Risk 02 · Lead Poaching", "Counsellor Excel Leaks", "Open browser tables allow staff to export inquiry numbers cleanly before switching to competing coaching centres.", ORANGE),
        ("Risk 03 · Downtime", "ISP Outage Blackout", "External broadband disruptions freeze counter fee receipts, biometric logs, and parent statements during peak admissions.", ROSE),
        ("Risk 04 · Inflation", "Per-Student Cloud Tax", "Growing by 250 students or adding front-desk staff triggers automatic tier jumps & recurring monthly bills.", EMERALD),
    ]
    for idx, (tag, head, desc, col) in enumerate(s2_cards):
        cx = 0.6 + (idx % 2) * 6.22
        cy = 1.98 + (idx // 2) * 2.40
        _feature_card(s2, cx, cy, 5.91, 2.20, tag, head, desc, col)

    # SLIDE 3: VENDOR SERVER VS CAMPUS VAULT
    s3 = prs.slides.add_slide(blank)
    _chrome(s3, prs, "02 · Architectural Contrast", "Vendor Server vs. Campus Vault — Side-by-Side Comparison", "Why physical data ownership paired with local LAN speed outperforms shared external clouds.", 3, total, logo_w, svg_part, fallback_png)
    rows_s3 = [
        ("Decision Pillar", "Typical Cloud Coaching SaaS", "PrathamOne EduOS (Campus-Owned)"),
        ("Where Student PII Lives", "Multi-tenant external cloud databases", "Embedded PostgreSQL physically inside your Campus PC"),
        ("During Internet / Fiber Failure", "Total blackout until ISP restores", "100% uninterrupted LAN receipts, attendance & exams"),
        ("Non-Renewal / Exit Reality", "Account suspended; limited CSV dump", "Permanent read access + .edu v3 encrypted archives forever"),
        ("India DPDP Act Exposure", "Cross-tenant & vendor breach surface", "Zero-cloud architecture keeps student PII on premises by design"),
        ("Multi-Branch Summary", "Forced central cloud dependency", "Optional HMAC-SHA256 Zero-PII Director Hub Rollup"),
    ]
    tbl3 = s3.shapes.add_table(len(rows_s3), 3, Inches(0.6), Inches(1.96), Inches(12.133), Inches(4.70)).table
    tbl3.columns[0].width = Inches(3.2)
    tbl3.columns[1].width = Inches(4.3)
    tbl3.columns[2].width = Inches(4.633)
    for r_idx, row in enumerate(rows_s3):
        for c_idx, val in enumerate(row):
            cell = tbl3.cell(r_idx, c_idx)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            cell.fill.solid()
            cell.fill.fore_color.rgb = NAVY if r_idx == 0 else (EMERALD_BG if c_idx == 2 else WHITE)
            p = cell.text_frame.paragraphs[0]
            p.text = val
            p.font.name = FONT_BODY
            p.font.size = Pt(11 if r_idx == 0 else 10.5)
            p.font.bold = r_idx == 0 or c_idx in (0, 2)
            p.font.color.rgb = WHITE if r_idx == 0 else (RGBColor(20, 75, 58) if c_idx == 2 else INK)

    # SLIDE 4: HOW PRATHAMONE WORKS OFFLINE-FIRST
    s4 = prs.slides.add_slide(blank)
    _chrome(s4, prs, "03 · Offline-First Blueprint", "One Campus Host. Zero Cloud Tax. Campus-Wide Wi-Fi HTTPS.", "Authenticode-signed Windows EXE backed by PostgreSQL, LAN TLS & AES-256-GCM vault backups.", 4, total, logo_w, svg_part, fallback_png)
    topo = [
        ("Layer 1 · Host PC", "Signed EXE + PostgreSQL", "• Single Setup_v1.207.0.exe (95.09 MiB)\n• Signed by SmritiSys & AITDL\n• 52 compiled Cython .pyd engines\n• Auto pre-upgrade DB snapshot", NAVY),
        ("Layer 2 · Campus LAN", "Trusted Wi-Fi / LAN HTTPS", "• One-click LAN SSL certificate setup\n• Counsellor, cashier & faculty desks\n• <5 ms response with Wi-Fi ISP off\n• QR Kiosk & PWA campus ready", ORANGE),
        ("Layer 3 · Vault & Relay", ".edu v3 + Encrypted Relay", "• Triple-key AES-256-GCM archives\n• USB / NAS / off-campus copy control\n• Zero-PII Branch Director Hub Sync\n• E2EE Statement PDF parent links", EMERALD),
    ]
    for i, (t, h, b, c) in enumerate(topo):
        _feature_card(s4, 0.6 + i * 4.14, 1.98, 3.85, 4.50, t, h, b, c)

    # SLIDE 5: BUILT FOR REAL COACHING FINANCE & OPERATIONS (33 MODULES)
    s5 = prs.slides.add_slide(blank)
    _chrome(s5, prs, "04 · 33-Module Operational Depth", "Built for Real Coaching Finance, Faculty & Classroom Operations", "Six deeply integrated domains replace scattered Excel sheets and incomplete SaaS add-ons.", 5, total, logo_w, svg_part, fallback_png)
    mods = [
        ("01 · Admissions & CRM", "9-Tab Enquiry Pipeline", "Lead capture, counsellor follow-ups, call outcomes, conversion analytics & 1-click admission KYC."),
        ("02 · SmritiBooks Ledgers", "Fees & 4-Stage Concessions", "Fee matrices, immutable printed receipts, refund controls & maker-checker waiver approvals."),
        ("03 · Faculty Accounting", "Lecture Session Payroll", "Track per-lecture, hourly & fixed faculty retainers accurately alongside payout vouchers."),
        ("04 · Daily Cash & Budgets", "Drawer Denomination Control", "Match physical cash counter denominations daily and monitor department variance budgets."),
        ("05 · Exams & Classroom", "EduBoard, QR & +4/−1 CBT", "QR attendance roll-call, negative-marking ranks, consolidated Statement PDFs & Study Packs."),
        ("06 · Multi-Branch OS", "7 Roles & 1-Click Migration", "Role-based scopes, guided Excel roster cleanup & HMAC-signed multi-branch rollups."),
    ]
    for idx, (tag, head, desc) in enumerate(mods):
        cx = 0.6 + (idx % 3) * 4.14
        cy = 1.96 + (idx // 3) * 2.40
        _feature_card(s5, cx, cy, 3.85, 2.20, tag, head, desc, ORANGE if idx % 2 else NAVY)

    # SLIDE 6: ZERO LEAD LEAKAGE (CODEX + VIEW-FIRST)
    s6 = prs.slides.add_slide(blank)
    _chrome(s6, prs, "05 · Anti-Leakage Security", "Zero Lead Theft: CodeX Masking & View-First Governance", "Every student/guardian mobile stays masked in daily operations; every reveal requires PIN verification.", 6, total, logo_w, svg_part, fallback_png)
    _feature_card(s6, 0.6, 1.96, 5.45, 2.15, "Rule 010 · Edit Protection", "View-First Default Across All 33 Modules", "Screens load strictly read-only. Explicit Edit Mode is scoped and automatically resets on navigation or logout.", NAVY)
    _feature_card(s6, 0.6, 4.30, 5.45, 2.18, "7-Role Granular RBAC", "Role Isolation & Immutable Audit Logs", "Counsellors see assigned leads; cashiers collect fees without touching payroll or deleting settled ledgers.", ORANGE)
    _card(s6, 6.32, 1.96, 6.41, 4.52, fill=WHITE, border=ORANGE, radius_pt=1.5)
    _tb(s6, 6.55, 2.10, 5.95, 0.30, f"CODEX PRIVACY STUDIO IN PRATHAMONE {PRODUCT_VERSION}", size=9.5, color=ORANGE_DEEP, bold=True)
    if CODEX_IMG_PATH.exists():
        s6.shapes.add_picture(str(CODEX_IMG_PATH), Inches(6.55), Inches(2.46), width=Inches(5.95), height=Inches(3.45))
    _tb(s6, 6.55, 6.00, 5.95, 0.40, "Numeric masking obfuscates contact numbers on screen — PIN-protected authorized reveal logs every access.", size=9.5, color=MUTED)

    # SLIDE 7: 3-YEAR COST COMPARISON WITH NATIVE BAR CHART
    s7 = prs.slides.add_slide(blank)
    _chrome(s7, prs, "06 · 3-Year TCO Economics", "3-Year Cost Comparison (300–500 Students, Excl. GST)", "Flat Campus Licensing saves ₹1.5L–₹2.4L+ vs Per-Student Coaching ERPs and K-12 Cloud Suites.", 7, total, logo_w, svg_part, fallback_png)

    chart_data = CategoryChartData()
    chart_data.categories = [
        "PrathamOne Pro\n(Perpetual)",
        "PrathamOne Pro\n(3-Yr Annual Lock)",
        "Creator Course App\n(incl. iOS/PG/SMS)",
        "Per-Student ERP\n(300–500 Students)",
        "K-12 / School Cloud\nERP Suites",
    ]
    chart_data.add_series("3-Year Total Software Outflow (INR)", (69999, 74997, 89998, 216000, 270000))
    chart_frame = s7.shapes.add_chart(
        XL_CHART_TYPE.COLUMN_CLUSTERED,
        Inches(0.6),
        Inches(1.96),
        Inches(7.75),
        Inches(4.70),
        chart_data,
    )
    chart = chart_frame.chart
    chart.has_legend = False
    plot = chart.plots[0]
    plot.has_data_labels = True
    plot.data_labels.position = XL_DATA_LABEL_POSITION.OUTSIDE_END
    plot.data_labels.number_format = "₹#,##0"
    plot.data_labels.font.size = Pt(9.5)
    plot.data_labels.font.bold = True
    series = plot.series[0]
    bar_colors = [EMERALD, NAVY, MUTED, ORANGE, ROSE]
    for idx, pt in enumerate(series.points):
        pt.format.fill.solid()
        pt.format.fill.fore_color.rgb = bar_colors[idx]
    chart.category_axis.tick_labels.font.size = Pt(9)
    chart.value_axis.tick_labels.font.size = Pt(9)
    chart.value_axis.minimum_scale = 0
    chart.value_axis.maximum_scale = 320000

    _card(s7, 8.58, 1.96, 4.15, 2.25, fill=EMERALD_BG, border=EMERALD)
    _tb(s7, 8.80, 2.12, 3.70, 0.30, "HIGHLIGHTED SAVINGS", size=9.5, color=RGBColor(20, 75, 58), bold=True)
    _tb(s7, 8.80, 2.45, 3.70, 0.50, "₹1.4L – ₹2.0L+ Retained", size=19, color=NAVY, bold=True)
    _tb(s7, 8.80, 3.00, 3.70, 1.10, "Perpetual Pro (₹69,999 once) or 3-Yr Locked Annual (₹74,997) covers unlimited students & campus desks.", size=10, color=INK)

    _card(s7, 8.58, 4.38, 4.15, 2.28, fill=AMBER_BG, border=ORANGE)
    _tb(s7, 8.80, 4.54, 3.70, 0.30, "HONEST MARKET NUANCE", size=9.5, color=ORANGE_DEEP, bold=True)
    _tb(s7, 8.80, 4.86, 3.70, 1.65, "• Creator Course Apps focus on online video streaming — they lack lecture payroll, drawer cashbook & offline LAN.\n• Per-Student ERPs jump sharply as student headcount crosses 300+.", size=9.5, color=INK)

    # SLIDE 8: SIMPLE, TRANSPARENT PRICING
    s8 = prs.slides.add_slide(blank)
    _chrome(s8, prs, "07 · Transparent Licensing", "Simple Editions Built to Grow Without Lock-In", "All prices Excl. 18% GST · Includes 3-Year Price-Lock, 100% Pro-Rata Upgrade Credit & Free Excel Migration.", 8, total, logo_w, svg_part, fallback_png)
    plans = [
        ("Campus Core", "₹9,999 / yr", "Up to 150 active students · Single campus PC · Core admissions, fees & receipts.", NAVY, WHITE),
        ("Starter Campus", "₹14,999 / yr\n₹39,999 Perp.", "Up to 250 active students · Full 33 modules · Unlimited LAN staff · .edu v3 backups.", NAVY, WHITE),
        ("Professional ★", "₹24,999 / yr\n₹69,999 Perp.", "Unlimited students · 3-Yr Price Lock · CodeX Masking · Lecture Payroll · Priority support.", ORANGE, AMBER_BG),
        ("Enterprise Hub", "₹74,999 / 5-Br\n₹19,999 / Extra", "Multi-branch HMAC-SHA256 Zero-PII Director Hub Sync · 4-hr engineering SLA.", EMERALD, WHITE),
    ]
    for i, (pn, pp, pd, pc, pbg) in enumerate(plans):
        px = 0.6 + i * 3.08
        _card(s8, px, 1.98, 2.88, 3.35, fill=pbg, border=pc, radius_pt=1.5 if i == 2 else 1.0)
        _tb(s8, px + 0.18, 2.15, 2.52, 0.30, pn.upper(), size=9.5, color=ORANGE_DEEP if i == 2 else NAVY, bold=True)
        _tb(s8, px + 0.18, 2.50, 2.52, 0.85, pp, size=16.5, color=NAVY, bold=True)
        _tb(s8, px + 0.18, 3.45, 2.52, 1.70, pd, size=9.5, color=MUTED)
    _card(s8, 0.6, 5.56, 12.133, 1.05, fill=NAVY_SOFT, border=NAVY)
    _tb(s8, 0.85, 5.74, 11.6, 0.72, "Long-Term Loyalty Promise: 100% Pro-Rata Upgrade Credit from Starter to Pro · Exact Year-1 Price Locked for 3 Years · +2 Months Free for Both Institutes on Campus Referrals · Permanent Read Access & .edu v3 Backup Export Forever.", size=10.2, color=NAVY, bold=True)

    # SLIDE 9: CHANNEL PARTNER & TERRITORY PROGRAM
    s9 = prs.slides.add_slide(blank)
    _chrome(s9, prs, "08 · Channel Partner & District Program", "Min 2 Partners/PIN · 3★–5★ Tracks · Strictly ≤50% Channel Cap", "Transparent payouts on Net Software Value (Excl. 18% GST · 2% Sec 194H TDS) with 30-day deal protection.", 9, total, logo_w, svg_part, fallback_png)
    ptracks = [
        ("Sales & Service (Rec.)", "3★ 35% → 4★ 40% → 5★ 45%", "• Starts 3★ Default\n• +5% Dist Override = 50% Cap\n• 25% Perpetual CapEx\n• 15%–20% Y2+ renewal trail", NAVY),
        ("Sales-Only Partner", "3★ 30% → 4★ 35% → 5★ 40%", "• Pure institute acquisition\n• Service Partner handles setup\n• Pairs cleanly ≤50% stack cap\n• 10%–15% Y2+ renewal trail", ORANGE),
        ("Service & Impl (0 Quota)", "3★ 20% → 5★ 25% + 10% Setup", "• Zero quarterly sales quota\n• 10% share on Sales-Only deals\n• Keeps 100% LAN/AMC fees\n• Min 2–3 seats/PIN · 30d Lock", EMERALD),
    ]
    for i, (t1, t2, t3, tc) in enumerate(ptracks):
        _feature_card(s9, 0.6 + i * 4.14, 1.98, 3.85, 3.25, t1, t2, t3, tc)
    _card(s9, 0.6, 5.45, 12.133, 1.15, fill=AMBER_BG, border=ORANGE)
    _tb(s9, 0.85, 5.65, 11.6, 0.75, "Territory Balance: Minimum 2 certified partners per 6-digit PIN Code (max 3 seats) eliminates single-vendor stalls while 30-day prospect locks safeguard every partner's closed demos. District Distributors (1/District) earn 5% override or 40%–50% direct.", size=10.2, color=NAVY, bold=True)

    # SLIDE 10: NEXT STEPS — 15-MINUTE WI-FI OFF DEMO
    s10 = prs.slides.add_slide(blank)
    _chrome(s10, prs, "09 · Next Steps", "Schedule Your 15-Minute \"Wi-Fi Off\" Live Campus Demo", "Test offline reliability, CodeX privacy, and 1-click Excel import firsthand before committing.", 10, total, logo_w, svg_part, fallback_png)
    _feature_card(s10, 0.6, 1.95, 3.85, 2.35, "Step 01 · Evaluate", "30-Day Trial + PA001-DEMO", f"Download PrathamOne_EduOS_Setup_{PRODUCT_VERSION}.exe from prathamone.com/downloads/ & train in safe sandbox.", NAVY)
    _feature_card(s10, 4.74, 1.95, 3.85, 2.35, "Step 02 · Live Wi-Fi Off Test", "15-Min Engineering Call", "Watch receipts, attendance & CodeX privacy run with external internet turned off on our specialist call.", ORANGE)
    _feature_card(s10, 8.88, 1.95, 3.85, 2.35, "Step 03 · Partner or Deploy", "Go Live in 48 Hours", "Import Excel sheets cleanly in 1 click — or apply at prathamone.com/partners/register/ to claim your PIN.", EMERALD)

    _card(s10, 0.6, 4.55, 12.133, 2.15, fill=NAVY, border=ORANGE, radius_pt=1.5)
    _tb(s10, 0.95, 4.75, 7.2, 0.30, "BOOK YOUR 15-MINUTE WI-FI-OFF DEMO", size=9.5, color=RGBColor(246, 186, 134), bold=True)
    _tb(s10, 0.95, 5.05, 7.2, 0.48, "Speak Directly With SmritiSys & AITDL Networks", size=19, color=WHITE, bold=True)
    _tb(s10, 0.95, 5.60, 7.2, 0.90, "Phone / WhatsApp: +91 9323 023 007  ·  +91 9324 117 007  ·  08779-123-007\nEmail: contact@prathamone.com  ·  partners@prathamone.com (8 AM – 8 PM IST)\nPortal: https://prathamone.com/  ·  https://prathamone.com/partners/", size=10.5, color=RGBColor(225, 228, 244))

    _card(s10, 8.45, 4.78, 3.95, 1.70, fill=RGBColor(35, 38, 102), border=RGBColor(95, 102, 168))
    _tb(s10, 8.65, 4.92, 3.55, 1.45, f"PROGRAM & PRODUCT GOVERNANCE\nAuthor: Jawahar R. Mallah\nMD: Pushpa M\nSmritiSys & AITDL Networks\nRelease: {PRODUCT_VERSION}", size=10, color=WHITE, bold=True)

    prs.save(str(pptx_path))
    fallback_png.unlink(missing_ok=True)


def main() -> None:
    COMMERCIAL_DIR.mkdir(parents=True, exist_ok=True)
    WEBONE_BROCHURES_DIR.mkdir(parents=True, exist_ok=True)

    pdf_out = COMMERCIAL_DIR / MARKET_PDF_NAME
    pptx_out = COMMERCIAL_DIR / MARKET_PPTX_NAME

    build_sovereignty_pdf(pdf_out)
    build_market_pitch_pptx(pptx_out)

    shutil.copy2(pdf_out, WEBONE_BROCHURES_DIR / MARKET_PDF_NAME.replace("_", "-"))
    shutil.copy2(pptx_out, WEBONE_BROCHURES_DIR / MARKET_PPTX_NAME.replace("_", "-"))

    print(f"Data Sovereignty PDF : {pdf_out} ({pdf_out.stat().st_size} bytes)")
    print(f"Market Pitch PPTX    : {pptx_out} ({pptx_out.stat().st_size} bytes)")
    print(f"Web copies synced to : {WEBONE_BROCHURES_DIR}")


if __name__ == "__main__":
    main()
