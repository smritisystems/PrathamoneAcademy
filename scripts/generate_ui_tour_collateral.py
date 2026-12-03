# /**
#  * @file        generate_ui_tour_collateral.py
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
#  * @description Generates PrathamOne EduOS Visual UI Tour & Module Walkthrough Guide (PDF + PPTX)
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
from pptx.util import Inches

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from generate_prathamone_collateral import (  # noqa: E402
    BG_LIGHT,
    BORDER,
    COMMERCIAL_DIR,
    EMERALD,
    MUTED,
    NAVY,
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


MODULES_IMG_DIR = Path(r"F:\Github\webone\public-website\public\images\modules")
TOUR_PDF_NAME = f"PrathamOne_EduOS_Visual_UI_Tour_{PRODUCT_VERSION}.pdf"
TOUR_PPTX_NAME = f"PrathamOne_EduOS_Visual_UI_Tour_Deck_{PRODUCT_VERSION}.pptx"

SCREEN_SHOWCASES = [
    {
        "section": "01 · Executive Telemetry & CRM Pipeline",
        "title": "Executive Dashboard & 9-Tab Lead Pipeline",
        "subtitle": "Real-time campus KPI ribbons, benefit governance, and visual Kanban admissions tracking.",
        "items": [
            {
                "file": "dashboard.jpg",
                "tag": "Executive Workspace · Role: Director / Principal",
                "name": "Executive KPI Dashboard & Governance Telemetry",
                "desc": "Consolidated single-surface KPI metrics tracking fee collections, active enrollment counts, weekly attendance trends, and maker-checker financial concessions.",
                "bullets": ("Sub-5ms local telemetry refresh", "Filter by Academic Year, Board, Standard & Batch", "Built-in Training Lab isolation banner (PA001-DEMO)"),
            },
            {
                "file": "admissions.jpg",
                "tag": "Admissions CRM · Role: Front-Desk Counsellor",
                "name": "6-Stage Kanban Lead Pipeline & Follow-Up Desk",
                "desc": "Tracks every prospective student from New Enquiry through Counselling & Demo to Confirmed Admission with source tagging and View-First lock protection.",
                "bullets": ("6 structured conversion stages with source filters", "Counsellor follow-up & demo scheduling trail", "View-First Read-Only lock prevents accidental edits"),
            },
        ],
    },
    {
        "section": "02 · Academic Scheduling & Digital Classroom",
        "title": "Conflict-Free Weekly Timetable & PrathamOne EduBoard",
        "subtitle": "Operational schedule matrix (06:00–22:00) paired with interactive classroom teaching boards.",
        "items": [
            {
                "file": "timetable.jpg",
                "tag": "Academic Operations · Role: Coordinator",
                "name": "Weekly Timetable & Collision-Prevention Studio",
                "desc": "Enforces conflict-free room, batch, and faculty scheduling across operational hours (06:00 to 22:00) with instant printable dockets and instruction-hour tallies.",
                "bullets": ("Automatic teacher & classroom overlap guard", "Weekly Grid, Day Cards & Faculty views", "One-click Printable Batch Docket generation"),
            },
            {
                "file": "eduboard.jpg",
                "tag": "Smart Classroom · Role: Faculty / Teacher",
                "name": "PrathamOne EduBoard Interactive Teaching Canvas",
                "desc": "Enables faculty to launch saved lecture boards linked to active Teaching Sessions & Batches using Classic Chalkboard, Whiteboard, or annotated PDF slide decks.",
                "bullets": ("Direct batch & session syllabus linkage", "Offline PDF slide deck annotation mode", "Saved classroom boards reusable across batches"),
            },
        ],
    },
    {
        "section": "03 · Attendance Kiosk & Competitive Assessment",
        "title": "QR Attendance Centre & Examinations Analytics",
        "subtitle": "Rapid classroom roll calls, QR badge terminals, and unit-test mark analytics.",
        "items": [
            {
                "file": "attendance.jpg",
                "tag": "Daily Presence · Role: Faculty & Front Desk",
                "name": "Attendance Centre, Roll Call & QR Scanner Terminal",
                "desc": "Instant batch-wise presence summaries paired with a dedicated QR Kiosk Scanner terminal, unexcused absence tracking, and parent alert queues.",
                "bullets": ("One-click QR Kiosk & Terminal launch", "Automated defaulters (<75%) & late arrival badges", "Zero internet dependency for campus check-ins"),
            },
            {
                "file": "examinations.jpg",
                "tag": "Assessments · Role: Exam Controller",
                "name": "Examinations, Marks Entry & Percentile Rank Cards",
                "desc": "Organize chapter/unit tests by standard, apply competitive negative marking, compute batch aggregates, and print branded student report cards.",
                "bullets": ("Supports +4/-1 negative marking schemes", "Batch aggregate & passing-rate telemetry cards", "Integrated Exam Schedules, Marks & Question Papers"),
            },
        ],
    },
    {
        "section": "04 · SmritiBooks Finance & Faculty Payroll",
        "title": "SmritiBooks Fee Matrix & Teacher Compensation Ledger",
        "subtitle": "Audit-safe student receipts, receivables risk tracking, and double-entry faculty payouts.",
        "items": [
            {
                "file": "fees.jpg",
                "tag": "SmritiBooks Ledger · Role: Cashier / Accountant",
                "name": "Fees Overview, Receivables Aging & Receipt Desk",
                "desc": "Monitors recoverable installments, payment modes, defaulters aging brackets, and sequential receipt printing under strict 7-table permanent delete blocks.",
                "bullets": ("Quick Collect Fee & Receipt Reprint panel", "Credit Risk & Overdue Receivables tracking", "Maker-checker concessions & audit daybook"),
            },
            {
                "file": "teacher-payroll.jpg",
                "tag": "Faculty Payouts · Role: Finance Admin",
                "name": "Teacher Payroll & Teaching Session Ledger",
                "desc": "Calculates faculty compensation automatically from verified teaching sessions using per-hour, per-lecture, or fixed retainer rate cards.",
                "bullets": ("Verified teaching hours & lecture log audit", "Double-entry payment vouchers & payout ledger", "1-click monthly payroll calculation & Excel export"),
            },
        ],
    },
    {
        "section": "05 · Instant Migration & Counter Data Security",
        "title": "15-Minute Excel Migration & CodeX Privacy Studio",
        "subtitle": "Copy-paste directly from Excel spreadsheets and protect sensitive parent data with CodeX.",
        "items": [
            {
                "file": "import-export.jpg",
                "tag": "1-Click Onboarding · Role: Admin / Partner",
                "name": "Excel Paste-Grid & Bulk Import/Export Center",
                "desc": "Institutes switching from Excel or Google Sheets paste rosters directly from clipboard or upload .xlsx/.csv files with automated duplicate & format validation.",
                "bullets": ("Direct Ctrl+V paste from Excel / Google Sheets", "Pre-commit Validate & Preview error highlighting", "Supports Students, Batches, Subjects & Fee Masters"),
            },
            {
                "file": "codex.jpg",
                "tag": "Data Security · Role: Institute Owner",
                "name": "CodeX Configuration Studio & Numeric Masking",
                "desc": "Configurable bijective numeric cipher and masked counter views allow front-desk staff to operate daily workflows without harvesting mobile numbers or totals.",
                "bullets": ("Configurable 0-9 digit alphabet per institute", "Versioned rollback history & PIN-gated reveal", "Off by default; activated solely by Owner"),
            },
        ],
    },
]


def _img_b64_uri(filename: str) -> str:
    return _file_b64_uri(MODULES_IMG_DIR / filename, "image/jpeg")


def build_tour_pdf_html() -> str:
    """Constructs the 6-page Visual UI Tour Brochure HTML with embedded official SVG and 10 UI screens."""
    logo_uri = _file_b64_uri(OFFICIAL_LOGO_SVG, "image/svg+xml")

    pages_html = []
    for group in SCREEN_SHOWCASES:
        cards = []
        for item in group["items"]:
            img_uri = _img_b64_uri(item["file"])
            bullets_li = "".join(f"<li>{b}</li>" for b in item["bullets"])
            cards.append(
                f"""
                <div class="shot-card">
                  <div class="shot-meta">
                    <div>
                      <div class="card-tag">{item["tag"]}</div>
                      <h3>{item["name"]}</h3>
                      <p class="muted" style="font-size:8.2pt;margin-bottom:5px;">{item["desc"]}</p>
                    </div>
                    <ul class="compact" style="min-width:195px;">{bullets_li}</ul>
                  </div>
                  <div class="shot-frame">
                    <img src="{img_uri}" alt="{item["name"]}" />
                  </div>
                </div>
                """
            )
        pages_html.append(
            f"""
            <section class="page">
              <p class="eyebrow">{group["section"]}</p>
              <h2>{group["title"]}</h2>
              <p class="muted" style="margin-bottom:9px;">{group["subtitle"]}</p>
              {"".join(cards)}
            </section>
            """
        )

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<title>PrathamOne EduOS {PRODUCT_VERSION} &mdash; Visual UI Tour &amp; Module Showcase</title>
<style>
  @page {{
    size: A4 portrait;
    margin: 20mm 13mm 19mm 13mm;
  }}
  * {{ box-sizing: border-box; }}
  body {{
    font-family: "Segoe UI", -apple-system, BlinkMacSystemFont, sans-serif;
    color: #262740;
    background: #ffffff;
    margin: 0;
    padding: 0;
    font-size: 9.2pt;
    line-height: 1.45;
    -webkit-print-color-adjust: exact;
    print-color-adjust: exact;
  }}
  .page {{ page-break-after: always; break-after: page; }}
  .page:last-child {{ page-break-after: auto; break-after: auto; }}
  .eyebrow {{ margin: 0 0 4px; color: #eb8b3a; font-size: 7.8pt; font-weight: 800; letter-spacing: 0.12em; text-transform: uppercase; }}
  h1 {{ margin: 0 0 8px; color: #1a1a50; font-size: 22pt; line-height: 1.15; letter-spacing: -0.02em; }}
  h2 {{ margin: 0 0 5px; color: #1a1a50; font-size: 14.5pt; line-height: 1.18; }}
  h3 {{ margin: 0 0 3px; color: #1a1a50; font-size: 10.2pt; }}
  p {{ margin: 0 0 6px; }}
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
  .hero p {{ color: #d8daee; font-size: 9.6pt; }}
  .logo-pill {{ display: inline-block; background: #ffffff; padding: 7px 13px; border-radius: 7px; margin-bottom: 12px; }}
  .logo-pill img {{ height: 32px; width: auto; display: block; }}
  .pill-row {{ display: flex; flex-wrap: wrap; gap: 6px; margin-top: 8px; }}
  .pill {{ padding: 4px 10px; border-radius: 999px; font-size: 7.6pt; font-weight: 700; background: rgba(255,255,255,0.12); color: #ffffff; border: 1px solid rgba(255,255,255,0.22); }}
  .pill.accent {{ background: #eb8b3a; border-color: #eb8b3a; }}
  .grid-2 {{ display: grid; grid-template-columns: 1fr 1fr; gap: 11px; margin-bottom: 11px; }}
  .grid-3 {{ display: grid; grid-template-columns: repeat(3, 1fr); gap: 9px; margin-bottom: 12px; }}
  .card {{ background: #f8f8fc; border: 1px solid #e1e2ec; border-radius: 8px; padding: 11px 13px; }}
  .card.white {{ background: #ffffff; }}
  .card.navy-left {{ border-left: 3.5px solid #1a1a50; }}
  .card.accent-left {{ border-left: 3.5px solid #eb8b3a; }}
  .card.green-left {{ border-left: 3.5px solid #32896e; background: #f4fbf8; }}
  .card-tag {{ font-size: 7.2pt; font-weight: 800; color: #eb8b3a; letter-spacing: 0.08em; text-transform: uppercase; margin-bottom: 2px; }}
  .shot-card {{
    background: #f8f8fc;
    border: 1px solid #d9dbe8;
    border-radius: 9px;
    padding: 9px 11px;
    margin-bottom: 10px;
  }}
  .shot-meta {{
    display: grid;
    grid-template-columns: 1.5fr 1fr;
    gap: 10px;
    align-items: start;
    margin-bottom: 6px;
  }}
  .shot-frame {{
    background: #ffffff;
    border: 1px solid #cfd3e2;
    border-radius: 6px;
    padding: 3px;
    text-align: center;
  }}
  .shot-frame img {{
    width: 100%;
    height: 192px;
    object-fit: cover;
    object-position: top center;
    border-radius: 4px;
    display: block;
  }}
  ul.compact {{ margin: 0; padding-left: 14px; }}
  ul.compact li {{ margin-bottom: 2.5px; font-size: 7.6pt; color: #3d405b; }}
  .author-box {{ background: #ffffff; border: 1.5px solid #1a1a50; border-radius: 9px; padding: 12px 14px; margin-top: 8px; }}
  .monogram {{ display: inline-grid; place-items: center; width: 24px; height: 24px; border-radius: 50%; background: #1a1a50; color: #ffffff; font-weight: 800; font-size: 8pt; border: 1.5px solid #eb8b3a; margin-right: 6px; }}
</style>
</head>
<body>

<section class="page">
  <div class="hero">
    <div class="logo-pill"><img src="{logo_uri}" alt="PrathamOne EduOS" /></div>
    <p class="eyebrow" style="color:#f6ba86;">Official Visual Product Walkthrough &amp; UI Showcase &middot; {PRODUCT_VERSION}</p>
    <h1>Inside PrathamOne EduOS: 33 Enterprise Workspaces Built for Speed &amp; Safety.</h1>
    <p>Inspect real application interfaces across Executive Telemetry, Admissions CRM, Conflict-Free Timetables, EduBoard, QR Attendance, Examinations, SmritiBooks Fees, Teacher Payroll, 1-Click Excel Migration, and CodeX Counter Privacy.</p>
    <div class="pill-row">
      <span class="pill accent">10 Verified Product Screens</span>
      <span class="pill">View-First Governance (Rule 010)</span>
      <span class="pill">PA001-DEMO Training Sandbox</span>
      <span class="pill">Sub-5ms Local Wi-Fi UI</span>
    </div>
  </div>

  <p class="eyebrow">UI Design Architecture (Rule 014 &amp; Rule 010)</p>
  <h2>Engineered for Coaching Speed &amp; Zero Operational Errors.</h2>
  <p class="muted">Inspired by Stripe, Linear, and Vercel workflows, every screen enforces above-the-fold priority (&le;120px header height), soft pastel status indicators, and instant keyboard navigation (<code>Ctrl+K</code> global module search).</p>

  <div class="grid-3">
    <div class="card navy-left">
      <div class="card-tag">Design Principle 01</div>
      <h3>Read-Only View-First Default</h3>
      <p style="font-size:8.1pt;margin:0;">Staff cannot trigger accidental edits or deletes. Scoped Edit Mode requires an explicit click and locks again automatically on navigation.</p>
    </div>
    <div class="card accent-left">
      <div class="card-tag">Design Principle 02</div>
      <h3>Built-In Training Sandbox</h3>
      <p style="font-size:8.1pt;margin:0;">Amber top banner lets directors switch safely into <code>PA001-DEMO</code> sample training mode to onboard staff with zero risk to live ledgers.</p>
    </div>
    <div class="card green-left">
      <div class="card-tag">Design Principle 03</div>
      <h3>Instant LAN Multi-Device PWA</h3>
      <p style="font-size:8.1pt;margin:0;">Installable directly from Chrome/Edge onto reception Windows PCs, MacBooks, iPads, and Android tablets over campus HTTPS.</p>
    </div>
  </div>

  <div class="author-box">
    <div class="card-tag">Document Governance, Author Attribution &amp; Architecture Desk</div>
    <p style="font-size:8.1pt;color:#60627a;margin-bottom:8px;">Prepared for Coaching Institute Directors, Faculty &amp; Channel Partners &middot; Release <strong>{PRODUCT_VERSION}</strong> &middot; December 2026</p>
    <div class="grid-2" style="margin-bottom:4px;">
      <div class="card white">
        <p style="margin-bottom:3px;"><span class="monogram">JM</span><strong>Jawahar R. Mallah</strong></p>
        <p style="font-size:7.8pt;color:#eb8b3a;font-weight:700;margin-bottom:3px;">System Architect &amp; Principal Systems Engineer (Document Author)</p>
        <p style="font-size:7.8pt;color:#474963;margin:0;">Designed the Global Sleek UI/UX Governance Directive (Rule 014), View-First lock engine, and 33-module single-source architecture.</p>
      </div>
      <div class="card white">
        <p style="margin-bottom:3px;"><span class="monogram">PM</span><strong>Pushpa M</strong></p>
        <p style="font-size:7.8pt;color:#eb8b3a;font-weight:700;margin-bottom:3px;">Founder &amp; Managing Director, SmritiSys &amp; AITDL Networks</p>
        <p style="font-size:7.8pt;color:#474963;margin:0;">Guides coaching workflow usability, counsellor/cashier UX simplicity, and customer implementation standards across India.</p>
      </div>
    </div>
    <p style="margin:6px 0 0;font-size:8pt;color:#1a1a50;font-weight:700;">Live Walkthroughs: +91 9323 023 007 (Daily 8 AM&ndash;8 PM IST) &nbsp;|&nbsp; contact@prathamone.com &nbsp;|&nbsp; https://prathamone.com/platform/</p>
  </div>
</section>

{"".join(pages_html)}

</body>
</html>
"""


def build_tour_pdf(pdf_path: Path) -> None:
    """Renders Visual UI Tour PDF with running SVG headers, author footers & metadata."""
    html = build_tour_pdf_html()
    temp_pdf = pdf_path.with_suffix(".raw.pdf")
    mark_uri = _file_b64_uri(OFFICIAL_MARK_SVG, "image/svg+xml")
    mark_img = f'<img src="{mark_uri}" style="height:12px;width:auto;vertical-align:-2px;margin-right:6px;" />'

    header_html = f"""
    <div style="width:100%;font-family:'Segoe UI',sans-serif;font-size:7.5pt;color:#60627a;
                padding:0 13mm 4px 13mm;border-bottom:1px solid #e1e2ec;
                display:flex;justify-content:space-between;align-items:center;">
      <span style="display:flex;align-items:center;">{mark_img}<strong style="color:#1a1a50;">PrathamOne EduOS</strong>&nbsp;&middot; Visual UI Tour &amp; Module Showcase ({PRODUCT_VERSION})</span>
      <span style="color:#eb8b3a;font-weight:700;">33 Enterprise Modules &middot; prathamone.com/platform/</span>
    </div>
    """

    footer_html = """
    <div style="width:100%;font-family:'Segoe UI',sans-serif;font-size:7.2pt;color:#60627a;
                padding:4px 13mm 0 13mm;border-top:1px solid #e1e2ec;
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
            margin={"top": "20mm", "bottom": "19mm", "left": "13mm", "right": "13mm"},
        )
        browser.close()

    doc = fitz.open(str(temp_pdf))
    doc.set_metadata(
        {
            "title": f"PrathamOne EduOS {PRODUCT_VERSION} — Visual UI Tour & Module Showcase",
            "author": "Jawahar R. Mallah (System Architect) | Pushpa M (Founder & MD) — SmritiSys & AITDL Networks",
            "subject": "Visual Walkthrough of PrathamOne EduOS Workspaces: Dashboard, CRM, Timetable, EduBoard, Exams, Fees, Payroll & CodeX",
            "keywords": "PrathamOne EduOS UI, Coaching ERP Screenshots, SmritiBooks, CodeX, Jawahar R. Mallah, Pushpa M",
            "creator": "SmritiSys & AITDL Networks (https://prathamone.com/platform/)",
        }
    )
    doc.save(str(pdf_path))
    doc.close()
    temp_pdf.unlink(missing_ok=True)


def build_tour_pptx(pptx_path: Path) -> None:
    """Generates a 10-slide Visual UI Tour Presentation Deck with native OOXML SVG, screenshots, headers & footers."""
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    prs.core_properties.title = f"PrathamOne EduOS {PRODUCT_VERSION} — Visual UI Tour Presentation"
    prs.core_properties.author = "Jawahar R. Mallah"
    prs.core_properties.subject = "Visual Product Walkthrough across Executive, Academic, Classroom, Finance & Security Workspaces"
    prs.core_properties.comments = (
        "Author & System Architect: Jawahar R. Mallah | Founder & Managing Director: Pushpa M | "
        "SmritiSys & AITDL Networks | https://prathamone.com/platform/"
    )

    blank = prs.slide_layouts[6]
    flat_items = [item for group in SCREEN_SHOWCASES for item in group["items"]]
    # Total = 1 cover + 8 hero screenshot slides + 1 Excel Migration & CodeX split/CTA = 10 slides
    # Let's include Cover + first 8 screens individually + final slide covering CodeX + Call to Action so total = 10 cleanly!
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
    # SLIDE 1: VISUAL TOUR COVER WITH OFFICIAL SVG, AUTHOR PANEL & FOOTER
    # -------------------------------------------------------------------------
    s1 = prs.slides.add_slide(blank)
    _rect(s1, 0, 0, 13.333, 7.5, BG_LIGHT)
    _rect(s1, 0, 0, 13.333, 0.42, NAVY)
    _rect(s1, 0, 0.42, 13.333, 0.04, ORANGE)
    _tb(s1, 0.6, 0.07, 8.2, 0.28, f"PRATHAMONE EduOS  ·  VISUAL UI TOUR & WORKSPACE WALKTHROUGH ({PRODUCT_VERSION})", size=9, color=WHITE, bold=True, anchor=MSO_ANCHOR.MIDDLE)
    _tb(s1, 9.0, 0.07, 3.73, 0.28, "prathamone.com/platform/  ·  +91 9323 023 007", size=9, color=RGBColor(246, 186, 134), bold=True, align=PP_ALIGN.RIGHT, anchor=MSO_ANCHOR.MIDDLE)

    _card(s1, 0.6, 0.72, 12.133, 6.02, fill=WHITE, border=ORANGE, radius_pt=1.5)
    _add_svg_picture(s1, prs, svg_part, fallback_png, 1.0, 1.12, 3.9)

    _tb(s1, 1.0, 2.15, 7.2, 0.30, "33 ENTERPRISE WORKSPACES  ·  ACTUAL APPLICATION SCREENS", size=10.5, color=ORANGE_DEEP, bold=True)
    _tb(s1, 1.0, 2.48, 7.3, 1.15, "Visual UI Tour: Speed, Governance & Clarity Across Every Desk.", size=29, color=NAVY, bold=True)
    _tb(
        s1,
        1.0,
        3.68,
        7.1,
        1.05,
        "Walk through real PrathamOne EduOS screens — from KPI Command Decks and Kanban Lead Pipelines to Timetable Matrices, EduBoard, QR Kiosks, SmritiBooks Fee Ledgers, Teacher Payroll, and Excel 1-Click Migration.",
        size=12.5,
        color=MUTED,
    )

    stats = [("10", "UI Screens"), ("Rule 010", "View-First Lock"), ("Rule 014", "Sleek UI Standard"), ("PA001-DEMO", "Training Sandbox")]
    for idx, (val, lbl) in enumerate(stats):
        bx = 1.0 + idx * 1.75
        _card(s1, bx, 4.95, 1.60, 1.35, fill=BG_LIGHT, border=BORDER)
        _rect(s1, bx, 4.95, 1.60, 0.06, NAVY if idx % 2 == 0 else ORANGE)
        _tb(s1, bx + 0.1, 5.15, 1.40, 0.55, val, size=17 if len(val) > 5 else 20, color=NAVY, bold=True, align=PP_ALIGN.CENTER)
        _tb(s1, bx + 0.1, 5.72, 1.40, 0.42, lbl, size=9.2, color=MUTED, bold=True, align=PP_ALIGN.CENTER)

    _card(s1, 8.55, 1.05, 3.80, 5.25, fill=NAVY, border=NAVY)
    _tb(s1, 8.85, 1.28, 3.20, 0.30, "PRODUCT AUTHOR & LEADERSHIP", size=9.5, color=RGBColor(246, 186, 134), bold=True)
    _rect(s1, 8.85, 1.64, 3.20, 0.015, RGBColor(70, 74, 132))
    _tb(s1, 8.85, 1.85, 3.20, 0.32, "Jawahar R. Mallah", size=14.5, color=WHITE, bold=True)
    _tb(s1, 8.85, 2.18, 3.20, 0.32, "System Architect & Principal Systems Engineer", size=9.5, color=RGBColor(246, 186, 134), bold=True)
    _tb(s1, 8.85, 2.50, 3.20, 0.85, "Architect of the Global Sleek UI/UX Governance System, View-First Lock & 33-module SSOT workspace framework.", size=9.2, color=RGBColor(215, 218, 238))
    _rect(s1, 8.85, 3.45, 3.20, 0.015, RGBColor(70, 74, 132))
    _tb(s1, 8.85, 3.65, 3.20, 0.32, "Pushpa M", size=14.5, color=WHITE, bold=True)
    _tb(s1, 8.85, 3.98, 3.20, 0.32, "Founder & Managing Director", size=9.5, color=RGBColor(246, 186, 134), bold=True)
    _tb(s1, 8.85, 4.30, 3.20, 0.80, "Founder of SmritiSys & AITDL Networks; oversees coaching institute UX validation & nationwide deployments.", size=9.2, color=RGBColor(215, 218, 238))
    _rect(s1, 8.85, 5.20, 3.20, 0.015, RGBColor(70, 74, 132))
    _tb(s1, 8.85, 5.38, 3.20, 0.72, "Desk: +91 9323 023 007  (8 AM–8 PM IST)\nEmail: contact@prathamone.com\nPortal: https://prathamone.com/platform/", size=9.2, color=WHITE, bold=True)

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
    # SLIDES 2–10: VISUAL UI SCREEN SHOWCASES (9 REAL WORKSPACES)
    # -------------------------------------------------------------------------
    # Use the first 9 items in SCREEN_SHOWCASES (Dashboard, Admissions, Timetable, EduBoard, Attendance, Examinations, Fees, Payroll, Excel Import/Export)
    # Note: CodeX already spotlighted cleanly in Executive Deck Slide 5; here slide 10 wraps up Import/Export & Live Trial CTA or all 9 core tour screens!
    tour_items = flat_items[:9]
    accents = [NAVY, ORANGE, EMERALD]
    for s_idx, item in enumerate(tour_items, start=2):
        slide = prs.slides.add_slide(blank)
        _chrome(
            slide,
            prs,
            item["tag"],
            item["name"],
            item["desc"],
            s_idx,
            total,
            logo_w,
            svg_part,
            fallback_png,
        )

        # Left framed UI Screenshot
        _card(slide, 0.6, 1.88, 8.20, 4.78, fill=WHITE, border=BORDER)
        img_path = MODULES_IMG_DIR / item["file"]
        if img_path.exists():
            slide.shapes.add_picture(str(img_path), Inches(0.72), Inches(2.00), width=Inches(7.96))

        # Right Feature Callout Cards
        _feature_card(
            slide,
            9.02,
            1.88,
            3.71,
            2.94,
            "Key Capabilities",
            "Workflow Highlights",
            "\n".join(f"• {b}" for b in item["bullets"]),
            accents[(s_idx - 2) % 3],
        )
        cta_body = (
            "Evaluate this screen offline inside PA001-DEMO Training Sandbox.\nDownload: prathamone.com/downloads/"
            if s_idx < 10
            else "Book a live 15-min Wi-Fi-Off demo:\n+91 9323 023 007 · contact@prathamone.com\nAuthor: Jawahar R. Mallah | Pushpa M"
        )
        _feature_card(
            slide,
            9.02,
            5.00,
            3.71,
            1.66,
            "Try Offline Today" if s_idx < 10 else "Schedule Live Walkthrough",
            "30-Day Evaluation Included" if s_idx < 10 else "Direct Engineering Desk",
            cta_body,
            ORANGE,
        )

    prs.save(str(pptx_path))
    fallback_png.unlink(missing_ok=True)


def main() -> None:
    COMMERCIAL_DIR.mkdir(parents=True, exist_ok=True)
    WEBONE_BROCHURES_DIR.mkdir(parents=True, exist_ok=True)

    pdf_out = COMMERCIAL_DIR / TOUR_PDF_NAME
    pptx_out = COMMERCIAL_DIR / TOUR_PPTX_NAME

    build_tour_pdf(pdf_out)
    build_tour_pptx(pptx_out)

    shutil.copy2(pdf_out, WEBONE_BROCHURES_DIR / TOUR_PDF_NAME.replace("_", "-"))
    shutil.copy2(pptx_out, WEBONE_BROCHURES_DIR / TOUR_PPTX_NAME.replace("_", "-"))

    print(f"UI Tour PDF generated : {pdf_out} ({pdf_out.stat().st_size} bytes)")
    print(f"UI Tour PPTX generated: {pptx_out} ({pptx_out.stat().st_size} bytes)")
    print(f"Web copies            : {WEBONE_BROCHURES_DIR}")


if __name__ == "__main__":
    main()
