# /**
#  * @file        generate_partner_collateral.py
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
#  * @description Generates PrathamOne EduOS Revised Channel Partner, District Distributor & Referral Policy PDF and PPTX with a strict 50% Max Total Channel Payout Cap and Excl. vs Incl. 18% GST analysis.
#  */

from __future__ import annotations

import shutil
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

POLICY_VERSION = "v1.207.0"
PARTNER_PDF_NAME = f"PrathamOne_EduOS_Channel_Partner_Policy_{POLICY_VERSION}.pdf"
PARTNER_PPTX_NAME = f"PrathamOne_EduOS_Channel_Partner_Deck_{POLICY_VERSION}.pptx"


def build_partner_pdf_html() -> str:
    """Constructs the 5-page A4 Revised 50%-Cap Channel, Distributor & Referral Policy PDF HTML."""
    logo_uri = _file_b64_uri(OFFICIAL_LOGO_SVG, "image/svg+xml")

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<title>PrathamOne EduOS {POLICY_VERSION} &mdash; Revised 50% Max Cap Channel Partner &amp; GST Tax Policy</title>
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
    font-size: 9pt;
    line-height: 1.44;
    -webkit-print-color-adjust: exact;
    print-color-adjust: exact;
  }}
  .page {{ page-break-after: always; break-after: page; }}
  .page:last-child {{ page-break-after: auto; break-after: auto; }}
  .eyebrow {{ margin: 0 0 4px; color: #eb8b3a; font-size: 7.8pt; font-weight: 800; letter-spacing: 0.12em; text-transform: uppercase; }}
  h1 {{ margin: 0 0 7px; color: #1a1a50; font-size: 19.5pt; line-height: 1.15; letter-spacing: -0.02em; }}
  h2 {{ margin: 0 0 7px; color: #1a1a50; font-size: 14pt; line-height: 1.2; }}
  h3 {{ margin: 0 0 4px; color: #1a1a50; font-size: 10pt; }}
  p {{ margin: 0 0 6px; }}
  .muted {{ color: #60627a; }}
  .hero {{
    background: linear-gradient(135deg, #1a1a50 0%, #101039 100%);
    color: #ffffff;
    border-radius: 10px;
    padding: 18px 22px;
    margin-bottom: 12px;
    border-bottom: 4px solid #eb8b3a;
  }}
  .hero h1 {{ color: #ffffff; }}
  .hero p {{ color: #d8daee; font-size: 9.2pt; }}
  .logo-pill {{ display: inline-block; background: #ffffff; padding: 6px 12px; border-radius: 7px; margin-bottom: 10px; }}
  .logo-pill img {{ height: 28px; width: auto; display: block; }}
  .pill-row {{ display: flex; flex-wrap: wrap; gap: 6px; margin-top: 8px; }}
  .pill {{ padding: 3.5px 9px; border-radius: 999px; font-size: 7.5pt; font-weight: 700; background: rgba(255,255,255,0.12); color: #ffffff; border: 1px solid rgba(255,255,255,0.24); }}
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
  .card.red-left {{ border-left: 3.5px solid #b91c1c; background: #fef2f2; }}
  .card-tag {{ font-size: 7.2pt; font-weight: 800; color: #eb8b3a; letter-spacing: 0.08em; text-transform: uppercase; margin-bottom: 3px; }}
  table {{ width: 100%; border-collapse: collapse; margin: 6px 0 10px; font-size: 8pt; }}
  th {{ background: #1a1a50; color: #ffffff; text-align: left; padding: 6px 7px; font-weight: 700; }}
  td {{ padding: 5.5px 7px; border-bottom: 1px solid #e1e2ec; vertical-align: top; }}
  tr:nth-child(even) td {{ background: #fafafe; }}
  .col-win {{ background: #f4fbf8 !important; color: #164e3f; font-weight: 700; }}
  .col-warn {{ background: #fef2f2 !important; color: #991b1b; font-weight: 700; }}
  .callout {{ background: #fff7ed; border: 1px solid #f7c99d; border-left: 4px solid #eb8b3a; border-radius: 7px; padding: 8px 11px; font-size: 8.2pt; margin: 7px 0; }}
  .callout-green {{ background: #f0fdf4; border: 1px solid #bbf7d0; border-left: 4px solid #15803d; border-radius: 7px; padding: 8px 11px; font-size: 8.2pt; margin: 7px 0; }}
  .author-box {{ background: #ffffff; border: 1.5px solid #1a1a50; border-radius: 9px; padding: 10px 12px; margin-top: 8px; }}
  .monogram {{ display: inline-grid; place-items: center; width: 22px; height: 22px; border-radius: 50%; background: #1a1a50; color: #ffffff; font-weight: 800; font-size: 7.5pt; border: 1.5px solid #eb8b3a; margin-right: 6px; }}
  ul.compact {{ margin: 3px 0 0; padding-left: 14px; }}
  ul.compact li {{ margin-bottom: 2.5px; font-size: 8pt; }}
</style>
</head>
<body>

<!-- PAGE 1: REVISED 50% MAX CAP PROGRAM OVERVIEW -->
<section class="page">
  <div class="hero">
    <div class="logo-pill"><img src="{logo_uri}" alt="PrathamOne EduOS" /></div>
    <p class="eyebrow" style="color:#f6ba86;">Revised Channel Policy &amp; Star Charter &middot; {POLICY_VERSION} (50% Hard Cap &middot; Min 2 Partners/PIN)</p>
    <h1>Channel Partner, District Distributor &amp; Star Tier Program.</h1>
    <p>Balanced commercial model protecting <strong>minimum 50% HQ retained software margin</strong> on every closure: <strong>Minimum 2 Partners per 6-digit PIN Code (2&ndash;3 active seats)</strong>, <strong>3&#9733; Default to 5&#9733; Highest</strong> progression across <strong>Sales &amp; Service (35%&ndash;45%)</strong>, <strong>Sales-Only (30%&ndash;40%)</strong>, and <strong>Service &amp; Impl (20%&ndash;25% + 10% delivery)</strong> + <strong>5% District Override</strong> = <strong>50% Max Cap</strong>.</p>
    <div class="pill-row">
      <span class="pill accent">50% Hard Channel Payout Cap</span>
      <span class="pill">Min 2 Partners / PIN (Max 3)</span>
      <span class="pill">3&#9733; Default &rarr; 5&#9733; Highest</span>
      <span class="pill">Sales+Service / Sales-Only / Service</span>
      <span class="pill">Excl. 18% GST Policy</span>
    </div>
  </div>

  <div class="stat-row">
    <div class="stat-box"><span class="stat-num">3&#9733; &rarr; 5&#9733;</span><span class="stat-label">Default Launch 3&#9733; (Max 5&#9733;)</span></div>
    <div class="stat-box"><span class="stat-num">2 &ndash; 3</span><span class="stat-label">Min 2 Partners / PIN Code</span></div>
    <div class="stat-box"><span class="stat-num">30% &ndash; 45%</span><span class="stat-label">Track Payouts (+5% Dist)</span></div>
    <div class="stat-box"><span class="stat-num">50% Max</span><span class="stat-label">Combined Channel Cap</span></div>
  </div>

  <div class="grid-3">
    <div class="card navy-left">
      <div class="card-tag">Track 1 &middot; Recommended Full-Stack</div>
      <h3>Sales &amp; Service Partner</h3>
      <ul class="compact">
        <li><strong>3&#9733; Default: 35%</strong> (1&ndash;5 deals/qtr).</li>
        <li><strong>4&#9733; Proven: 40%</strong> (6&ndash;10 deals/qtr).</li>
        <li><strong>5&#9733; Highest: 45%</strong> (+5% Dist = 50% Cap).</li>
        <li>Full demo, closing &amp; campus onboarding.</li>
      </ul>
    </div>
    <div class="card accent-left">
      <div class="card-tag">Track 2 &middot; Pure Acquisition</div>
      <h3>Sales-Only Partner</h3>
      <ul class="compact">
        <li><strong>3&#9733; Default: 30%</strong> &rarr; <strong>4&#9733; 35%</strong> &rarr; <strong>5&#9733; 40%</strong>.</li>
        <li>HQ or certified Service Partner delivers install.</li>
        <li>District Distributor earns <strong>5% override</strong> (&le;50% Cap).</li>
        <li><strong>10%&ndash;15%</strong> Year-2+ renewal trail.</li>
      </ul>
    </div>
    <div class="card green-left">
      <div class="card-tag">Track 3 &middot; Zero Sales Quota</div>
      <h3>Service &amp; Implementation</h3>
      <ul class="compact">
        <li><strong>3&#9733; 20% &rarr; 4&#9733; 22% &rarr; 5&#9733; 25%</strong> self-referral.</li>
        <li><strong>+10% install share</strong> on Sales-Only closures (capped inside 50% total stack).</li>
        <li>Keeps <strong>100% of LAN/SSL/AMC</strong> campus fees.</li>
      </ul>
    </div>
  </div>

  <div class="author-box">
    <div class="card-tag">Document Governance, Revisions &amp; Authority</div>
    <p style="font-size:8pt;color:#60627a;margin-bottom:6px;">Issued under SmritiSys &amp; AITDL Networks Partner Operations &middot; Revised {POLICY_VERSION} Effective December 2026 &middot; Replaces earlier 57% uncapped override stack with unified 50% Max Channel Cap &amp; Sec 194H (2%) / GST ITC framework.</p>
    <div class="grid-2" style="margin-bottom:2px;">
      <div class="card white">
        <p style="margin-bottom:2px;"><span class="monogram">JM</span><strong>Jawahar R. Mallah</strong></p>
        <p style="font-size:7.6pt;color:#eb8b3a;font-weight:700;margin-bottom:2px;">System Architect &amp; Principal Systems Engineer (Author)</p>
        <p style="font-size:7.6pt;color:#474963;margin:0;">Authored territory lock rules, D1 payout ledger design, license controls &amp; unit-economics governance.</p>
      </div>
      <div class="card white">
        <p style="margin-bottom:2px;"><span class="monogram">PM</span><strong>Pushpa M</strong></p>
        <p style="font-size:7.6pt;color:#eb8b3a;font-weight:700;margin-bottom:2px;">Founder &amp; Managing Director, SmritiSys &amp; AITDL Networks</p>
        <p style="font-size:7.6pt;color:#474963;margin:0;">Executive Sponsor approving 50% payout ceiling, district charters &amp; quarterly settlement schedules.</p>
      </div>
    </div>
  </div>
</section>

<!-- PAGE 2: REVISED 50%-CAP STAR & TRACK PAYOUT MATRIX -->
<section class="page">
  <p class="eyebrow">01 &middot; Star Rating &amp; 3-Track Payout Matrix (50% Hard Cap)</p>
  <h2>Partner Tracks, 1&#9733;&ndash;5&#9733; Tiers &amp; Company Margin Stack (Excl. 18% GST).</h2>
  <p class="muted">Every new partner starts at <strong>3&#9733; Default</strong>. Total stacked channel payout (<strong>Closing Partner + Service Install Split + 5% District Override</strong>) NEVER exceeds <strong>50%</strong> of Net Realized Software Value.</p>

  <table>
    <thead>
      <tr>
        <th style="width:24%;">Partner Track / Tier</th>
        <th style="width:12%;">1&#9733;&ndash;2&#9733; Prob.</th>
        <th style="width:13%;">3&#9733; Default</th>
        <th style="width:12%;">4&#9733; Proven</th>
        <th style="width:12%;">5&#9733; Highest</th>
        <th style="width:13%;">Pro Ann (&#8377;24,999)</th>
        <th style="width:14%;">Pro Perp (&#8377;69,999)</th>
      </tr>
    </thead>
    <tbody>
      <tr>
        <td><strong>Sales &amp; Service Partner</strong></td>
        <td>25% / 30%</td>
        <td class="col-win"><strong>35% Launch</strong></td>
        <td><strong>40%</strong> <span class="muted">(6&ndash;10/q)</span></td>
        <td><strong>45%</strong> <span class="muted">(+5% Dist)</span></td>
        <td>&#8377;8,750 &ndash; &#8377;11,250<br><span class="muted">+&#8377;1,250 Dist (50% Cap)</span></td>
        <td>&#8377;17,500 (25% CapEx)<br><span class="muted">+&#8377;3,500 Dist (30% Cap)</span></td>
      </tr>
      <tr>
        <td><strong>Sales-Only Partner</strong></td>
        <td>20% / 25%</td>
        <td class="col-win"><strong>30% Launch</strong></td>
        <td><strong>35%</strong> <span class="muted">(+10% Svc)</span></td>
        <td><strong>40%</strong> <span class="muted">(&le;50% Cap)</span></td>
        <td>&#8377;7,500 &ndash; &#8377;10,000<br><span class="muted">+Up to 10% Service Split</span></td>
        <td>&#8377;17,500 (25% CapEx)<br><span class="muted">HQ / Svc Onboarding</span></td>
      </tr>
      <tr>
        <td><strong>Service &amp; Impl Partner</strong></td>
        <td>15% / 18%</td>
        <td class="col-win"><strong>20% Ref</strong></td>
        <td><strong>22% Ref</strong></td>
        <td><strong>25% Ref</strong></td>
        <td>&#8377;5,000&ndash;&#8377;6,250 Ref<br><span class="muted">+10% Install / 100% AMC</span></td>
        <td>&#8377;14,000 (20% CapEx)<br><span class="muted">+100% Campus LAN Fee</span></td>
      </tr>
      <tr>
        <td><strong>District Distributor (1/Dist)</strong></td>
        <td>35% Direct</td>
        <td class="col-win"><strong>40% / 5% Ovr</strong></td>
        <td><strong>45% / 5% Ovr</strong></td>
        <td><strong>50% / 5% Ovr</strong></td>
        <td>&#8377;10,000&ndash;&#8377;12,500<br><span class="muted">Direct or 5% PIN Ovr</span></td>
        <td>&#8377;21,000 (30% Cap)<br><span class="muted">Direct or 5% PIN Ovr</span></td>
      </tr>
      <tr>
        <td><strong>Year-2+ Renewal Trail</strong></td>
        <td>10% Trail</td>
        <td class="col-win"><strong>15% S&amp;S</strong></td>
        <td><strong>18% S&amp;S</strong></td>
        <td><strong>20% S&amp;S</strong></td>
        <td>&#8377;3,750&ndash;&#8377;5,000/yr<br><span class="muted">80%&ndash;85% HQ ARR</span></td>
        <td>N/A (CapEx)<br><span class="muted">Optional AMC Fee</span></td>
      </tr>
    </tbody>
  </table>

  <p class="eyebrow" style="margin-top:8px;">02 &middot; Complete SKU Reference Table (Showing Excl. GST Base vs Customer Incl. 18% GST Invoice)</p>
  <table>
    <thead>
      <tr>
        <th style="width:25%;">PrathamOne Plan</th>
        <th style="width:15%;">Base Price<br>(Excl. 18% GST)</th>
        <th style="width:15%;">Customer Invoice<br>(Incl. 18% GST)</th>
        <th style="width:15%;">Sales &amp; Svc<br>(3&#9733; 35% &ndash; 5&#9733; 45%)</th>
        <th style="width:15%;">Sales-Only<br>(3&#9733; 30% &ndash; 5&#9733; 40%)</th>
        <th style="width:15%;">Service Self-Ref /<br>Install (20%&ndash;25% / 10%)</th>
      </tr>
    </thead>
    <tbody>
      <tr>
        <td><strong>Campus Core (Self-Serve)</strong></td>
        <td>&#8377;9,999 / yr</td>
        <td>&#8377;11,799</td>
        <td>Web / 20% Ref</td>
        <td>Web Only</td>
        <td>&#8377;2,000 Ref</td>
      </tr>
      <tr>
        <td><strong>Starter Campus Annual</strong></td>
        <td>&#8377;14,999 / yr</td>
        <td>&#8377;17,699</td>
        <td>&#8377;5,250 &ndash; &#8377;6,750</td>
        <td>&#8377;4,500 &ndash; &#8377;6,000</td>
        <td>&#8377;3,000&ndash;&#8377;3,750 / &#8377;1,500</td>
      </tr>
      <tr>
        <td><strong>Starter Campus Perpetual</strong></td>
        <td>&#8377;39,999 once</td>
        <td>&#8377;47,199</td>
        <td>&#8377;10,000 (25% CapEx)</td>
        <td>&#8377;10,000 (25% CapEx)</td>
        <td>&#8377;8,000 (20% CapEx)</td>
      </tr>
      <tr>
        <td><strong>Professional Institute Annual</strong></td>
        <td><strong>&#8377;24,999 / yr</strong></td>
        <td>&#8377;29,499</td>
        <td><strong>&#8377;8,750 &ndash; &#8377;11,250</strong></td>
        <td><strong>&#8377;7,500 &ndash; &#8377;10,000</strong></td>
        <td><strong>&#8377;5,000&ndash;&#8377;6,250 / &#8377;2,500</strong></td>
      </tr>
      <tr>
        <td><strong>Professional Institute Perpetual</strong></td>
        <td><strong>&#8377;69,999 once</strong></td>
        <td>&#8377;82,599</td>
        <td><strong>&#8377;17,500 (25% CapEx)</strong></td>
        <td><strong>&#8377;17,500 (25% CapEx)</strong></td>
        <td><strong>&#8377;14,000 (20% CapEx)</strong></td>
      </tr>
    </tbody>
  </table>

  <div class="callout-green">
    <strong>Why Min 2 Partners/PIN + 3&#9733;&ndash;5&#9733; Tiers Work:</strong> Every PIN Code opens with <strong>minimum 2 certified seats (max 3)</strong> so coaching institutes always receive rapid local response while 30-day deal locks prevent poaching. Sales-Only closers pair with Service Partners (<code>30%+10%+5% Dist = 45%</code> at 3&#9733;, <code>35%+10%+5% = 50%</code> at 4&#9733;) strictly inside the <strong>50% Max Cap</strong>.
  </div>
</section>

<!-- PAGE 3: EXCLUDING GST VS INCLUDING GST — HOW IT WORKS IN INDIA -->
<section class="page">
  <p class="eyebrow">03 &middot; Tax &amp; GST Architecture (Mandatory Finance Governance)</p>
  <h2>Excluding GST vs Including GST: Exact Mechanics, Risk &amp; How It Works in India.</h2>
  <p class="muted">A side-by-side financial walkthrough explaining <strong>why commission MUST always be computed Excluding 18% GST</strong> and how payouts are settled under Indian GST ITC &amp; Income Tax <strong>Section 194H</strong>.</p>

  <table>
    <thead>
      <tr>
        <th style="width:28%;">Financial Metric (Pro Annual Example)</th>
        <th style="width:36%;">Policy Standard: EXCLUDING 18% GST (Base = &#8377;24,999)</th>
        <th style="width:36%;">Warning Case: If Paid INCLUDING GST (Gross = &#8377;29,499)</th>
      </tr>
    </thead>
    <tbody>
      <tr>
        <td><strong>1. Institute Invoice Collection</strong></td>
        <td>&#8377;24,999.00 + &#8377;4,499.82 GST = <strong>&#8377;29,498.82</strong></td>
        <td>&#8377;24,999.00 + &#8377;4,499.82 GST = <strong>&#8377;29,498.82</strong></td>
      </tr>
      <tr>
        <td><strong>2. Output GST Remitted to Govt (18%)</strong></td>
        <td>&#8377;4,499.82 (pass-through statutory tax)</td>
        <td>&#8377;4,499.82 (pass-through statutory tax)</td>
      </tr>
      <tr>
        <td><strong>3. Peak Channel Payout (50% Cap)</strong></td>
        <td class="col-win"><strong>50% of &#8377;24,999 = &#8377;12,499.50</strong> (&#8377;11,250 PIN + &#8377;1,250 Dist)</td>
        <td class="col-warn">50% of &#8377;29,498.82 = <strong>&#8377;14,749.41</strong> (+&#8377;2,250 paid on GST!)</td>
      </tr>
      <tr>
        <td><strong>4. Net Cash Retained by SmritiSys HQ</strong></td>
        <td class="col-win"><strong>&#8377;12,499.50 = True 50.0% Margin</strong></td>
        <td class="col-warn"><strong>&#8377;10,249.59 = Only 41.0% Retained (59% Leak!)</strong></td>
      </tr>
    </tbody>
  </table>

  <p class="eyebrow" style="margin-top:8px;">04 &middot; Step-by-Step: How Partner Payouts Work Under Indian GST &amp; Sec 194H TDS</p>
  <div class="grid-2">
    <div class="card white navy-left">
      <div class="card-tag">Scenario A &middot; Non-GST Partner (&lt;&#8377;20L Turnover)</div>
      <h3>Unregistered Partner / Individual Settlement</h3>
      <ul class="compact">
        <li><strong>Customer Pays SmritiSys:</strong> &#8377;24,999 + 18% GST = &#8377;29,498.82.</li>
        <li><strong>Commission Base (40% Slab 1):</strong> 40% &times; &#8377;24,999 = <strong>&#8377;9,999.60 Gross</strong>.</li>
        <li><strong>Income Tax TDS (Sec 194H):</strong> Effective FY 2025&ndash;27, statutory rate is <strong>2%</strong> once FY aggregate crosses &#8377;20,000 (20% under Sec 206AA if valid PAN missing).</li>
        <li><strong>Deduction &amp; Bank NEFT:</strong> &#8377;9,999.60 &minus; 2% TDS (&#8377;199.99) = <strong>&#8377;9,799.61 credited</strong> cleanly; Form 16A issued quarterly.</li>
        <li><strong>GST Handling:</strong> No GST charged by partner; SmritiSys remits full &#8377;4,499.82 Govt GST.</li>
      </ul>
    </div>
    <div class="card white green-left">
      <div class="card-tag">Scenario B &middot; GST-Registered Partner Firm (ITC Active)</div>
      <h3>B2B Tax Invoice + Full Input Tax Credit (ITC)</h3>
      <ul class="compact">
        <li><strong>Partner Raises Tax Invoice on SmritiSys:</strong> Commission Base <strong>&#8377;9,999.60</strong> + <strong>18% GST (&#8377;1,799.93)</strong> = <strong>&#8377;11,799.53 Invoice Total</strong>.</li>
        <li><strong>TDS Strictly Excl. GST:</strong> Under Sec 194H rules, <strong>2% TDS</strong> applies <em>only</em> to &#8377;9,999.60 (<strong>&#8377;199.99</strong>) &mdash; <strong>never on the 18% GST</strong> portion!</li>
        <li><strong>Bank Transfer to Partner:</strong> &#8377;11,799.53 &minus; &#8377;199.99 TDS = <strong>&#8377;11,599.54</strong> paid via NEFT/RTGS.</li>
        <li><strong>Net Cost to SmritiSys:</strong> SmritiSys claims <strong>100% GST ITC (&#8377;1,799.93)</strong> against output GST in GSTR-2B &rarr; <strong>Actual P&amp;L cost remains &#8377;9,999.60 (40% exact)</strong>!</li>
      </ul>
    </div>
  </div>

  <div class="callout">
    <strong>Compliance Takeaway:</strong> Whether a partner is GST-registered (billed <code>Base + 18% GST</code> with full ITC offset) or Non-GST (<code>Base</code> only), SmritiSys HQ's real economic commission cost is <strong>identical (capped at 50% of Excl.-GST revenue)</strong> &mdash; provided commissions are <em>always</em> calculated on <strong>Price Excluding GST</strong> (<code>Collected / 1.18</code>) and Sec 194H TDS (<code>2%</code> with PAN, above &#8377;20,000/FY) is deducted strictly on the pre-GST commission base.
  </div>
</section>

<!-- PAGE 4: MULTI-PARTNER PIN COVERAGE, SLA & ANTI-CONFLICT GOVERNANCE -->
<section class="page">
  <p class="eyebrow">05 &middot; Multi-Partner PIN Capacity &amp; Fair-Play Governance</p>
  <h2>Min 2 Partners Per PIN Code: Deal Locks, Quotas &amp; Lead Routing Rules.</h2>
  <p class="muted">Minimum 2 partners (up to 3 seats) per PIN ensures zero single-vendor bottleneck for coaching institutes while 30-day deal locks protect partner pipeline.</p>

  <div class="grid-2">
    <div class="card white navy-left">
      <div class="card-tag">Rule 01 &middot; PIN Density &amp; Credit Attribution</div>
      <h3>Min 2 / Max 3 Partners Per PIN Code</h3>
      <p style="font-size:8pt;margin:0;">Every 6-digit PIN maintains <strong>2&ndash;3 active partner seats</strong> (combining Sales &amp; Service, Sales-Only, and Service Partners). Deal credit follows the coaching institute&rsquo;s <strong>physical campus PIN</strong> and the partner holding a valid 30-day deal lock.</p>
    </div>
    <div class="card white accent-left">
      <div class="card-tag">Rule 02 &middot; Star Rating &amp; Scaling Quota</div>
      <h3>3&#9733; Default &rarr; 5&#9733; Highest Progression</h3>
      <p style="font-size:8pt;margin:0;">Partners launch at <strong>3&#9733; Default</strong>. Crossing 6 deals/qtr lifts effective rating to <strong>4&#9733;</strong> and 11+ deals to <strong>5&#9733;</strong> (plus HQ quality/NPS upgrades). <strong>Service Partners</strong> carry 0 sales quota; active PIN partners maintain min 2 deals/qtr.</p>
    </div>
    <div class="card white green-left">
      <div class="card-tag">Rule 03 &middot; Pipeline Shield</div>
      <h3>30-Day Registered Deal Lock</h3>
      <p style="font-size:8pt;margin:0;">Partners log prospects (Institute Name + Director Mobile + 6-digit PIN) on <code>prathamone.com/partners/portal/</code>. Valid entries lock ownership exclusively to that partner for <strong>30 days (+15 days on logged live demo)</strong> inside shared PIN territories.</p>
    </div>
    <div class="card white navy-left">
      <div class="card-tag">Rule 04 &middot; Star-Weighted Lead Routing</div>
      <h3>24-Hour SLA + Star Priority Dispatch</h3>
      <p style="font-size:8pt;margin:0;">Inbound web enquiries route first to the <strong>highest Star-rated active partner</strong> (with fair load-balancing on ties) inside that PIN with a <strong>24h callback SLA</strong>. Unclaimed leads auto-escalate to District Distributor / alternate seat.</p>
    </div>
  </div>

  <p class="eyebrow" style="margin-top:6px;">06 &middot; Channel Payout &amp; Commercial Safeguards Checklist</p>
  <table>
    <thead>
      <tr>
        <th style="width:28%;">Governance Check</th>
        <th style="width:36%;">Policy Enforcement Rule</th>
        <th style="width:36%;">Margin &amp; Audit Benefit</th>
      </tr>
    </thead>
    <tbody>
      <tr>
        <td><strong>Cumulative Slab Accrual</strong></td>
        <td>Once Deal #6 or #11 is crossed, <em>all subsequent deals</em> (#7&ndash;#10 at 40%, #12+ at 45%) keep the unlocked slab rate through quarter-end.</td>
        <td>Prevents deal-number cliff disputes and rewards high-velocity Q4 sprints cleanly.</td>
      </tr>
      <tr>
        <td><strong>Campus Core (&#8377;9,999) Boundary</strong></td>
        <td>Sold self-serve via web checkout / 20% referral links only; no field-partner quota obligation on micro accounts.</td>
        <td>Focuses field teams on Starter (&#8377;14,999) and Pro (&#8377;24,999) tickets.</td>
      </tr>
      <tr>
        <td><strong>Net Realization Trigger</strong></td>
        <td>Payouts accrue strictly after cleared bank/UPI settlement &mdash; zero exposure on bounced cheques or pending payment gateway holds.</td>
        <td>100% cash-flow positive channel payouts (settled 1st &amp; 16th of each month).</td>
      </tr>
      <tr>
        <td><strong>Perpetual vs Annual Stewardship</strong></td>
        <td>Perpetual CapEx (&#8377;39,999 / &#8377;69,999) capped at <strong>25% PIN + 5% Dist = 30% Cap</strong>; Annual includes <strong>3-Year Price Lock</strong>, &#8377;19,999/extra branch loyalty &amp; <strong>+2 Months Free</strong> campus referral.</td>
        <td>Protects multi-year ARR compounding so Partners and HQ earn more nurturing long-term renewals.</td>
      </tr>
    </tbody>
  </table>
</section>

<!-- PAGE 5: ENABLEMENT & ONBOARDING -->
<section class="page">
  <p class="eyebrow">07 &middot; Onboarding &amp; Territory Activation</p>
  <h2>Go Live as an Approved Partner or District Distributor in Under 5 Days.</h2>
  <p class="muted">Zero inventory deposit. We provide signed Windows builds, live sandbox dataset (<code>PA001-DEMO</code>), printed pitch collateral, and 8 AM&ndash;8 PM engineering support.</p>

  <div class="grid-3">
    <div class="card white navy-left">
      <div class="card-tag">Step 01 &amp; 02</div>
      <h3>Apply &amp; Lock PIN / District</h3>
      <p style="font-size:8pt;margin:0;">Register at <code>prathamone.com/partners/register/</code> selecting <strong>PIN Partner</strong>, <strong>District Distributor</strong>, or <strong>Implementation / Referral</strong> track with target PIN(s).</p>
    </div>
    <div class="card white accent-left">
      <div class="card-tag">Step 03 &amp; 04</div>
      <h3>Charter &amp; 90-Min Certification</h3>
      <p style="font-size:8pt;margin:0;">Complete availability call, sign digital charter (confirming 50% hard cap &amp; Excl.-GST rules), and receive <code>PA001-DEMO</code> training key.</p>
    </div>
    <div class="card white green-left">
      <div class="card-tag">Step 05</div>
      <h3>Close, Settle &amp; Scale</h3>
      <p style="font-size:8pt;margin:0;">Close institutes locally, receive bi-weekly NEFT payouts (net of 2% Sec 194H TDS or with 18% GST ITC invoice), and scale to 45% + 5% slabs.</p>
    </div>
  </div>

  <div style="background:#1a1a50;color:#ffffff;border-radius:10px;padding:18px 22px;margin-top:14px;">
    <p class="eyebrow" style="color:#f6ba86;margin-bottom:4px;">Reserve Your Protected Territory Today</p>
    <h2 style="color:#ffffff;margin-bottom:6px;">Apply Online or Speak With Our Channel Expansion Desk.</h2>
    <p style="color:#d8daee;font-size:8.6pt;margin-bottom:12px;">Allocations run strictly on first-approved, qualified-partner priority per 6-digit Postal PIN Code and per Administrative District.</p>
    <div class="grid-2" style="margin-bottom:0;">
      <div style="background:rgba(255,255,255,0.08);padding:10px 12px;border-radius:7px;">
        <strong style="color:#f6ba86;font-size:7.8pt;text-transform:uppercase;">Channel Partner Onboarding Desk</strong><br />
        <span style="font-size:8.5pt;">Phone / WhatsApp: <strong>+91 9323 023 007 &middot; +91 9324 117 007</strong><br />Email: <strong>partners@prathamone.com</strong> &middot; <strong>contact@prathamone.com</strong><br />Hours: <strong>Daily 8 AM &ndash; 8 PM IST</strong> &middot; <strong>https://prathamone.com/partners/</strong></span>
      </div>
      <div style="background:rgba(255,255,255,0.08);padding:10px 12px;border-radius:7px;">
        <strong style="color:#f6ba86;font-size:7.8pt;text-transform:uppercase;">Program Governance &amp; Leadership</strong><br />
        <span style="font-size:8.4pt;"><strong>Author &amp; System Architect:</strong> Jawahar R. Mallah<br /><strong>Founder &amp; Managing Director:</strong> Pushpa M<br /><strong>Organization:</strong> SmritiSys &amp; AITDL Networks<br /><strong>Policy Revision:</strong> {POLICY_VERSION} (50% Hard Payout Cap)</span>
      </div>
    </div>
  </div>
</section>

</body>
</html>
"""


def build_partner_pdf(pdf_path: Path) -> None:
    """Renders Revised Channel Partner Policy PDF with running headers/footers and metadata."""
    html = build_partner_pdf_html()
    temp_pdf = pdf_path.with_suffix(".raw.pdf")
    mark_uri = _file_b64_uri(OFFICIAL_MARK_SVG, "image/svg+xml")
    mark_img = f'<img src="{mark_uri}" style="height:12px;width:auto;vertical-align:-2px;margin-right:6px;" />'

    header_html = f"""
    <div style="width:100%;font-family:'Segoe UI',sans-serif;font-size:7.5pt;color:#60627a;
                padding:0 14mm 4px 14mm;border-bottom:1px solid #e1e2ec;
                display:flex;justify-content:space-between;align-items:center;">
      <span style="display:flex;align-items:center;">{mark_img}<strong style="color:#1a1a50;">PrathamOne EduOS</strong>&nbsp;&middot; Revised Channel &amp; GST Policy ({POLICY_VERSION})</span>
      <span style="color:#eb8b3a;font-weight:700;">50% Max Channel Cap &middot; Excl. 18% GST Base</span>
    </div>
    """

    footer_html = """
    <div style="width:100%;font-family:'Segoe UI',sans-serif;font-size:7.2pt;color:#60627a;
                padding:4px 14mm 0 14mm;border-top:1px solid #e1e2ec;
                display:flex;justify-content:space-between;align-items:center;">
      <span><strong style="color:#1a1a50;">Author:</strong> Jawahar R. Mallah &middot; <strong style="color:#1a1a50;">MD:</strong> Pushpa M &middot; SmritiSys &amp; AITDL Networks &middot; +91 9323 023 007</span>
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
            margin={"top": "20mm", "bottom": "19mm", "left": "14mm", "right": "14mm"},
        )
        browser.close()

    doc = fitz.open(str(temp_pdf))
    doc.set_metadata(
        {
            "title": f"PrathamOne EduOS {POLICY_VERSION} — Revised 50% Max Cap Channel Partner & GST Policy",
            "author": "Jawahar R. Mallah (System Architect) | Pushpa M (Founder & MD) — SmritiSys & AITDL Networks",
            "subject": "50% Hard Total Channel Payout Cap, PIN-Code / District Exclusivity, 20% Referral & Excl. vs Incl. 18% GST Rules",
            "keywords": "PrathamOne Partner, 50% Channel Cap, District Distributor, Excluding GST, Sec 194H TDS, Jawahar R. Mallah, Pushpa M",
            "creator": "SmritiSys & AITDL Networks (https://prathamone.com/partners/)",
        }
    )
    doc.save(str(pdf_path))
    doc.close()
    temp_pdf.unlink(missing_ok=True)


def _style_table(tbl, widths: list[float], rows: list[tuple[str, ...]], highlight_col: int = -1, highlight_row: int = -1) -> None:
    """Format PowerPoint table with Navy header and clean contrasting cells."""
    for i, w in enumerate(widths):
        tbl.columns[i].width = Inches(w)
    for r_idx, row in enumerate(rows):
        for c_idx, val in enumerate(row):
            cell = tbl.cell(r_idx, c_idx)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            cell.margin_left = Inches(0.08)
            cell.margin_right = Inches(0.08)
            cell.margin_top = Inches(0.04)
            cell.margin_bottom = Inches(0.04)
            cell.fill.solid()
            if r_idx == 0:
                cell.fill.fore_color.rgb = NAVY
            elif r_idx == highlight_row or c_idx == highlight_col:
                cell.fill.fore_color.rgb = EMERALD_BG
            elif r_idx % 2 == 1:
                cell.fill.fore_color.rgb = WHITE
            else:
                cell.fill.fore_color.rgb = BG_LIGHT
            p = cell.text_frame.paragraphs[0]
            p.text = val
            p.font.name = FONT_BODY
            p.font.size = Pt(10.5 if r_idx == 0 else 9.8)
            p.font.bold = r_idx == 0 or c_idx == 0 or r_idx == highlight_row or c_idx == highlight_col
            if r_idx == 0:
                p.font.color.rgb = WHITE
            elif r_idx == highlight_row or c_idx == highlight_col:
                p.font.color.rgb = RGBColor(20, 75, 58)
            else:
                p.font.color.rgb = INK


def build_partner_pptx(pptx_path: Path) -> None:
    """Generates a 7-slide Revised 50%-Cap Channel Partner & GST Analysis Deck."""
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    prs.core_properties.title = f"PrathamOne EduOS {POLICY_VERSION} — Revised 50% Max Cap Channel Partner & GST Deck"
    prs.core_properties.author = "Jawahar R. Mallah"
    prs.core_properties.subject = "50% Hard Channel Payout Cap, Referral Tier & Excl. vs Incl. 18% GST Rules"
    prs.core_properties.comments = (
        "Author & System Architect: Jawahar R. Mallah | Founder & Managing Director: Pushpa M | "
        "SmritiSys & AITDL Networks | https://prathamone.com/partners/"
    )

    blank = prs.slide_layouts[6]
    total = 7
    logo_w = 2.45

    fallback_png = pptx_path.with_suffix(".logo_fallback.png")
    _rasterize_svg(OFFICIAL_LOGO_SVG, fallback_png, width_px=2400)
    svg_part = Part(
        PackURI("/ppt/media/prathamone-eduos-logo.svg"),
        "image/svg+xml",
        prs.part.package,
        blob=OFFICIAL_LOGO_SVG.read_bytes(),
    )

    # SLIDE 1: REVISED 50% HARD CAP CHARTER COVER
    s1 = prs.slides.add_slide(blank)
    _rect(s1, 0, 0, 13.333, 7.5, BG_LIGHT)
    _rect(s1, 0, 0, 13.333, 0.42, NAVY)
    _rect(s1, 0, 0.42, 13.333, 0.04, ORANGE)
    _tb(s1, 0.6, 0.07, 8.2, 0.28, f"PRATHAMONE EduOS  ·  REVISED 50% CAP CHANNEL & GST CHARTER ({POLICY_VERSION})", size=9, color=WHITE, bold=True, anchor=MSO_ANCHOR.MIDDLE)
    _tb(s1, 9.0, 0.07, 3.73, 0.28, "prathamone.com/partners/  ·  +91 9323 023 007", size=9, color=RGBColor(246, 186, 134), bold=True, align=PP_ALIGN.RIGHT, anchor=MSO_ANCHOR.MIDDLE)

    _card(s1, 0.6, 0.72, 12.133, 6.02, fill=WHITE, border=ORANGE, radius_pt=1.5)
    _add_svg_picture(s1, prs, svg_part, fallback_png, 1.0, 1.12, 3.9)

    _tb(s1, 1.0, 2.15, 7.3, 0.30, "MIN 2 PARTNERS / PIN  ·  STAR TIERS (3★ DEFAULT → 5★)  ·  50% HARD CAP", size=10.0, color=ORANGE_DEEP, bold=True)
    _tb(s1, 1.0, 2.48, 7.3, 1.15, "3★–5★ Track Margins + Min 2 Partners/PIN = 50% Hard Channel Cap.", size=25, color=NAVY, bold=True)
    _tb(
        s1,
        1.0,
        3.68,
        7.1,
        1.05,
        "Built for rapid campus coverage across Sales & Service (35–45%), Sales-Only (30–40%), and Service & Impl (20–25% + 10% delivery) — guaranteeing ≥50% HQ margin Excl. 18% GST.",
        size=12,
        color=MUTED,
    )

    stats = [("3★ → 5★", "Default 3★ / Top 5★"), ("2–3 / PIN", "Min 2 Partners/PIN"), ("30%–45%", "Track Payout Slabs"), ("50% Max", "Hard Payout Cap")]
    for idx, (val, lbl) in enumerate(stats):
        bx = 1.0 + idx * 1.75
        _card(s1, bx, 4.95, 1.60, 1.35, fill=BG_LIGHT, border=BORDER)
        _rect(s1, bx, 4.95, 1.60, 0.06, NAVY if idx % 2 == 0 else ORANGE)
        _tb(s1, bx + 0.08, 5.15, 1.44, 0.52, val, size=18.5, color=NAVY, bold=True, align=PP_ALIGN.CENTER)
        _tb(s1, bx + 0.08, 5.72, 1.44, 0.42, lbl, size=9, color=MUTED, bold=True, align=PP_ALIGN.CENTER)

    _card(s1, 8.55, 1.05, 3.80, 5.25, fill=NAVY, border=NAVY)
    _tb(s1, 8.85, 1.28, 3.20, 0.30, "PROGRAM AUTHOR & LEADERSHIP", size=9.5, color=RGBColor(246, 186, 134), bold=True)
    _rect(s1, 8.85, 1.64, 3.20, 0.015, RGBColor(70, 74, 132))
    _tb(s1, 8.85, 1.85, 3.20, 0.32, "Jawahar R. Mallah", size=14.5, color=WHITE, bold=True)
    _tb(s1, 8.85, 2.18, 3.20, 0.32, "System Architect & Principal Systems Engineer", size=9.5, color=RGBColor(246, 186, 134), bold=True)
    _tb(s1, 8.85, 2.50, 3.20, 0.85, "Architect of 50% cap governance, territory lock rules & GST/TDS ledger math.", size=9.2, color=RGBColor(215, 218, 238))
    _rect(s1, 8.85, 3.45, 3.20, 0.015, RGBColor(70, 74, 132))
    _tb(s1, 8.85, 3.65, 3.20, 0.32, "Pushpa M", size=14.5, color=WHITE, bold=True)
    _tb(s1, 8.85, 3.98, 3.20, 0.32, "Founder & Managing Director", size=9.5, color=RGBColor(246, 186, 134), bold=True)
    _tb(s1, 8.85, 4.30, 3.20, 0.80, "Executive sponsor approving Indian PIN-Code & District distributorship charters.", size=9.2, color=RGBColor(215, 218, 238))
    _rect(s1, 8.85, 5.20, 3.20, 0.015, RGBColor(70, 74, 132))
    _tb(s1, 8.85, 5.38, 3.20, 0.72, "Desk: +91 9323 023 007  (8 AM–8 PM IST)\nEmail: partners@prathamone.com\nPortal: https://prathamone.com/partners/", size=9.2, color=WHITE, bold=True)

    _rect(s1, 0.6, 6.95, 12.133, 0.015, BORDER)
    _tb(s1, 0.6, 7.01, 10.9, 0.32, "Author: Jawahar R. Mallah  ·  MD: Pushpa M  ·  SmritiSys & AITDL Networks  ·  Policy Revised to 50% Max Cap", size=8.2, color=MUTED, anchor=MSO_ANCHOR.MIDDLE)
    _tb(s1, 11.6, 7.01, 1.133, 0.32, f"Slide 01 / {total:02d}", size=8.8, color=NAVY, bold=True, align=PP_ALIGN.RIGHT, anchor=MSO_ANCHOR.MIDDLE)

    # SLIDE 2: 3 PARTNER TRACKS & STAR RATING ARCHITECTURE
    s2 = prs.slides.add_slide(blank)
    _chrome(s2, prs, "01 · 3 Partner Tracks & 3★–5★ Architecture", "Sales & Service, Sales-Only, Service & Impl (Min 2 / PIN)", "All partners onboard at 3★ Default and climb to 5★; total stacked payout NEVER exceeds 50%.", 2, total, logo_w, svg_part, fallback_png)
    _feature_card(
        s2, 0.6, 1.95, 3.88, 4.55,
        "Track 1 · Sales & Service Partner",
        "Recommended Full-Stack (3★ → 5★)",
        "• 3★ Default: 35% upfront (1–5/qtr)\n• 4★ Proven: 40% (6–10 deals/qtr)\n• 5★ Highest: 45% (+5% Dist = 50%)\n• Min 2 Partners/PIN (max 3 seats)\n• 15%–20% Year-2+ renewal trail",
        NAVY,
    )
    _feature_card(
        s2, 4.72, 1.95, 3.88, 4.55,
        "Track 2 · Sales-Only Partner",
        "Pure Acquisition & Closing",
        "• 3★ Default: 30% → 4★ 35% → 5★ 40%\n• HQ or Service Partner delivers setup\n• Pairs cleanly inside 50% Cap (e.g. 35%+10% Svc+5% Dist = 50%)\n• 10%–15% Year-2+ renewal trail",
        ORANGE,
    )
    _feature_card(
        s2, 8.85, 1.95, 3.88, 4.55,
        "Track 3 · Service & Impl + Dist",
        "Zero Sales Quota / District Master",
        "• Service Partner: 3★ 20% → 5★ 25% ref + up to 10% install share + 100% LAN/AMC\n• District Distributor (1/Dist): 5% override + 40–50% direct (≤50% Cap)",
        EMERALD,
    )

    # SLIDE 3: REVISED 50%-CAP STAR & TRACK COMMISSION MATRIX
    s3 = prs.slides.add_slide(blank)
    _chrome(s3, prs, "02 · Star & Track ₹ Matrix", "Exact Payouts Per Track & Star Rating (Excl. 18% GST)", "Guarantees ≥50% HQ retained margin across Sales & Service, Sales-Only & Service tracks.", 3, total, logo_w, svg_part, fallback_png)
    rows_s3 = [
        ("Track / Plan (Excl. 18% GST)", "3★ Default", "4★ Proven", "5★ Highest", "Dist Ov (5%)", "Stack Cap", "Perp CapEx (25%)"),
        ("Sales & Service (Pro ₹24,999)", "35% (₹8,750)", "40% (₹10,000)", "45% (₹11,250)", "₹1,250", "50% (₹12,500)", "₹17,500 (₹69,999)"),
        ("Sales-Only (Pro ₹24,999)", "30% (₹7,500)", "35% (₹8,750)", "40% (₹10,000)", "₹1,250", "50% w/ Svc", "₹17,500 (₹69,999)"),
        ("Service & Impl (Pro ₹24,999)", "20% (₹5,000)", "22% (₹5,500)", "25% (₹6,250)", "+10% Install", "≤50% Paired", "₹14,000 Ref (20%)"),
        ("Starter Annual (₹14,999 S&S)", "35% (₹5,250)", "40% (₹6,000)", "45% (₹6,750)", "₹750", "50% (₹7,500)", "₹10,000 (₹39,999)"),
    ]
    tbl3 = s3.shapes.add_table(len(rows_s3), 7, Inches(0.6), Inches(1.92), Inches(12.133), Inches(3.45)).table
    _style_table(tbl3, [3.05, 1.4, 1.4, 1.5, 1.38, 1.75, 1.653], rows_s3, highlight_col=5)
    _card(s3, 0.6, 5.58, 12.133, 0.98, fill=AMBER_BG, border=ORANGE)
    _tb(s3, 0.85, 5.75, 11.6, 0.65, "Bottom-Line Check: Closing 12 Pro Annual deals in a quarter pays PIN Partner ₹11,250 × 12 = ₹1,35,000 + District Distributor ₹15,000 = ₹1,50,000 (50% Cap) — while SmritiSys retains ₹1,50,000 (50%) + 80%–85% recurring Year-2+ renewals.", size=10.5, color=NAVY, bold=True)

    # SLIDE 4: EXCLUDING GST VS INCLUDING GST — HOW IT WORKS IN INDIA
    s4 = prs.slides.add_slide(blank)
    _chrome(s4, prs, "03 · GST & Sec 194H Mechanics", "Excluding GST vs Including GST — Exact India Tax Comparison", "Why commissions MUST exclude 18% GST and how B2B GST ITC + 2% Sec 194H TDS work.", 4, total, logo_w, svg_part, fallback_png)
    rows_s4 = [
        ("Pro Annual Example (Customer Pays ₹29,498.82)", "Standard: EXCLUDING 18% GST (₹24,999)", "Warning: INCLUDING GST (₹29,499)"),
        ("Govt Output GST Remitted (18%)", "₹4,499.82 (Pass-through tax)", "₹4,499.82 (Pass-through tax)"),
        ("Max 50% Channel Payout (45% PIN + 5% Dist)", "₹12,499.50 (50.0% of base price)", "₹14,749.41 (+₹2,250 overpaid on tax!)"),
        ("Actual Net Margin Kept by SmritiSys HQ", "₹12,499.50 = True 50.0% Retained", "₹10,249.59 = Only 41.0% Retained (59% Leak!)"),
    ]
    tbl4 = s4.shapes.add_table(len(rows_s4), 3, Inches(0.6), Inches(1.88), Inches(12.133), Inches(2.25)).table
    _style_table(tbl4, [4.2, 4.0, 3.933], rows_s4, highlight_col=1)
    _feature_card(
        s4, 0.6, 4.30, 5.85, 2.35,
        "Case A · Non-GST Individual Partner",
        "No GST Invoice → 2% Sec 194H TDS Only",
        "• 40% Commission on ₹24,999 Base = ₹9,999.60 Gross\n• Deduct 2% TDS (Sec 194H, FY threshold ₹20,000; 20% if no PAN)\n• Net NEFT Payout: ₹9,799.61 (Quarterly Form 16A)\n• SmritiSys pays ₹4,499.82 output GST; P&L cost = ₹9,999.60",
        NAVY,
    )
    _feature_card(
        s4, 6.88, 4.30, 5.85, 2.35,
        "Case B · GST-Registered Partner Firm",
        "Commission + 18% GST Invoice (Full ITC Offset)",
        "• Partner bills ₹9,999.60 + 18% GST (₹1,799.93) = ₹11,799.53\n• Sec 194H 2% TDS applies ONLY to pre-GST ₹9,999.60 = ₹199.99\n• Bank NEFT: ₹11,799.53 − ₹199.99 TDS = ₹11,599.54\n• SmritiSys claims ₹1,799.93 ITC → Net HQ Cost still exact 40% (₹9,999.60)!",
        EMERALD,
    )

    # SLIDE 5: MULTI-PARTNER GOVERNANCE & ANTI-CONFLICT
    s5 = prs.slides.add_slide(blank)
    _chrome(s5, prs, "04 · Governance & Safeguards", "Min 2 Partners/PIN, 3★–5★ Progression & Deal Locks", "Clear fair-play mechanics so active territories thrive without channel disputes.", 5, total, logo_w, svg_part, fallback_png)
    _feature_card(s5, 0.6, 1.95, 5.85, 2.25, "Rule 01 · Min 2 Partners Per PIN Code", "2–3 Certified Seats Per Territory", "Every PIN carries min 2 active seats (max 3) so institutes never stall, while deal locks protect your closed prospects.", NAVY)
    _feature_card(s5, 6.88, 1.95, 5.85, 2.25, "Rule 02 · Star Tiers (3★ → 5★)", "Volume & Quality Star Progression", "New partners onboard at 3★ Default. 6+ deals/qtr earns 4★ and 11+ earns 5★ (0 sales quota for Service Partners).", ORANGE)
    _feature_card(s5, 0.6, 4.40, 5.85, 2.25, "Rule 03 · 30d Prospect Lock + 24h SLA", "Portal Pipeline Protection", "30-day deal lock (+15d demo extension). Inbound prathamone.com leads route to PIN Partner with 24h callback SLA.", EMERALD)
    _feature_card(s5, 6.88, 4.40, 5.85, 2.25, "Rule 04 · Cumulative Slab Integrity", "Deals #7–10 & #12+ Protected", "Crossing deal #6 unlocks 40% and #11 unlocks 45% across ALL remaining deals in that quarter (plus Campus Core web-only fence).", NAVY)

    # SLIDE 6: WHY COACHING DIRECTORS BUY FAST
    s6 = prs.slides.add_slide(blank)
    _chrome(s6, prs, "05 · Field Sales Advantage", "Why PrathamOne EduOS Closes Faster Than Cloud CRMs", "Four undeniable value proofs every partner demonstrates in 15 minutes.", 6, total, logo_w, svg_part, fallback_png)
    _feature_card(s6, 0.6, 1.95, 5.85, 2.25, "01 · Zero Lead Theft", "100% On-Campus PC + CodeX Masking", "Counsellors cannot export phone lists or leak enquiries. Turn Wi-Fi OFF during your demo for instant Director trust.", NAVY)
    _feature_card(s6, 6.88, 1.95, 5.85, 2.25, "02 · Massive 3-Yr TCO Savings", "Saves ₹1.5L–₹2.4L vs SaaS", "Replaces ₹4,000–₹7,500/mo cloud per-student billing with ₹24,999/yr unlimited campus ownership.", ORANGE)
    _feature_card(s6, 0.6, 4.40, 5.85, 2.25, "03 · Zero Re-Typing Risk", "1-Click Excel Migration + Statement PDF", "Imports existing spreadsheets cleanly and sends E2EE parent Statement PDF & Report Card links via prathamone.com.", EMERALD)
    _feature_card(s6, 6.88, 4.40, 5.85, 2.25, "04 · Multi-Branch Auto-Sync", "HMAC Hub Rollup + .edu v3 Vaults", "Signed executables, triple-key AES-256-GCM backups & unattended Zero-PII multi-branch KPI syncing.", NAVY)

    # SLIDE 7: APPLY TODAY
    s7 = prs.slides.add_slide(blank)
    _chrome(s7, prs, "06 · Apply & Lock Your Territory", "Reserve Your PIN Code, District or Referral Partnership", "First-approved, qualified-partner priority across India.", 7, total, logo_w, svg_part, fallback_png)
    _feature_card(s7, 0.6, 1.95, 3.85, 2.35, "Step 01 · Application", "Pick Track & Start at 3★", "Apply at prathamone.com/partners/register/ with PIN(s) & track (Sales & Service, Sales-Only, Service Partner or District).", NAVY)
    _feature_card(s7, 4.74, 1.95, 3.85, 2.35, "Step 02 · Certification", "90-Min Demo & Charter", "Complete availability verification call, sign 50%-cap charter, and activate PA001-DEMO sandbox kit.", ORANGE)
    _feature_card(s7, 8.88, 1.95, 3.85, 2.35, "Step 03 · Settlement", "Bi-Weekly NEFT / GST ITC", "Close campuses locally, track live accrual & TDS statements, and scale up to 45% + 5% slabs.", EMERALD)

    _card(s7, 0.6, 4.55, 12.133, 2.15, fill=NAVY, border=ORANGE, radius_pt=1.5)
    _tb(s7, 0.95, 4.75, 7.2, 0.30, "CHANNEL EXPANSION & DISTRIBUTOR DESK", size=9.5, color=RGBColor(246, 186, 134), bold=True)
    _tb(s7, 0.95, 5.05, 7.2, 0.48, "Lock Your Territory Before Another Applicant Claims It", size=19, color=WHITE, bold=True)
    _tb(s7, 0.95, 5.60, 7.2, 0.90, "Phone / WhatsApp: +91 9323 023 007  ·  +91 9324 117 007\nEmail: partners@prathamone.com  ·  contact@prathamone.com (Daily 8 AM – 8 PM IST)\nApply Online: https://prathamone.com/partners/register/", size=10.5, color=RGBColor(225, 228, 244))

    _card(s7, 8.45, 4.78, 3.95, 1.70, fill=RGBColor(35, 38, 102), border=RGBColor(95, 102, 168))
    _tb(s7, 8.65, 4.92, 3.55, 1.45, f"PROGRAM GOVERNANCE & AUTHOR\nSystem Architect: Jawahar R. Mallah\nFounder & MD: Pushpa M\nSmritiSys & AITDL Networks\nRevised Policy: {POLICY_VERSION} (50% Cap)", size=10, color=WHITE, bold=True)

    prs.save(str(pptx_path))
    fallback_png.unlink(missing_ok=True)


def main() -> None:
    COMMERCIAL_DIR.mkdir(parents=True, exist_ok=True)
    WEBONE_BROCHURES_DIR.mkdir(parents=True, exist_ok=True)

    pdf_out = COMMERCIAL_DIR / PARTNER_PDF_NAME
    pptx_out = COMMERCIAL_DIR / PARTNER_PPTX_NAME

    build_partner_pdf(pdf_out)
    build_partner_pptx(pptx_out)

    shutil.copy2(pdf_out, WEBONE_BROCHURES_DIR / PARTNER_PDF_NAME.replace("_", "-"))
    shutil.copy2(pptx_out, WEBONE_BROCHURES_DIR / PARTNER_PPTX_NAME.replace("_", "-"))

    print(f"Partner PDF generated : {pdf_out} ({pdf_out.stat().st_size} bytes)")
    print(f"Partner PPTX generated: {pptx_out} ({pptx_out.stat().st_size} bytes)")
    print(f"Web copies            : {WEBONE_BROCHURES_DIR}")


if __name__ == "__main__":
    main()
