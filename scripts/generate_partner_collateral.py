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
#  * @version     1.201.0
#  * @created     2026-12-01
#  * @updated     2026-12-03
#  *
#  * @description Generates PrathamOne EduOS Channel Partner (35% upfront + 10-15% target bonus,
#  */

from __future__ import annotations

import shutil
import sys
from pathlib import Path

import fitz
from playwright.sync_api import sync_playwright
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.opc.package import Part
from pptx.opc.packuri import PackURI
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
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


PARTNER_PDF_NAME = f"PrathamOne_EduOS_Channel_Partner_Policy_{PRODUCT_VERSION}.pdf"
PARTNER_PPTX_NAME = f"PrathamOne_EduOS_Channel_Partner_Deck_{PRODUCT_VERSION}.pptx"


def build_partner_pdf_html() -> str:
    """Constructs the 4-page A4 Channel Partner & District Distributor Policy PDF HTML."""
    logo_uri = _file_b64_uri(OFFICIAL_LOGO_SVG, "image/svg+xml")

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<title>PrathamOne EduOS {PRODUCT_VERSION} &mdash; Channel Partner &amp; District Distributor Policy</title>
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
    font-size: 9.4pt;
    line-height: 1.48;
    -webkit-print-color-adjust: exact;
    print-color-adjust: exact;
  }}
  .page {{ page-break-after: always; break-after: page; }}
  .page:last-child {{ page-break-after: auto; break-after: auto; }}
  .eyebrow {{ margin: 0 0 5px; color: #eb8b3a; font-size: 8pt; font-weight: 800; letter-spacing: 0.13em; text-transform: uppercase; }}
  h1 {{ margin: 0 0 8px; color: #1a1a50; font-size: 21pt; line-height: 1.15; letter-spacing: -0.02em; }}
  h2 {{ margin: 0 0 8px; color: #1a1a50; font-size: 15pt; line-height: 1.2; }}
  h3 {{ margin: 0 0 4px; color: #1a1a50; font-size: 10.5pt; }}
  p {{ margin: 0 0 7px; }}
  .muted {{ color: #60627a; }}
  .hero {{
    background: linear-gradient(135deg, #1a1a50 0%, #101039 100%);
    color: #ffffff;
    border-radius: 10px;
    padding: 22px 24px;
    margin-bottom: 14px;
    border-bottom: 4px solid #eb8b3a;
  }}
  .hero h1 {{ color: #ffffff; }}
  .hero p {{ color: #d8daee; font-size: 9.8pt; }}
  .logo-pill {{ display: inline-block; background: #ffffff; padding: 7px 13px; border-radius: 7px; margin-bottom: 12px; }}
  .logo-pill img {{ height: 32px; width: auto; display: block; }}
  .pill-row {{ display: flex; flex-wrap: wrap; gap: 6px; margin-top: 8px; }}
  .pill {{ padding: 4px 10px; border-radius: 999px; font-size: 7.8pt; font-weight: 700; background: rgba(255,255,255,0.12); color: #ffffff; border: 1px solid rgba(255,255,255,0.22); }}
  .pill.accent {{ background: #eb8b3a; border-color: #eb8b3a; }}
  .stat-row {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 9px; margin: 12px 0; }}
  .stat-box {{ background: #f8f8fc; border: 1px solid #e1e2ec; border-top: 3px solid #1a1a50; border-radius: 7px; padding: 9px; text-align: center; }}
  .stat-num {{ display: block; font-size: 14.5pt; font-weight: 800; color: #1a1a50; }}
  .stat-label {{ display: block; font-size: 7.4pt; color: #60627a; font-weight: 600; margin-top: 2px; }}
  .grid-2 {{ display: grid; grid-template-columns: 1fr 1fr; gap: 11px; margin-bottom: 11px; }}
  .grid-3 {{ display: grid; grid-template-columns: repeat(3, 1fr); gap: 10px; margin-bottom: 11px; }}
  .card {{ background: #f8f8fc; border: 1px solid #e1e2ec; border-radius: 8px; padding: 11px 13px; }}
  .card.white {{ background: #ffffff; }}
  .card.navy-left {{ border-left: 3.5px solid #1a1a50; }}
  .card.accent-left {{ border-left: 3.5px solid #eb8b3a; }}
  .card.green-left {{ border-left: 3.5px solid #32896e; background: #f4fbf8; }}
  .card-tag {{ font-size: 7.4pt; font-weight: 800; color: #eb8b3a; letter-spacing: 0.09em; text-transform: uppercase; margin-bottom: 3px; }}
  table {{ width: 100%; border-collapse: collapse; margin: 8px 0 11px; font-size: 8.3pt; }}
  th {{ background: #1a1a50; color: #ffffff; text-align: left; padding: 6.5px 8px; font-weight: 700; }}
  td {{ padding: 6px 8px; border-bottom: 1px solid #e1e2ec; vertical-align: top; }}
  tr:nth-child(even) td {{ background: #fafafe; }}
  .col-win {{ background: #f4fbf8 !important; color: #164e3f; font-weight: 700; }}
  .callout {{ background: #fff7ed; border: 1px solid #f7c99d; border-left: 4px solid #eb8b3a; border-radius: 7px; padding: 9px 12px; font-size: 8.5pt; margin: 8px 0; }}
  .author-box {{ background: #ffffff; border: 1.5px solid #1a1a50; border-radius: 9px; padding: 12px 14px; margin-top: 10px; }}
  .monogram {{ display: inline-grid; place-items: center; width: 24px; height: 24px; border-radius: 50%; background: #1a1a50; color: #ffffff; font-weight: 800; font-size: 8pt; border: 1.5px solid #eb8b3a; margin-right: 6px; }}
  ul.compact {{ margin: 4px 0 0; padding-left: 14px; }}
  ul.compact li {{ margin-bottom: 3px; font-size: 8.2pt; }}
</style>
</head>
<body>

<!-- PAGE 1: PROGRAM OVERVIEW & COMMISSION ARCHITECTURE -->
<section class="page">
  <div class="hero">
    <div class="logo-pill"><img src="{logo_uri}" alt="PrathamOne EduOS" /></div>
    <p class="eyebrow" style="color:#f6ba86;">Authorized Channel Policy &amp; Territory Charter &middot; {PRODUCT_VERSION}</p>
    <h1>Area-Wise PIN Code Partner &amp; Exclusive District Distributor Program.</h1>
    <p>Earn <strong>35% upfront commission</strong> plus <strong>10% to 15% quarterly target achievement bonus (up to 50% total Year-1 payout)</strong> representing India&rsquo;s campus-first coaching institute OS&mdash;with protected territory exclusivity per 6-digit PIN Code and per District.</p>
    <div class="pill-row">
      <span class="pill accent">35% Upfront Payout</span>
      <span class="pill">+10% to +15% Target Bonus</span>
      <span class="pill">1 Partner Per PIN Code</span>
      <span class="pill">1 Distributor Per District</span>
    </div>
  </div>

  <div class="stat-row">
    <div class="stat-box"><span class="stat-num">35%</span><span class="stat-label">Base Upfront Share</span></div>
    <div class="stat-box"><span class="stat-num">45%&ndash;50%</span><span class="stat-label">Target Bonus Total</span></div>
    <div class="stat-box"><span class="stat-num">7%</span><span class="stat-label">District Master Override</span></div>
    <div class="stat-box"><span class="stat-num">1 : 1</span><span class="stat-label">PIN &amp; District Lock</span></div>
  </div>

  <div class="grid-2">
    <div class="card navy-left">
      <div class="card-tag">Tier 1 &middot; Area Exclusive</div>
      <h3>PIN-Code Channel Partner (1 per PIN Code)</h3>
      <ul class="compact">
        <li>Exclusive selling rights inside your assigned <strong>6-digit Postal PIN Code(s)</strong>.</li>
        <li><strong>35% upfront commission</strong> within 7 days of net payment realization.</li>
        <li><strong>+10% to +15% quarterly retroactive bonus</strong> on hitting milestone volumes.</li>
        <li><strong>15%&ndash;20% annual renewal trail</strong> on Year-2+ renewals in active territories.</li>
      </ul>
    </div>
    <div class="card accent-left">
      <div class="card-tag">Tier 2 &middot; District Exclusive</div>
      <h3>District Distributor (1 per District)</h3>
      <ul class="compact">
        <li>Exclusive master franchise rights across one full <strong>Administrative District</strong>.</li>
        <li>Recruits, trains, and oversees all PIN-Code Channel Partners across the district.</li>
        <li>Earns <strong>40%&ndash;50% on direct closures</strong> in unassigned PINs / own accounts.</li>
        <li>Earns <strong>7% Master Override</strong> on every closure made by district PIN partners.</li>
      </ul>
    </div>
  </div>

  <div class="author-box">
    <div class="card-tag">Document Governance, Author Details &amp; Program Charter</div>
    <p style="font-size:8.2pt;color:#60627a;margin-bottom:8px;">Issued under SmritiSys &amp; AITDL Networks Partner Operations &middot; Effective December 2026 &middot; Edition {PRODUCT_VERSION}</p>
    <div class="grid-2" style="margin-bottom:4px;">
      <div class="card white">
        <p style="margin-bottom:3px;"><span class="monogram">JM</span><strong>Jawahar R. Mallah</strong></p>
        <p style="font-size:7.8pt;color:#eb8b3a;font-weight:700;margin-bottom:3px;">System Architect &amp; Principal Systems Engineer (Document Author)</p>
        <p style="font-size:7.8pt;color:#474963;margin:0;">Authored partner territory telemetry, lead-lock portal design, license entitlement rules &amp; technical onboarding SLAs.</p>
      </div>
      <div class="card white">
        <p style="margin-bottom:3px;"><span class="monogram">PM</span><strong>Pushpa M</strong></p>
        <p style="font-size:7.8pt;color:#eb8b3a;font-weight:700;margin-bottom:3px;">Founder &amp; Managing Director, SmritiSys &amp; AITDL Networks</p>
        <p style="font-size:7.8pt;color:#474963;margin:0;">Executive Sponsor approving PIN-code exclusivity charters, district distributorships &amp; settlement policies.</p>
      </div>
    </div>
  </div>
</section>

<!-- PAGE 2: COMMISSION PAYOUT MATRIX & UNIT ECONOMICS -->
<section class="page">
  <p class="eyebrow">01 &middot; Partner Payout &amp; Bonus Mathematics</p>
  <h2>35% Upfront + 10% to 15% Target Bonus (Calculated Excl. 18% GST).</h2>
  <p class="muted">All partner commissions and target overrides are computed strictly on <strong>Net Realized Software Value</strong> (invoice total excluding GST and gateway/bank deductions).</p>

  <table>
    <thead>
      <tr>
        <th style="width:24%;">Quarterly Achievement Slab</th>
        <th style="width:14%;">Upfront</th>
        <th style="width:18%;">Target Bonus</th>
        <th style="width:12%;">Total %</th>
        <th style="width:16%;">Pro Annual (&#8377;24,999)</th>
        <th style="width:16%;">Pro Perpetual (&#8377;49,999)</th>
      </tr>
    </thead>
    <tbody>
      <tr>
        <td><strong>Base Tier (1&ndash;5 Deals / Qtr)</strong></td>
        <td>35%</td>
        <td>0%</td>
        <td class="col-win">35%</td>
        <td><strong>&#8377;8,750</strong> / deal</td>
        <td><strong>&#8377;17,500</strong> / deal</td>
      </tr>
      <tr>
        <td><strong>Milestone Slab 1 (6&ndash;10 Deals / Qtr)</strong></td>
        <td>35%</td>
        <td>+10% (retroactive)</td>
        <td class="col-win">45%</td>
        <td><strong>&#8377;11,250</strong> / deal</td>
        <td><strong>&#8377;22,500</strong> / deal</td>
      </tr>
      <tr>
        <td><strong>Top Achiever Slab 2 (11+ Deals / Qtr)</strong></td>
        <td>35%</td>
        <td>+15% (retroactive)</td>
        <td class="col-win">50%</td>
        <td><strong>&#8377;12,500</strong> / deal</td>
        <td><strong>&#8377;25,000</strong> / deal</td>
      </tr>
    </tbody>
  </table>

  <p class="eyebrow" style="margin-top:10px;">02 &middot; Starter Campus Reference (&#8377;14,999 Annual / &#8377;29,999 Perpetual)</p>
  <table>
    <thead>
      <tr>
        <th style="width:30%;">Plan &amp; Achievement Tier</th>
        <th style="width:22%;">PIN Partner Upfront (35%)</th>
        <th style="width:24%;">With +10% Bonus (45%)</th>
        <th style="width:24%;">With +15% Bonus (50%)</th>
      </tr>
    </thead>
    <tbody>
      <tr>
        <td><strong>Starter Campus &mdash; Annual (&#8377;14,999)</strong></td>
        <td>&#8377;5,250</td>
        <td>&#8377;6,750</td>
        <td class="col-win">&#8377;7,500</td>
      </tr>
      <tr>
        <td><strong>Starter Campus &mdash; Perpetual (&#8377;29,999)</strong></td>
        <td>&#8377;10,500</td>
        <td>&#8377;13,500</td>
        <td class="col-win">&#8377;15,000</td>
      </tr>
    </tbody>
  </table>

  <p class="eyebrow" style="margin-top:10px;">03 &middot; Company Margin &amp; District Override Stack Verification</p>
  <table>
    <thead>
      <tr>
        <th style="width:28%;">Revenue Distribution Stack</th>
        <th style="width:24%;">Base Deal (35% Slab)</th>
        <th style="width:24%;">Target Met (45% Slab)</th>
        <th style="width:24%;">Peak Volume (50% Slab)</th>
      </tr>
    </thead>
    <tbody>
      <tr>
        <td><strong>PIN-Code Channel Partner</strong></td>
        <td>35%</td>
        <td>45% (35% + 10% bonus)</td>
        <td>50% (35% + 15% bonus)</td>
      </tr>
      <tr>
        <td><strong>District Distributor Override</strong></td>
        <td>7%</td>
        <td>7%</td>
        <td>7%</td>
      </tr>
      <tr>
        <td><strong>Total Channel Payout Cap</strong></td>
        <td>42%</td>
        <td>52%</td>
        <td>57% Max Cap</td>
      </tr>
      <tr>
        <td><strong>SmritiSys Net Retained Margin</strong></td>
        <td class="col-win">58% (R&amp;D + Support)</td>
        <td class="col-win">48% (R&amp;D + Support)</td>
        <td class="col-win">43% (High-Volume)</td>
      </tr>
    </tbody>
  </table>

  <div class="callout">
    <strong>Settlement Cycle &amp; TDS Compliance:</strong> Upfront 35% settlements run bi-weekly (1st and 16th of each month) within 7 days of cleared payment. Quarterly Target Bonuses (+10% / +15%) reconcile on the 10th following quarter close. Statutory TDS under Section 194H applies unless GST Tax Invoice is submitted by the partner firm.
  </div>
</section>

<!-- PAGE 3: TERRITORY EXCLUSIVITY & ANTI-CONFLICT GOVERNANCE -->
<section class="page">
  <p class="eyebrow">04 &middot; Territory Protection &amp; Fair Play Governance</p>
  <h2>Zero Territory Conflict: PIN Code Exclusivity &amp; District Charter Rules.</h2>
  <p class="muted">Exclusivity creates trust only when paired with clear territory boundaries and active-performance clauses so promising coaching districts never stagnate.</p>

  <div class="grid-2">
    <div class="card white navy-left">
      <div class="card-tag">Rule 01 &middot; Credit Attribution</div>
      <h3>Physical Campus PIN Code Rule</h3>
      <p style="font-size:8.3pt;margin:0;">Commission credit follows the <strong>coaching institute&rsquo;s physical primary campus PIN Code</strong> verified on KYC &amp; installation address&mdash;never where an off-site meeting occurred. Multi-branch expansions in external PINs split 50/50 if local installation support is handled by the destination PIN Partner.</p>
    </div>
    <div class="card white accent-left">
      <div class="card-tag">Rule 02 &middot; Anti-Hoarding Quota</div>
      <h3>90-Day Performance Activation</h3>
      <p style="font-size:8.3pt;margin:0;">After a 45-day ramp-up period, a PIN-Code Partner retains exclusive lock by closing at least <strong>2 paid institutes per quarter</strong>. Two consecutive zero-activation quarters automatically convert the PIN to Open status. District Distributors retain exclusivity by covering 50%+ district PINs or hitting district revenue minimums.</p>
    </div>
    <div class="card white green-left">
      <div class="card-tag">Rule 03 &middot; Pipeline Protection</div>
      <h3>30-Day Registered Lead Lock</h3>
      <p style="font-size:8.3pt;margin:0;">Partners register prospects (Institute Name + Director Mobile + Campus PIN) on the Partner Hub. Valid registrations freeze the account for <strong>30 calendar days</strong> (auto-extended 15 days upon logged live demo), protecting deal ownership against overlapping field reps.</p>
    </div>
    <div class="card white navy-left">
      <div class="card-tag">Rule 04 &middot; Web Enquiries</div>
      <h3>24-Hour Inbound Lead Routing SLA</h3>
      <p style="font-size:8.3pt;margin:0;">Inbound demo requests arriving via <code>prathamone.com</code> inside an assigned PIN Code route immediately to that PIN Partner with a <strong>24-hour first-contact SLA</strong>. Missed SLAs escalate to the District Distributor or HQ Sales Desk (15% assisted onboarding share if HQ closes alone).</p>
    </div>
  </div>

  <p class="eyebrow" style="margin-top:8px;">05 &middot; Role Responsibilities Matrix</p>
  <table>
    <thead>
      <tr>
        <th style="width:26%;">Operational Responsibility</th>
        <th style="width:26%;">PIN-Code Channel Partner</th>
        <th style="width:24%;">District Distributor</th>
        <th style="width:24%;">SmritiSys HQ Desk</th>
      </tr>
    </thead>
    <tbody>
      <tr>
        <td><strong>Institute Demos &amp; Closing</strong></td>
        <td>Primary field visits &amp; demos</td>
        <td>Open PINs &amp; enterprise deals</td>
        <td>Escalation engineering support</td>
      </tr>
      <tr>
        <td><strong>Installation &amp; Wi-Fi SSL</strong></td>
        <td>On-site Setup &amp; LAN trust</td>
        <td>Audit &amp; partner mentoring</td>
        <td>Signed EXE &amp; license generation</td>
      </tr>
      <tr>
        <td><strong>Excel Data Migration</strong></td>
        <td>Collect sheets from institute</td>
        <td>Assist bulk district rollouts</td>
        <td>Free smart validation &amp; load</td>
      </tr>
      <tr>
        <td><strong>Sub-Partner Recruitment</strong></td>
        <td>No (Focuses on institutes)</td>
        <td>Yes (Recruits per PIN Code)</td>
        <td>Final KYC &amp; charter sign-off</td>
      </tr>
    </tbody>
  </table>
</section>

<!-- PAGE 4: ONBOARDING & CHARTER APPLICATION -->
<section class="page">
  <p class="eyebrow">06 &middot; Partner Enablement &amp; 5-Step Onboarding</p>
  <h2>Launch Your Protected Territory in Under 5 Days.</h2>
  <p class="muted">We supply complete demo kits, live sandbox credentials (<code>PA001-DEMO</code>), printed pitch collateral, and direct access to our engineering specialists.</p>

  <div class="grid-3">
    <div class="card white navy-left">
      <div class="card-tag">Step 01 &amp; 02</div>
      <h3>Apply &amp; Lock PIN / District</h3>
      <p style="font-size:8.2pt;margin:0;">Submit your application at <code>prathamone.com/partners/register/</code> specifying your Target <strong>District</strong> and primary <strong>6-Digit PIN Code(s)</strong>.</p>
    </div>
    <div class="card white accent-left">
      <div class="card-tag">Step 03 &amp; 04</div>
      <h3>Charter &amp; 2-Day Certification</h3>
      <p style="font-size:8.2pt;margin:0;">Execute digital PIN/District exclusivity letter, complete a 90-minute Wi-Fi-off demo walkthrough, and receive your Partner Demo Key.</p>
    </div>
    <div class="card white green-left">
      <div class="card-tag">Step 05</div>
      <h3>Close &amp; Receive 35% + Bonus</h3>
      <p style="font-size:8.2pt;margin:0;">Start closing institutes inside your territory, receive 35% upfront payouts within 7 days, and track quarterly +10%/+15% target milestones.</p>
    </div>
  </div>

  <div style="background:#1a1a50;color:#ffffff;border-radius:10px;padding:18px 22px;margin-top:12px;">
    <p class="eyebrow" style="color:#f6ba86;margin-bottom:4px;">Reserve Your PIN Code or District Today</p>
    <h2 style="color:#ffffff;margin-bottom:6px;">Apply Online or Speak With Our Channel Expansion Desk.</h2>
    <p style="color:#d8daee;font-size:8.8pt;margin-bottom:12px;">Territory allocations operate strictly on a first-approved, qualified-partner basis per PIN Code and per District.</p>
    <div class="grid-2" style="margin-bottom:0;">
      <div style="background:rgba(255,255,255,0.08);padding:10px 12px;border-radius:7px;">
        <strong style="color:#f6ba86;font-size:8pt;text-transform:uppercase;">Channel Partner Onboarding Desk</strong><br />
        <span style="font-size:8.8pt;">Phone / WhatsApp: <strong>+91 9323 023 007 &middot; +91 9324 117 007</strong><br />Email: <strong>partners@prathamone.com</strong> &middot; <strong>contact@prathamone.com</strong><br />Hours: <strong>Daily 8 AM &ndash; 8 PM IST</strong> &middot; <strong>https://prathamone.com/partners/</strong></span>
      </div>
      <div style="background:rgba(255,255,255,0.08);padding:10px 12px;border-radius:7px;">
        <strong style="color:#f6ba86;font-size:8pt;text-transform:uppercase;">Document Authority &amp; Leadership</strong><br />
        <span style="font-size:8.5pt;"><strong>Author &amp; System Architect:</strong> Jawahar R. Mallah<br /><strong>Founder &amp; Managing Director:</strong> Pushpa M<br /><strong>Organization:</strong> SmritiSys &amp; AITDL Networks<br /><strong>Edition:</strong> Coaching Institute Edition ({PRODUCT_VERSION})</span>
      </div>
    </div>
  </div>
</section>

</body>
</html>
"""


def build_partner_pdf(pdf_path: Path) -> None:
    """Renders Channel Partner Policy PDF with running headers/footers and metadata."""
    html = build_partner_pdf_html()
    temp_pdf = pdf_path.with_suffix(".raw.pdf")
    mark_uri = _file_b64_uri(OFFICIAL_MARK_SVG, "image/svg+xml")
    mark_img = f'<img src="{mark_uri}" style="height:12px;width:auto;vertical-align:-2px;margin-right:6px;" />'

    header_html = f"""
    <div style="width:100%;font-family:'Segoe UI',sans-serif;font-size:7.5pt;color:#60627a;
                padding:0 14mm 4px 14mm;border-bottom:1px solid #e1e2ec;
                display:flex;justify-content:space-between;align-items:center;">
      <span style="display:flex;align-items:center;">{mark_img}<strong style="color:#1a1a50;">PrathamOne EduOS</strong>&nbsp;&middot; Channel Partner &amp; Distributor Policy ({PRODUCT_VERSION})</span>
      <span style="color:#eb8b3a;font-weight:700;">35% Upfront + 10&ndash;15% Bonus &middot; prathamone.com/partners/</span>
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
            "title": f"PrathamOne EduOS {PRODUCT_VERSION} — Channel Partner & District Distributor Policy",
            "author": "Jawahar R. Mallah (System Architect) | Pushpa M (Founder & MD) — SmritiSys & AITDL Networks",
            "subject": "35% Upfront + 10-15% Target Bonus, PIN-Code Exclusivity & District Distributor Charter",
            "keywords": "PrathamOne Partner, PIN Code Exclusive, District Distributor, Channel Commission, Jawahar R. Mallah, Pushpa M",
            "creator": "SmritiSys & AITDL Networks (https://prathamone.com/partners/)",
        }
    )
    doc.save(str(pdf_path))
    doc.close()
    temp_pdf.unlink(missing_ok=True)


def build_partner_pptx(pptx_path: Path) -> None:
    """Generates a 6-slide Channel Partner & District Distributor Deck with native OOXML SVG, headers & footers."""
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    prs.core_properties.title = f"PrathamOne EduOS {PRODUCT_VERSION} — Channel Partner & District Distributor Program"
    prs.core_properties.author = "Jawahar R. Mallah"
    prs.core_properties.subject = "35% Upfront + 10-15% Target Bonus, PIN-Code Exclusivity & 1-Per-District Distribution"
    prs.core_properties.comments = (
        "Author & System Architect: Jawahar R. Mallah | Founder & Managing Director: Pushpa M | "
        "SmritiSys & AITDL Networks | https://prathamone.com/partners/"
    )

    blank = prs.slide_layouts[6]
    total = 6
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
    _tb(s1, 0.6, 0.07, 8.2, 0.28, f"PRATHAMONE EduOS  ·  CHANNEL PARTNER & DISTRIBUTOR CHARTER ({PRODUCT_VERSION})", size=9, color=WHITE, bold=True, anchor=MSO_ANCHOR.MIDDLE)
    _tb(s1, 9.0, 0.07, 3.73, 0.28, "prathamone.com/partners/  ·  +91 9323 023 007", size=9, color=RGBColor(246, 186, 134), bold=True, align=PP_ALIGN.RIGHT, anchor=MSO_ANCHOR.MIDDLE)

    _card(s1, 0.6, 0.72, 12.133, 6.02, fill=WHITE, border=ORANGE, radius_pt=1.5)
    _add_svg_picture(s1, prs, svg_part, fallback_png, 1.0, 1.12, 3.9)

    _tb(s1, 1.0, 2.15, 7.2, 0.30, "AREA-WISE PIN CODE PARTNER & DISTRICT DISTRIBUTOR MODEL", size=10.5, color=ORANGE_DEEP, bold=True)
    _tb(s1, 1.0, 2.48, 7.3, 1.15, "Earn 35% Upfront + Up to 15% Target Achievement Bonus.", size=29, color=NAVY, bold=True)
    _tb(
        s1,
        1.0,
        3.68,
        7.1,
        1.05,
        "Exclusive 1-partner-per-PIN-Code & 1-distributor-per-District territory protection. Represent India's campus-first coaching OS with zero inventory cost and bi-weekly payouts.",
        size=12.5,
        color=MUTED,
    )

    stats = [("35%", "Base Upfront"), ("45%–50%", "Target Bonus Total"), ("7%", "District Override"), ("1 : 1", "PIN & District Lock")]
    for idx, (val, lbl) in enumerate(stats):
        bx = 1.0 + idx * 1.75
        _card(s1, bx, 4.95, 1.60, 1.35, fill=BG_LIGHT, border=BORDER)
        _rect(s1, bx, 4.95, 1.60, 0.06, NAVY if idx % 2 == 0 else ORANGE)
        _tb(s1, bx + 0.1, 5.15, 1.40, 0.55, val, size=20, color=NAVY, bold=True, align=PP_ALIGN.CENTER)
        _tb(s1, bx + 0.1, 5.72, 1.40, 0.42, lbl, size=9.2, color=MUTED, bold=True, align=PP_ALIGN.CENTER)

    _card(s1, 8.55, 1.05, 3.80, 5.25, fill=NAVY, border=NAVY)
    _tb(s1, 8.85, 1.28, 3.20, 0.30, "PROGRAM AUTHOR & LEADERSHIP", size=9.5, color=RGBColor(246, 186, 134), bold=True)
    _rect(s1, 8.85, 1.64, 3.20, 0.015, RGBColor(70, 74, 132))
    _tb(s1, 8.85, 1.85, 3.20, 0.32, "Jawahar R. Mallah", size=14.5, color=WHITE, bold=True)
    _tb(s1, 8.85, 2.18, 3.20, 0.32, "System Architect & Principal Systems Engineer", size=9.5, color=RGBColor(246, 186, 134), bold=True)
    _tb(s1, 8.85, 2.50, 3.20, 0.85, "Architect of Partner Hub lead-lock workflows, PIN/District territory rules & license activation governance.", size=9.2, color=RGBColor(215, 218, 238))
    _rect(s1, 8.85, 3.45, 3.20, 0.015, RGBColor(70, 74, 132))
    _tb(s1, 8.85, 3.65, 3.20, 0.32, "Pushpa M", size=14.5, color=WHITE, bold=True)
    _tb(s1, 8.85, 3.98, 3.20, 0.32, "Founder & Managing Director", size=9.5, color=RGBColor(246, 186, 134), bold=True)
    _tb(s1, 8.85, 4.30, 3.20, 0.80, "Founder of SmritiSys & AITDL Networks; executive sponsor for Indian PIN-Code & District distributorships.", size=9.2, color=RGBColor(215, 218, 238))
    _rect(s1, 8.85, 5.20, 3.20, 0.015, RGBColor(70, 74, 132))
    _tb(s1, 8.85, 5.38, 3.20, 0.72, "Desk: +91 9323 023 007  (8 AM–8 PM IST)\nEmail: partners@prathamone.com\nPortal: https://prathamone.com/partners/", size=9.2, color=WHITE, bold=True)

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
    # SLIDE 2: TWO-TIER TERRITORY ARCHITECTURE
    # -------------------------------------------------------------------------
    s2 = prs.slides.add_slide(blank)
    _chrome(s2, prs, "01 · Exclusive Territory Structure", "PIN-Code Channel Partner vs District Distributor", "Clear territory separation ensuring zero internal channel conflict.", 2, total, logo_w, svg_part, fallback_png)
    _feature_card(
        s2, 0.6, 1.95, 5.85, 4.55,
        "Tier 1 · PIN-Code Channel Partner",
        "1 Partner Per 6-Digit PIN Code",
        "• Exclusive selling rights within assigned postal PIN Code(s)\n• 35% upfront commission on every Year-1 & Perpetual license\n• +10% (6–10 deals/qtr) to +15% (11+ deals/qtr) target bonus\n• Total up to 50% Year-1 payout + 15%–20% Year-2+ renewal trail\n• Conducts live Wi-Fi-off demos & on-site Windows Setup/SSL",
        NAVY,
    )
    _feature_card(
        s2, 6.88, 1.95, 5.85, 4.55,
        "Tier 2 · Exclusive District Distributor",
        "1 Distributor Per Administrative District",
        "• Master exclusivity across an entire district (e.g., Pune, Kota, Patna)\n• Recruits, trains & manages PIN-Code Channel Partners across district\n• Earns 40%–50% on direct closures in open PINs / direct accounts\n• Earns 7% Master Override on ALL district PIN-partner closures\n• Quarterly district target ensures active PIN coverage across city",
        ORANGE,
    )

    # -------------------------------------------------------------------------
    # SLIDE 3: COMMISSION & EARNINGS CALCULATOR TABLE
    # -------------------------------------------------------------------------
    s3 = prs.slides.add_slide(blank)
    _chrome(s3, prs, "02 · Commission & Target Bonus Slabs", "Exact ₹ Earnings Per License (Excl. 18% GST)", "Bi-weekly 35% upfront payouts + retroactive quarterly target bonuses.", 3, total, logo_w, svg_part, fallback_png)
    rows = [
        ("Quarterly Slab / Plan", "Base (35%)", "Slab 1 (+10% = 45%)", "Slab 2 (+15% = 50%)", "District Override"),
        ("Starter Annual (₹14,999)", "₹5,250", "₹6,750 / deal", "₹7,500 / deal", "7% (₹1,050)"),
        ("Starter Perpetual (₹29,999)", "₹10,500", "₹13,500 / deal", "₹15,000 / deal", "7% (₹2,100)"),
        ("Pro Annual (₹24,999)", "₹8,750", "₹11,250 / deal", "₹12,500 / deal", "7% (₹1,750)"),
        ("Pro Perpetual (₹49,999)", "₹17,500", "₹22,500 / deal", "₹25,000 / deal", "7% (₹3,500)"),
    ]
    tbl = s3.shapes.add_table(len(rows), 5, Inches(0.6), Inches(1.95), Inches(12.133), Inches(3.35)).table
    widths = [3.333, 2.0, 2.4, 2.4, 2.0]
    for i, w in enumerate(widths):
        tbl.columns[i].width = Inches(w)
    for r_idx, row in enumerate(rows):
        for c_idx, val in enumerate(row):
            cell = tbl.cell(r_idx, c_idx)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            cell.fill.solid()
            cell.fill.fore_color.rgb = NAVY if r_idx == 0 else (EMERALD_BG if c_idx == 3 else (WHITE if r_idx % 2 == 1 else BG_LIGHT))
            p = cell.text_frame.paragraphs[0]
            p.text = val
            p.font.name = FONT_BODY
            p.font.size = Pt(11 if r_idx == 0 else 10.5)
            p.font.bold = r_idx == 0 or c_idx in (0, 3)
            p.font.color.rgb = WHITE if r_idx == 0 else (RGBColor(20, 75, 58) if c_idx == 3 else INK)

    _card(s3, 0.6, 5.55, 12.133, 1.05, fill=AMBER_BG, border=ORANGE)
    _tb(s3, 0.85, 5.72, 11.6, 0.72, "Example Monthly Income: Closing 12 Pro Annual deals in a quarter pays ₹12,500 × 12 = ₹1,50,000 to a PIN Partner — while SmritiSys retains 43%–58% healthy margin across every slab.", size=11, color=NAVY, bold=True)

    # -------------------------------------------------------------------------
    # SLIDE 4: ANTI-CONFLICT & TERRITORY GOVERNANCE RULES
    # -------------------------------------------------------------------------
    s4 = prs.slides.add_slide(blank)
    _chrome(s4, prs, "03 · Governance & Dispute Prevention", "Four Safeguards Protecting Partners & Campus Pipelines", "Built into the Partner Charter so active territories thrive without poaching.", 4, total, logo_w, svg_part, fallback_png)
    _feature_card(s4, 0.6, 1.95, 5.85, 2.25, "Rule 01 · Physical Address Rule", "Campus PIN Code Governs Credit", "Credit is assigned strictly by the coaching institute's physical campus PIN Code verified on setup KYC — preventing cross-border disputes.", NAVY)
    _feature_card(s4, 6.88, 1.95, 5.85, 2.25, "Rule 02 · Use-It-or-Open-It Quota", "90-Day Territory Activation", "Maintain exclusivity with >=2 paid activations per quarter (after 45-day ramp-up). Two consecutive 0-sale quarters revert PIN to Open.", ORANGE)
    _feature_card(s4, 0.6, 4.40, 5.85, 2.25, "Rule 03 · Partner Hub Lock", "30-Day Registered Lead Lock", "Log Institute + Director phone + Campus PIN in the portal to lock ownership for 30 days (+15 days upon logged live demo).", EMERALD)
    _feature_card(s4, 6.88, 4.40, 5.85, 2.25, "Rule 04 · Web Inbound SLA", "24-Hr Routing From prathamone.com", "Online demo enquiries in locked PINs route to the PIN Partner with 24h callback SLA; missed SLAs escalate to District Distributor / HQ.", NAVY)

    # -------------------------------------------------------------------------
    # SLIDE 5: WHY COACHING DIRECTORS SAY YES FAST
    # -------------------------------------------------------------------------
    s5 = prs.slides.add_slide(blank)
    _chrome(s5, prs, "04 · Sales Advantage in the Field", "Why PrathamOne EduOS Closes Faster Than Cloud CRMs", "Four undeniable value proofs every partner demonstrates in 15 minutes.", 5, total, logo_w, svg_part, fallback_png)
    _feature_card(s5, 0.6, 1.95, 5.85, 2.25, "01 · Zero Lead Theft", "100% Stored on Campus PC + CodeX", "Counsellors cannot export phone lists or leaks. Show CodeX masking live + Wi-Fi turned OFF to win instant Director trust.", NAVY)
    _feature_card(s5, 6.88, 1.95, 5.85, 2.25, "02 · Huge Financial ROI", "Saves ₹1.5L–₹2.4L Over 3 Years", "Replaces ₹4,000–₹7,500/mo cloud per-student SaaS bills with predictable campus ownership and unlimited LAN desks.", ORANGE)
    _feature_card(s5, 0.6, 4.40, 5.85, 2.25, "03 · Zero Re-Typing Risk", "Excel 1-Click Migration (15 Mins)", "Institutes switch mid-term cleanly from spreadsheets with HQ's complimentary Excel cleanup & import onboarding.", EMERALD)
    _feature_card(s5, 6.88, 4.40, 5.85, 2.25, "04 · Tamper-Proof Security", "Authenticode EXE & .edu v3 Vaults", "Signed executables verify cleanly on Windows; triple-key AES-256-GCM backups guarantee ownership forever.", NAVY)

    # -------------------------------------------------------------------------
    # SLIDE 6: ONBOARDING & APPLY TODAY
    # -------------------------------------------------------------------------
    s6 = prs.slides.add_slide(blank)
    _chrome(s6, prs, "05 · Apply & Lock Your Territory", "Go Live as an Approved PIN Partner or District Distributor", "First-approved, qualified-partner priority per PIN Code and District.", 6, total, logo_w, svg_part, fallback_png)
    _feature_card(s6, 0.6, 1.95, 3.85, 2.35, "Step 01 · Application", "Submit PIN Code / District", "Apply online at prathamone.com/partners/register/ with your 6-digit PIN Code(s) and District details.", NAVY)
    _feature_card(s6, 4.74, 1.95, 3.85, 2.35, "Step 02 · Certification", "90-Min Demo Training & Key", "Complete territory approval call, sign charter, and unlock PA001-DEMO training sandbox & brochure kit.", ORANGE)
    _feature_card(s6, 8.88, 1.95, 3.85, 2.35, "Step 03 · Earnings", "35% Upfront + Quarterly Bonus", "Close coaching institutes, receive payouts within 7 days, and scale up to 45%–50% total payouts.", EMERALD)

    _card(s6, 0.6, 4.55, 12.133, 2.15, fill=NAVY, border=ORANGE, radius_pt=1.5)
    _tb(s6, 0.95, 4.75, 7.2, 0.30, "CHANNEL EXPANSION & DISTRIBUTOR DESK", size=9.5, color=RGBColor(246, 186, 134), bold=True)
    _tb(s6, 0.95, 5.05, 7.2, 0.48, "Lock Your Territory Before Another Applicant Claims It", size=19, color=WHITE, bold=True)
    _tb(s6, 0.95, 5.60, 7.2, 0.90, "Phone / WhatsApp: +91 9323 023 007  ·  +91 9324 117 007\nEmail: partners@prathamone.com  ·  contact@prathamone.com (Daily 8 AM – 8 PM IST)\nApply Online: https://prathamone.com/partners/register/", size=10.5, color=RGBColor(225, 228, 244))

    _card(s6, 8.45, 4.78, 3.95, 1.70, fill=RGBColor(35, 38, 102), border=RGBColor(95, 102, 168))
    _tb(s6, 8.65, 4.92, 3.55, 1.45, "PROGRAM GOVERNANCE & AUTHOR\nSystem Architect: Jawahar R. Mallah\nFounder & MD: Pushpa M\nSmritiSys & AITDL Networks\nRelease: Channel Charter v1.201.0", size=10, color=WHITE, bold=True)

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
