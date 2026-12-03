#!/usr/bin/env python3
# /**
#  * @file        generate_db_credential_hardening_blueprint.py
#  * @project     PrathamOne Academy Coaching Institute Management System
#  * @module      scripts
#  *
#  * @author      Jawahar R. Mallah
#  * @organization Smritisys & AITDL Networks
#  * @client      Prashant Academy Coaching Institute
#  * @copyright   Copyright (c) 2026 PrathamOne EduOS
#  * @license     Proprietary
#  *
#  * @version     1.201.1
#  * @created     2026-12-02
#  * @updated     2026-12-03
#  *
#  * @description Generates PrathamOne EduOS Zero-Plaintext Sealed Database Credential & Vault Hardening Blueprint (PDF + PPTX).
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
    EMERALD,
    EMERALD_BG,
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
    _chrome,
    _feature_card,
    _file_b64_uri,
    _rasterize_svg,
    _rect,
    _tb,
)

BLUEPRINT_VERSION = "v1.201.1"
SECURITY_DOCS_DIR = ROOT_DIR / "docs" / "assets" / "security"
PDF_NAME = f"PrathamOne_EduOS_Zero_Plaintext_DB_Security_Blueprint_{BLUEPRINT_VERSION}.pdf"
PPTX_NAME = f"PrathamOne_EduOS_Zero_Plaintext_DB_Security_Blueprint_{BLUEPRINT_VERSION}.pptx"


def build_blueprint_pdf_html() -> str:
    """Construct the 4-page A4 architectural blueprint HTML for Playwright PDF rendering."""
    logo_uri = _file_b64_uri(OFFICIAL_LOGO_SVG, "image/svg+xml")

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<title>PrathamOne EduOS {BLUEPRINT_VERSION} &mdash; Sealed DB Credential &amp; Vault Hardening Blueprint</title>
<style>
  @page {{
    size: A4 portrait;
    margin: 21mm 14mm 20mm 14mm;
  }}
  * {{ box-sizing: border-box; }}
  body {{
    font-family: "Segoe UI", -apple-system, BlinkMacSystemFont, sans-serif;
    color: #161630;
    margin: 0;
    padding: 0;
    font-size: 9.5pt;
    line-height: 1.48;
  }}
  .page-break {{ page-break-before: always; }}
  .hero {{
    border: 1.5px solid #eb8b3a;
    border-radius: 12px;
    padding: 20px 22px;
    background: linear-gradient(135deg, #f8f8fc 0%, #ffffff 70%, #fff7f0 100%);
    margin-bottom: 14px;
  }}
  .kicker {{
    font-size: 8pt;
    font-weight: 800;
    letter-spacing: 0.08em;
    color: #b45309;
    text-transform: uppercase;
    margin: 10px 0 4px 0;
  }}
  h1 {{
    font-size: 21pt;
    line-height: 1.18;
    color: #1a1a50;
    margin: 0 0 8px 0;
  }}
  h2 {{
    font-size: 13pt;
    color: #1a1a50;
    border-left: 4px solid #eb8b3a;
    padding-left: 10px;
    margin: 14px 0 8px 0;
  }}
  h3 {{
    font-size: 10.2pt;
    color: #1a1a50;
    margin: 0 0 4px 0;
  }}
  p {{ margin: 0 0 8px 0; color: #31334d; }}
  .grid-2 {{
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 10px;
    margin-bottom: 10px;
  }}
  .card {{
    border: 1px solid #d9dbe8;
    border-radius: 10px;
    padding: 11px 13px;
    background: #ffffff;
  }}
  .card-warn {{
    border: 1.2px solid #eb8b3a;
    background: #fff8f1;
    border-radius: 10px;
    padding: 11px 13px;
    margin-bottom: 10px;
  }}
  .card-good {{
    border: 1.2px solid #0e7c5b;
    background: #effaf5;
    border-radius: 10px;
    padding: 11px 13px;
    margin-bottom: 10px;
  }}
  table {{
    width: 100%;
    border-collapse: collapse;
    margin: 8px 0 12px 0;
    font-size: 8.6pt;
  }}
  th {{
    background: #1a1a50;
    color: #ffffff;
    text-align: left;
    padding: 7px 9px;
    font-weight: 700;
  }}
  td {{
    border-bottom: 1px solid #e1e2ec;
    padding: 7px 9px;
    vertical-align: top;
  }}
  tr:nth-child(even) td {{ background: #fafafe; }}
  code {{
    font-family: Consolas, "Courier New", monospace;
    font-size: 8.3pt;
    background: #f1f2f8;
    padding: 1px 4px;
    border-radius: 4px;
    color: #1a1a50;
  }}
  .badge {{
    display: inline-block;
    padding: 2px 7px;
    border-radius: 99px;
    font-size: 7.5pt;
    font-weight: 700;
  }}
  .b-red {{ background: #fee2e2; color: #991b1b; }}
  .b-amber {{ background: #fef3c7; color: #92400e; }}
  .b-green {{ background: #d1fae5; color: #065f46; }}
  ul {{ margin: 4px 0 0 16px; padding: 0; }}
  li {{ margin-bottom: 4px; color: #31334d; }}
  .flow-box {{
    border: 1px dashed #1a1a50;
    border-radius: 8px;
    padding: 9px 12px;
    background: #f5f6fc;
    font-family: Consolas, monospace;
    font-size: 8.2pt;
    color: #1a1a50;
    margin-bottom: 10px;
  }}
</style>
</head>
<body>

  <div class="hero">
    <img src="{logo_uri}" style="height:30px;width:auto;" />
    <div class="kicker">Architecture &amp; Security Blueprint &middot; Desktop Data Vault Protection</div>
    <h1>Zero-Plaintext Sealed DB Credential &amp; PostgreSQL Hardening Blueprint</h1>
    <p>
      Why exposing PostgreSQL credentials in <code>.env</code> alongside loopback <code>trust</code> auth creates local
      tampering exposure&mdash;and how to seal credentials using <strong>Windows DPAPI + Compiled Cython <code>.pyd</code> Entropy + <code>scram-sha-256</code></strong>
      without breaking offline reliability or Rule 013 in-place upgrades.
    </p>
  </div>

  <h2>1. Current Baseline Audit (v1.201.1) &mdash; Exact Findings</h2>
  <div class="grid-2">
    <div class="card">
      <h3>Finding A &middot; Plaintext <code>.env</code> Credentials</h3>
      <p><code>_ensure_env_file()</code> in <code>backend/run_server.py</code> writes plaintext <code>POSTGRES_PASSWORD</code>, <code>DATABASE_URL</code>, and <code>SECRET_KEY</code> to <code>%LOCALAPPDATA%\\PrathamOneEduOS\\.env</code> so services can resolve the local cluster port.</p>
    </div>
    <div class="card">
      <h3>Finding B &middot; Loopback <code>-A trust</code> Initialization</h3>
      <p><code>run_server.py</code> and <code>installer/prathamone_setup.iss</code> initialize PostgreSQL with <code>-U postgres -A trust</code>, allowing local clients (<code>psql</code>, pgAdmin, DBeaver) on <code>127.0.0.1:5433</code> to connect without any password prompt.</p>
    </div>
  </div>
  <div class="card-warn">
    <h3>Why Static Compile-Time Hardcoding Inside <code>.exe</code> Alone Is Not Enough</h3>
    <p>Merely compiling a fixed password inside Cython (<code>.pyd</code>) or Nuitka (<code>prathamone_backend.exe</code>) gives every installation the same static credential (extractable from process memory or strings) and offers <strong>zero defense</strong> while <code>pg_hba.conf</code> still allows <code>trust</code> authentication on loopback.</p>
  </div>

  <h2>2. Architecture Options Comparison Matrix</h2>
  <table>
    <thead>
      <tr>
        <th style="width:18%;">Option</th>
        <th style="width:32%;">Mechanism</th>
        <th style="width:18%;">Blocks File Read?</th>
        <th style="width:18%;">Blocks <code>psql</code>/GUI?</th>
        <th style="width:14%;">Verdict</th>
      </tr>
    </thead>
    <tbody>
      <tr>
        <td><strong>Option 1</strong><br/>Plaintext <code>.env</code></td>
        <td>Credentials written to <code>.env</code> + PostgreSQL initialized with <code>-A trust</code>.</td>
        <td><span class="badge b-red">No</span></td>
        <td><span class="badge b-red">No</span></td>
        <td>Baseline Only</td>
      </tr>
      <tr>
        <td><strong>Option 2</strong><br/>Static Compiled String</td>
        <td>Hardcode fixed URI inside compiled <code>config.pyd</code> / Nuitka binary.</td>
        <td><span class="badge b-amber">Partial</span><br/><small>Shared key risk</small></td>
        <td><span class="badge b-red">No</span> if <code>trust</code> kept</td>
        <td>Not Advised</td>
      </tr>
      <tr>
        <td><strong>Option 3</strong><br/>DPAPI + Compiled Pepper + SCRAM</td>
        <td>Per-install 256-bit secret sealed in <code>vault.dpapi</code> (Windows DPAPI + <code>config.pyd</code> entropy) + strict <code>scram-sha-256</code> + non-superuser role.</td>
        <td><span class="badge b-green">Yes</span><br/><small>OS + machine locked</small></td>
        <td><span class="badge b-green">Yes</span><br/><small>Password unknown</small></td>
        <td><strong>Recommended Production</strong></td>
      </tr>
      <tr>
        <td><strong>Option 4</strong><br/>Boot Rotation + Hash Chain</td>
        <td>Option 3 + per-boot ephemeral password rotation + NTFS ACL lockdown + SHA-256 row chaining on fee/license ledgers.</td>
        <td><span class="badge b-green">Maximum</span></td>
        <td><span class="badge b-green">Yes + Tamper Proof</span></td>
        <td>Enterprise Plus Roadmap</td>
      </tr>
    </tbody>
  </table>

  <div class="page-break"></div>

  <h2>3. Recommended 4-Layer Architecture (Option 3 + Option 4 Roadmap)</h2>
  <div class="flow-box">
    [PrathamOne.exe] --&gt; [prathamone_backend.exe] --&gt; unseals vault.dpapi in RAM (DPAPI + config.pyd pepper)<br/>
    &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;|-- .env contains ZERO secrets (only PORT, POSTGRES_PORT, APP_RUNTIME_TARGET)<br/>
    &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;|-- OS environ scrubbed cleanly after async SQLAlchemy engine initialization<br/>
    &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&#9492;-- PostgreSQL (127.0.0.1:5433, scram-sha-256) rejects psql/pgAdmin/external GUI logins
  </div>

  <div class="grid-2">
    <div class="card">
      <h3>Layer 1 &middot; Windows DPAPI Sealed Vault (<code>vault.dpapi</code>)</h3>
      <ul>
        <li>On first boot, generate random 256-bit <code>POSTGRES_PASSWORD</code> and <code>SECRET_KEY</code>.</li>
        <li>Encrypt via Windows <code>CryptProtectData</code> (DPAPI) + compiled application entropy stored inside Cython <code>app/core/config.pyd</code> (Rule 018 Gate 1).</li>
        <li><code>.env</code> stores zero passwords or URIs&mdash;only port &amp; non-sensitive metadata.</li>
      </ul>
    </div>
    <div class="card">
      <h3>Layer 2 &middot; <code>scram-sha-256</code> &amp; Restricted DB Role</h3>
      <ul>
        <li>Remove <code>-A trust</code> completely from <code>pg_ctl init</code> and Inno Setup.</li>
        <li>Enforce <code>host all all 127.0.0.1/32 scram-sha-256</code> and <code>listen_addresses = '127.0.0.1'</code>.</li>
        <li>Connect application runtime as non-superuser role <code>prathamone_app</code> with scoped schema rights.</li>
      </ul>
    </div>
    <div class="card">
      <h3>Layer 3 &middot; Memory-Only Engine &amp; Env Scrubbing</h3>
      <ul>
        <li>Pass unsealed credentials directly from <code>config.pyd</code> into SQLAlchemy <code>create_async_engine()</code> in memory.</li>
        <li>Scrub <code>DATABASE_URL</code>, <code>POSTGRES_PASSWORD</code>, and <code>SECRET_KEY</code> from <code>os.environ</code> before launching child utilities or background workers.</li>
        <li>Prevents Task Manager / Process Explorer / WMI dump leaks.</li>
      </ul>
    </div>
    <div class="card">
      <h3>Layer 4 &middot; Ephemeral Boot Rotation &amp; Ledger Chaining</h3>
      <ul>
        <li><strong>Dynamic Ephemeral Secret:</strong> Rotate <code>prathamone_app</code> password inside <code>vault.dpapi</code> on each clean boot or weekly cycle.</li>
        <li><strong>Ledger Hash-Chaining:</strong> Maintain SHA-256 prev-hash chain on <code>fee_payments</code>, <code>fee_invoices</code>, and license state to flag offline file tampering.</li>
        <li><strong>NTFS ACLs:</strong> Restrict <code>data\\</code> and <code>vault.dpapi</code> strictly to owner account + System.</li>
      </ul>
    </div>
  </div>

  <h2>4. Non-Destructive In-Place Upgrade &amp; Support Continuity (Rule 013)</h2>
  <div class="card-good">
    <h3>Zero-Breakage Upgrade Path for Existing Customer Sites (v1.201.1 &rarr; v1.202.0+)</h3>
    <ul>
      <li><strong>Step 1 (Pre-Upgrade Safety):</strong> Installer triggers automated encrypted <code>.edu v3</code> snapshot before touching PostgreSQL or binaries.</li>
      <li><strong>Step 2 (Auto-Seal Migration):</strong> First launch detects legacy plaintext credentials in <code>.env</code>, seals them into <code>vault.dpapi</code>, rotates <code>postgres</code> + creates <code>prathamone_app</code>, rewrites <code>pg_hba.conf</code> from <code>trust</code> &rarr; <code>scram-sha-256</code>, reloads PG config, and strips secrets from <code>.env</code>.</li>
      <li><strong>Step 3 (Gate 1 Compilation):</strong> Because <code>app/core/config.pyd</code> and <code>app/core/database.pyd</code> hold entropy &amp; in-memory broker logic, full Gate 1 + Gate 2 manifest signing guarantees anti-tamper protection.</li>
      <li><strong>Step 4 (Safe Diagnostics):</strong> Support workflows use <code>prathamone_backend.exe --integrity-check</code> and encrypted <code>.edu v3</code> backups without ever exposing raw PostgreSQL passwords on campus PCs.</li>
    </ul>
  </div>

</body>
</html>
"""


def build_blueprint_pdf(pdf_path: Path) -> None:
    """Render the blueprint HTML to PDF with SVG header, footer, and embedded document metadata."""
    html = build_blueprint_pdf_html()
    temp_pdf = pdf_path.with_suffix(".raw.pdf")
    mark_uri = _file_b64_uri(OFFICIAL_MARK_SVG, "image/svg+xml")
    mark_img = f'<img src="{mark_uri}" style="height:12px;width:auto;vertical-align:-2px;margin-right:6px;" />'

    header_html = f"""
    <div style="width:100%;font-family:'Segoe UI',sans-serif;font-size:7.5pt;color:#60627a;
                padding:0 14mm 4px 14mm;border-bottom:1px solid #e1e2ec;
                display:flex;justify-content:space-between;align-items:center;">
      <span style="display:flex;align-items:center;">{mark_img}<strong style="color:#1a1a50;">PrathamOne EduOS</strong>&nbsp;&middot; Sealed DB Credential Blueprint ({BLUEPRINT_VERSION})</span>
      <span style="color:#eb8b3a;font-weight:700;">Zero-Plaintext .env &middot; DPAPI + SCRAM-SHA-256</span>
    </div>
    """

    footer_html = """
    <div style="width:100%;font-family:'Segoe UI',sans-serif;font-size:7.2pt;color:#60627a;
                padding:4px 14mm 0 14mm;border-top:1px solid #e1e2ec;
                display:flex;justify-content:space-between;align-items:center;">
      <span><strong style="color:#1a1a50;">Author:</strong> Jawahar R. Mallah (System Architect) &middot; SmritiSys &amp; AITDL Networks</span>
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
            "title": f"PrathamOne EduOS {BLUEPRINT_VERSION} — Sealed DB Credential & Vault Hardening Blueprint",
            "author": "Jawahar R. Mallah (SmritiSys & AITDL Networks)",
            "subject": "Eliminating plaintext .env DB exposure via Windows DPAPI, Cython .pyd entropy, and PostgreSQL scram-sha-256",
            "keywords": "PrathamOne EduOS, DPAPI, PostgreSQL, SCRAM-SHA-256, Security Blueprint, Cython",
            "creator": "SmritiSys & AITDL Networks",
        }
    )
    doc.save(str(pdf_path))
    doc.close()
    temp_pdf.unlink(missing_ok=True)


def build_blueprint_pptx(pptx_path: Path) -> None:
    """Generate a 6-slide widescreen PPTX presentation covering options and target 4-layer architecture."""
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    prs.core_properties.title = f"PrathamOne EduOS {BLUEPRINT_VERSION} — Sealed DB Credential Blueprint"
    prs.core_properties.author = "Jawahar R. Mallah"
    prs.core_properties.subject = "Zero-Plaintext .env, DPAPI Sealed Secrets, and PostgreSQL scram-sha-256 Architecture"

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

    # SLIDE 1: COVER
    s1 = prs.slides.add_slide(blank)
    _rect(s1, 0, 0, 13.333, 7.5, BG_LIGHT)
    _rect(s1, 0, 0, 13.333, 0.42, NAVY)
    _rect(s1, 0, 0.42, 13.333, 0.04, ORANGE)
    _tb(
        s1,
        0.6,
        0.07,
        8.2,
        0.28,
        f"PRATHAMONE EduOS  ·  DATABASE CREDENTIAL HARDENING BLUEPRINT ({BLUEPRINT_VERSION})",
        size=9,
        color=WHITE,
        bold=True,
        anchor=MSO_ANCHOR.MIDDLE,
    )
    _tb(
        s1,
        9.0,
        0.07,
        3.73,
        0.28,
        "SmritiSys & AITDL Networks  ·  Rule 018 Architecture",
        size=9,
        color=RGBColor(246, 186, 134),
        bold=True,
        align=PP_ALIGN.RIGHT,
        anchor=MSO_ANCHOR.MIDDLE,
    )
    _card(s1, 0.6, 0.72, 12.133, 6.02, fill=WHITE, border=ORANGE, radius_pt=1.5)
    _add_svg_picture(s1, prs, svg_part, fallback_png, 1.0, 1.12, 3.8)
    _tb(s1, 1.0, 2.15, 11.0, 0.30, "ZERO-PLAINTEXT .ENV  ·  WINDOWS DPAPI  ·  POSTGRESQL SCRAM-SHA-256", size=10.5, color=ORANGE_DEEP, bold=True)
    _tb(s1, 1.0, 2.50, 10.8, 1.20, "Sealed Database Credential &\nAnti-Tamper Vault Blueprint", size=30, color=NAVY, bold=True)
    _tb(
        s1,
        1.0,
        3.95,
        10.8,
        1.10,
        "Eliminating plaintext POSTGRES_PASSWORD / DATABASE_URL exposure in .env and blocking unauthorized local psql / pgAdmin tampering while preserving 1-click non-destructive upgrades.",
        size=13,
        color=MUTED,
    )
    _card(s1, 1.0, 5.35, 11.3, 0.95, fill=NAVY_SOFT, border=NAVY)
    _tb(
        s1,
        1.25,
        5.50,
        10.8,
        0.65,
        "Prepared by Jawahar R. Mallah (Product & System Architect)  |  SmritiSys & AITDL Networks  |  Target Baseline: v1.202.0 Roadmap",
        size=10.5,
        color=NAVY,
        bold=True,
    )

    # SLIDE 2: CURRENT RISK AUDIT
    s2 = prs.slides.add_slide(blank)
    _chrome(
        s2,
        prs,
        "01 · Current State Risk Audit",
        "Why Compiling a Password Alone Cannot Protect Local PostgreSQL",
        "Audited directly against backend/run_server.py and installer/prathamone_setup.iss (v1.201.1).",
        2,
        total,
        logo_w,
        svg_part,
        fallback_png,
    )
    _feature_card(
        s2,
        0.6,
        1.95,
        3.85,
        3.40,
        "Risk 01 · Disk File",
        "Plaintext .env Secrets",
        "%LOCALAPPDATA%\\PrathamOneEduOS\\.env currently stores POSTGRES_PASSWORD, DATABASE_URL, and SECRET_KEY in readable text.",
        ORANGE,
    )
    _feature_card(
        s2,
        4.74,
        1.95,
        3.85,
        3.40,
        "Risk 02 · pg_hba.conf",
        "Loopback -A trust Mode",
        "PostgreSQL initializes with '-U postgres -A trust', so psql, pgAdmin, or DBeaver can connect on 127.0.0.1:5433 with zero password.",
        NAVY,
    )
    _feature_card(
        s2,
        8.88,
        1.95,
        3.85,
        3.40,
        "Risk 03 · Static Binary Key",
        "Why Hardcoding Fails",
        "Embedding a fixed password inside .exe gives every customer the same key and breaks offline protection unless pg_hba moves to SCRAM.",
        EMERALD,
    )
    _card(s2, 0.6, 5.60, 12.133, 1.05, fill=AMBER_BG, border=ORANGE)
    _tb(
        s2,
        0.85,
        5.82,
        11.6,
        0.60,
        "Key Design Principle: Both file-at-rest sealing (Windows DPAPI + .pyd pepper) AND PostgreSQL authentication enforcement (scram-sha-256) are required together.",
        size=11.5,
        color=NAVY,
        bold=True,
    )

    # SLIDE 3: OPTIONS COMPARISON MATRIX
    s3 = prs.slides.add_slide(blank)
    _chrome(
        s3,
        prs,
        "02 · Architecture Decision Matrix",
        "4 Engineering Options Evaluated for PrathamOne EduOS Desktop",
        "Option 3 is the recommended production baseline; Option 4 adds per-boot rotation and ledger hash chaining.",
        3,
        total,
        logo_w,
        svg_part,
        fallback_png,
    )
    rows_data = [
        ["Option", "Design Pattern", "File & Memory Security", "Blocks psql / DB Edit?", "Status"],
        ["Option 1", "Plaintext .env + -A trust", "Exposed on disk & env", "No", "Current Baseline"],
        ["Option 2", "Hardcode string inside config.pyd", "Shared static key risk", "No if trust stays", "Not Recommended"],
        ["Option 3", "Windows DPAPI + .pyd Pepper + scram-sha-256 + App Role", "OS & machine bound + RAM only", "Yes (Strong)", "RECOMMENDED"],
        ["Option 4", "Option 3 + Boot Rotation + NTFS ACL + Ledger SHA-256", "Maximum defense + tamper alerts", "Yes + Detect Edits", "Enterprise Plus"],
    ]
    tbl = s3.shapes.add_table(5, 5, Inches(0.6), Inches(1.95), Inches(12.133), Inches(3.85)).table
    widths = [Inches(1.3), Inches(3.6), Inches(2.5), Inches(2.4), Inches(2.333)]
    for idx, w in enumerate(widths):
        tbl.columns[idx].width = w
    for r_idx, row in enumerate(rows_data):
        for c_idx, val in enumerate(row):
            cell = tbl.cell(r_idx, c_idx)
            cell.fill.solid()
            if r_idx == 0:
                cell.fill.fore_color.rgb = NAVY
            elif r_idx == 3:
                cell.fill.fore_color.rgb = EMERALD_BG
            else:
                cell.fill.fore_color.rgb = WHITE if r_idx % 2 == 1 else BG_LIGHT
            p = cell.text_frame.paragraphs[0]
            p.text = val
            p.font.size = Pt(11 if r_idx == 0 else 10.5)
            p.font.bold = r_idx == 0 or r_idx == 3 or c_idx == 0
            p.font.color.rgb = WHITE if r_idx == 0 else (EMERALD if r_idx == 3 else INK)
    _card(s3, 0.6, 6.02, 12.133, 0.72, fill=NAVY_SOFT, border=NAVY)
    _tb(
        s3,
        0.85,
        6.16,
        11.6,
        0.44,
        "Recommendation: Roll out Option 3 in the next minor release (v1.202.0) cleanly preserving Rule 013 upgrades and Rule 018 Gate 1 .pyd sealing.",
        size=11,
        color=NAVY,
        bold=True,
    )

    # SLIDE 4: 4-LAYER RECOMMENDED ARCHITECTURE
    s4 = prs.slides.add_slide(blank)
    _chrome(
        s4,
        prs,
        "03 · Target Security Design",
        "4-Layer Zero-Plaintext Sealed Database Vault",
        "Secrets never sit readable on disk or OS child environments.",
        4,
        total,
        logo_w,
        svg_part,
        fallback_png,
    )
    _feature_card(
        s4,
        0.6,
        1.95,
        5.9,
        2.15,
        "Layer 01 · Encrypted Storage",
        "Windows DPAPI (vault.dpapi) + .pyd Entropy",
        "Generate per-install 256-bit DB password & SECRET_KEY; seal with CryptProtectData + compiled Cython pepper inside config.pyd. Zero passwords inside .env.",
        NAVY,
    )
    _feature_card(
        s4,
        6.83,
        1.95,
        5.9,
        2.15,
        "Layer 02 · PostgreSQL Engine Lock",
        "SCRAM-SHA-256 + Non-Superuser App Role",
        "Rewrite pg_hba.conf to scram-sha-256 on 127.0.0.1/32 only. Run runtime queries via restricted prathamone_app role instead of postgres superuser.",
        ORANGE,
    )
    _feature_card(
        s4,
        0.6,
        4.35,
        5.9,
        2.15,
        "Layer 03 · Process & RAM Isolation",
        "Memory-Only Engine & Env Scrubbing",
        "Build SQLAlchemy engine directly from unsealed RAM secrets inside database.pyd; scrub DATABASE_URL / POSTGRES_PASSWORD from os.environ after init.",
        EMERALD,
    )
    _feature_card(
        s4,
        6.83,
        4.35,
        5.9,
        2.15,
        "Layer 04 · Tamper Detection",
        "Per-Boot Rotation & Ledger SHA-256 Chain",
        "Optionally rotate app credentials per boot, restrict data\\ NTFS ACLs to user + System, and validate row hash-chains on fees & license tables.",
        NAVY,
    )

    # SLIDE 5: IN-PLACE UPGRADE FLOW (RULE 013)
    s5 = prs.slides.add_slide(blank)
    _chrome(
        s5,
        prs,
        "04 · Migration & Upgrade Continuity",
        "Zero-Breakage Rollout Over Existing Customer Installs",
        "Guaranteed compliance with Rule 013 (In-Place Upgrades) and Rule 018 (Full Gate 1 .pyd Protection).",
        5,
        total,
        logo_w,
        svg_part,
        fallback_png,
    )
    _feature_card(
        s5,
        0.6,
        2.00,
        3.85,
        3.25,
        "Phase 01 · Snapshot",
        "Automated .edu v3 Backup",
        "Setup takes an encrypted RAM-streamed .edu v3 pre-upgrade snapshot before replacing binaries or touching pg_hba.conf.",
        NAVY,
    )
    _feature_card(
        s5,
        4.74,
        2.00,
        3.85,
        3.25,
        "Phase 02 · Auto-Seal",
        "One-Time Secret Migration",
        "run_server.py detects legacy plaintext .env credentials, seals them into vault.dpapi, rotates DB password, enables SCRAM, and cleans .env.",
        ORANGE,
    )
    _feature_card(
        s5,
        8.88,
        2.00,
        3.85,
        3.25,
        "Phase 03 · Safe Diagnostics",
        "Zero Credential Exposure",
        "Health checks & support continue via --integrity-check and encrypted .edu v3 vaults without exposing raw DB passwords to campus users.",
        EMERALD,
    )
    _card(s5, 0.6, 5.50, 12.133, 1.05, fill=AMBER_BG, border=ORANGE)
    _tb(
        s5,
        0.85,
        5.72,
        11.6,
        0.60,
        "Important Note: Full Gate 1 Cython (.pyd) + Gate 2 Nuitka manifest sealing ensures app/core/config.pyd entropy cannot be edited in plaintext Python.",
        size=11,
        color=NAVY,
        bold=True,
    )

    # SLIDE 6: IMPLEMENTATION CHECKLIST
    s6 = prs.slides.add_slide(blank)
    _chrome(
        s6,
        prs,
        "05 · Engineering Action Plan",
        "5 Concrete Steps to Ship Sealed Vault Security (v1.202.0)",
        "Clean, modular implementation aligned cleanly to PrathamOne EduOS SSOT governance.",
        6,
        total,
        logo_w,
        svg_part,
        fallback_png,
    )
    _card(s6, 0.6, 2.00, 12.133, 4.55, fill=NAVY, border=ORANGE, radius_pt=1.5)
    _tb(s6, 1.0, 2.30, 11.2, 0.35, "RECOMMENDED IMPLEMENTATION ROADMAP", size=10.5, color=RGBColor(246, 186, 134), bold=True)
    steps_txt = (
        "1. Add CryptProtectData / CryptUnprotectData sealed vault module inside app/core/vault_secrets.py (compiled to .pyd).\n"
        "2. Update backend/run_server.py (_ensure_env_file & _start_embedded_postgres) to keep .env credential-free and replace '-A trust' with 'scram-sha-256'.\n"
        "3. Update installer/prathamone_setup.iss initdb parameters and apply strict Windows NTFS ACLs on user-writable data\\ and vault.dpapi.\n"
        "4. Add least-privilege PostgreSQL runtime role (prathamone_app) + legacy plaintext .env -> vault.dpapi auto-migrator for seamless upgrades.\n"
        "5. Ship via full Gate 1-4 build pipeline (python build_staging/build_release.py --archive-release) + Authenticode signatures."
    )
    _tb(s6, 1.0, 2.80, 11.2, 2.85, steps_txt, size=12, color=WHITE)
    _tb(
        s6,
        1.0,
        5.90,
        11.2,
        0.40,
        "Author: Jawahar R. Mallah  ·  SmritiSys & AITDL Networks  ·  PrathamOne EduOS Coaching Institute Edition",
        size=10,
        color=RGBColor(200, 204, 232),
        bold=True,
    )

    prs.save(str(pptx_path))
    fallback_png.unlink(missing_ok=True)


def main() -> None:
    SECURITY_DOCS_DIR.mkdir(parents=True, exist_ok=True)
    pdf_out = SECURITY_DOCS_DIR / PDF_NAME
    pptx_out = SECURITY_DOCS_DIR / PPTX_NAME

    build_blueprint_pdf(pdf_out)
    build_blueprint_pptx(pptx_out)

    print(f"Blueprint PDF generated : {pdf_out} ({pdf_out.stat().st_size} bytes)")
    print(f"Blueprint PPTX generated: {pptx_out} ({pptx_out.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
