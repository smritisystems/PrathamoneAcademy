# /**
#  * @file        generate_security_whitepaper.py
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
#  * @description Generates PrathamOne EduOS Enterprise Security, Cryptographic Vault & DPDP Act 2023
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
    CODEX_IMG_PATH,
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


SEC_PDF_NAME = f"PrathamOne_EduOS_Security_DPDP_Whitepaper_{PRODUCT_VERSION}.pdf"
SEC_PPTX_NAME = f"PrathamOne_EduOS_Security_DPDP_Deck_{PRODUCT_VERSION}.pptx"


def build_security_pdf_html() -> str:
    """Constructs the 4-page A4 Security, .edu v3 Cryptographic Vault & DPDP Act 2023 Whitepaper."""
    logo_uri = _file_b64_uri(OFFICIAL_LOGO_SVG, "image/svg+xml")

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<title>PrathamOne EduOS {PRODUCT_VERSION} &mdash; Security &amp; DPDP Act 2023 Whitepaper</title>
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
    font-size: 9.3pt;
    line-height: 1.48;
    -webkit-print-color-adjust: exact;
    print-color-adjust: exact;
  }}
  .page {{ page-break-after: always; break-after: page; }}
  .page:last-child {{ page-break-after: auto; break-after: auto; }}
  .eyebrow {{ margin: 0 0 5px; color: #eb8b3a; font-size: 8pt; font-weight: 800; letter-spacing: 0.13em; text-transform: uppercase; }}
  h1 {{ margin: 0 0 8px; color: #1a1a50; font-size: 21pt; line-height: 1.15; letter-spacing: -0.02em; }}
  h2 {{ margin: 0 0 8px; color: #1a1a50; font-size: 15pt; line-height: 1.2; }}
  h3 {{ margin: 0 0 4px; color: #1a1a50; font-size: 10.4pt; }}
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
  .hero p {{ color: #d8daee; font-size: 9.6pt; }}
  .logo-pill {{ display: inline-block; background: #ffffff; padding: 7px 13px; border-radius: 7px; margin-bottom: 12px; }}
  .logo-pill img {{ height: 32px; width: auto; display: block; }}
  .pill-row {{ display: flex; flex-wrap: wrap; gap: 6px; margin-top: 8px; }}
  .pill {{ padding: 4px 10px; border-radius: 999px; font-size: 7.8pt; font-weight: 700; background: rgba(255,255,255,0.12); color: #ffffff; border: 1px solid rgba(255,255,255,0.22); }}
  .pill.accent {{ background: #eb8b3a; border-color: #eb8b3a; }}
  .stat-row {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 9px; margin: 12px 0; }}
  .stat-box {{ background: #f8f8fc; border: 1px solid #e1e2ec; border-top: 3px solid #1a1a50; border-radius: 7px; padding: 9px; text-align: center; }}
  .stat-num {{ display: block; font-size: 14pt; font-weight: 800; color: #1a1a50; }}
  .stat-label {{ display: block; font-size: 7.4pt; color: #60627a; font-weight: 600; margin-top: 2px; }}
  .grid-2 {{ display: grid; grid-template-columns: 1fr 1fr; gap: 11px; margin-bottom: 11px; }}
  .grid-3 {{ display: grid; grid-template-columns: repeat(3, 1fr); gap: 10px; margin-bottom: 11px; }}
  .card {{ background: #f8f8fc; border: 1px solid #e1e2ec; border-radius: 8px; padding: 11px 13px; }}
  .card.white {{ background: #ffffff; }}
  .card.navy-left {{ border-left: 3.5px solid #1a1a50; }}
  .card.accent-left {{ border-left: 3.5px solid #eb8b3a; }}
  .card.green-left {{ border-left: 3.5px solid #32896e; background: #f4fbf8; }}
  .card-tag {{ font-size: 7.4pt; font-weight: 800; color: #eb8b3a; letter-spacing: 0.09em; text-transform: uppercase; margin-bottom: 3px; }}
  table {{ width: 100%; border-collapse: collapse; margin: 8px 0 11px; font-size: 8.2pt; }}
  th {{ background: #1a1a50; color: #ffffff; text-align: left; padding: 6.5px 8px; font-weight: 700; }}
  td {{ padding: 6px 8px; border-bottom: 1px solid #e1e2ec; vertical-align: top; }}
  tr:nth-child(even) td {{ background: #fafafe; }}
  .col-win {{ background: #f4fbf8 !important; color: #164e3f; font-weight: 700; }}
  .callout {{ background: #fff7ed; border: 1px solid #f7c99d; border-left: 4px solid #eb8b3a; border-radius: 7px; padding: 9px 12px; font-size: 8.4pt; margin: 8px 0; }}
  .author-box {{ background: #ffffff; border: 1.5px solid #1a1a50; border-radius: 9px; padding: 12px 14px; margin-top: 10px; }}
  .monogram {{ display: inline-grid; place-items: center; width: 24px; height: 24px; border-radius: 50%; background: #1a1a50; color: #ffffff; font-weight: 800; font-size: 8pt; border: 1.5px solid #eb8b3a; margin-right: 6px; }}
  code {{ font-family: Consolas, monospace; background: #eeeff9; color: #1a1a50; padding: 1px 4px; border-radius: 3px; font-size: 8pt; }}
  ul.compact {{ margin: 4px 0 0; padding-left: 14px; }}
  ul.compact li {{ margin-bottom: 3px; font-size: 8.1pt; }}
</style>
</head>
<body>

<!-- PAGE 1: SECURITY WHITEPAPER COVER & AUTHOR ATTRIBUTION -->
<section class="page">
  <div class="hero">
    <div class="logo-pill"><img src="{logo_uri}" alt="PrathamOne EduOS" /></div>
    <p class="eyebrow" style="color:#f6ba86;">Architecture Whitepaper &middot; Data Protection &amp; Audit Governance &middot; {PRODUCT_VERSION}</p>
    <h1>Zero-Server-Access Architecture, AES-256 Vaults &amp; India DPDP Act 2023 Compliance.</h1>
    <p>Technical briefing for Coaching Institute Directors, Chartered Accountants, Trustees, and IT Teams evaluating physical campus storage, ledger immutability, anti-poaching controls, and signed Windows binary integrity.</p>
    <div class="pill-row">
      <span class="pill accent">Zero Cloud Storage</span>
      <span class="pill">Triple-Key .edu v3 Vaults</span>
      <span class="pill">7-Table Ledger Lock</span>
      <span class="pill">Authenticode SHA-256 Signed</span>
    </div>
  </div>

  <div class="stat-row">
    <div class="stat-box"><span class="stat-num">0 Bytes</span><span class="stat-label">Student PII in Vendor Cloud</span></div>
    <div class="stat-box"><span class="stat-num">AES-256</span><span class="stat-label">GCM + HMAC-SHA256</span></div>
    <div class="stat-box"><span class="stat-num">52 .pyd</span><span class="stat-label">Compiled Integrity Modules</span></div>
    <div class="stat-box"><span class="stat-num">8-Layer</span><span class="stat-label">Startup Self-Diagnostics</span></div>
  </div>

  <div class="grid-2">
    <div class="card navy-left">
      <div class="card-tag">Privacy by Physical Isolation</div>
      <h3>Zero Vendor Server Access</h3>
      <p style="font-size:8.2pt;margin:0;">Student records, parent phone registers, KYC files, exam marks, and cash receipts execute strictly inside your local Windows Data Vault (port <code>5433</code> isolated)&mdash;never transmitted to shared cloud databases.</p>
    </div>
    <div class="card green-left">
      <div class="card-tag">DPDP Act 2023 Readiness</div>
      <h3>Data Fiduciary Simplification</h3>
      <p style="font-size:8.2pt;margin:0;">By keeping 100% of Data Principal (student/parent) records strictly on campus hardware, coaching institutes avoid multi-tenant SaaS breach exposure and third-party sub-processor risk.</p>
    </div>
  </div>

  <div class="author-box">
    <div class="card-tag">Whitepaper Authorship &amp; Security Governance Control</div>
    <p style="font-size:8.1pt;color:#60627a;margin-bottom:8px;">Issued by SmritiSys &amp; AITDL Networks Architecture Group &middot; Version <strong>{PRODUCT_VERSION}</strong> &middot; December 2026</p>
    <div class="grid-2" style="margin-bottom:4px;">
      <div class="card white">
        <p style="margin-bottom:3px;"><span class="monogram">JM</span><strong>Jawahar R. Mallah</strong></p>
        <p style="font-size:7.8pt;color:#eb8b3a;font-weight:700;margin-bottom:3px;">System Architect &amp; Principal Systems Engineer (Whitepaper Author)</p>
        <p style="font-size:7.8pt;color:#474963;margin:0;">Architect of PrathamOne EduOS&rsquo;s Rule 010 View-First governance, triple-key AES-256-GCM <code>.edu v3</code> vault cryptography, CodeX numeric masking, and Authenticode build verification.</p>
      </div>
      <div class="card white">
        <p style="margin-bottom:3px;"><span class="monogram">PM</span><strong>Pushpa M</strong></p>
        <p style="font-size:7.8pt;color:#eb8b3a;font-weight:700;margin-bottom:3px;">Founder &amp; Managing Director, SmritiSys &amp; AITDL Networks</p>
        <p style="font-size:7.8pt;color:#474963;margin:0;">Signatory of the PrathamOne Zero-Server-Access Guarantee Pledge protecting coaching institute lead &amp; financial sovereignty across India.</p>
      </div>
    </div>
  </div>
</section>

<!-- PAGE 2: SIX NON-NEGOTIABLE SECURITY LAYERS -->
<section class="page">
  <p class="eyebrow">01 &middot; Defense-in-Depth Safeguards</p>
  <h2>Six Architectural Layers Protecting Academic &amp; Financial Integrity.</h2>
  <p class="muted">Security in PrathamOne EduOS is enforced at the database engine, API permission layer, and desktop executable level&mdash;never left as optional UI settings.</p>

  <div class="grid-2">
    <div class="card white navy-left">
      <div class="card-tag">Layer 01 &middot; Rule 010</div>
      <h3>Default View-First Read-Only Mode</h3>
      <p style="font-size:8.2pt;margin:0;">Every workspace opens locked in read-only View Mode. Creating, modifying, or deleting any record requires explicitly enabling scoped Edit Mode, which auto-resets immediately on route navigation, logout, or 8-hour token expiry.</p>
    </div>
    <div class="card white accent-left">
      <div class="card-tag">Layer 02 &middot; SmritiBooks</div>
      <h3>7-Table Permanent Delete Blocks</h3>
      <p style="font-size:8.2pt;margin:0;">Posted fee receipts (<code>REC-YYYY-XXXXXX</code>), issued invoices, concession approvals, exam marks, and teacher payouts lock permanently against deletion. Student exits archive history while keeping past financial ledgers intact.</p>
    </div>
    <div class="card white green-left">
      <div class="card-tag">Layer 03 &middot; Anti-Poaching</div>
      <h3>CodeX UI Masking &amp; PIN Reveal</h3>
      <p style="font-size:8.2pt;margin:0;">Configurable bijective 0&ndash;9 numeric masking hides raw rupee totals and parent mobile strings on reception counters during active shifts, while authorized directors reveal values via a PIN-gated modal.</p>
    </div>
    <div class="card white navy-left">
      <div class="card-tag">Layer 04 &middot; Cryptography</div>
      <h3>Triple-Key .edu v3 Encrypted Vaults</h3>
      <p style="font-size:8.2pt;margin:0;">Backups stream through RAM-only compression wrapped in AES-256-GCM encryption + HMAC-SHA256 tamper validation, unlocked via License Key (PBKDF2 600k), Email OTP, or X25519 emergency escrow.</p>
    </div>
    <div class="card white accent-left">
      <div class="card-tag">Layer 05 &middot; LAN Trust</div>
      <h3>Campus Root CA &amp; Device Binding</h3>
      <p style="font-size:8.2pt;margin:0;">Each Windows host issues an institute-specific local Root CA (<code>Smritisys_AITDL_Local_CA.cer</code>) so multi-device staff Wi-Fi sessions run encrypted over LAN HTTPS with per-device revocation control.</p>
    </div>
    <div class="card white green-left">
      <div class="card-tag">Layer 06 &middot; Anti-Tamper</div>
      <h3>52 Cython Modules &amp; SHA-256 Manifest</h3>
      <p style="font-size:8.2pt;margin:0;">Critical backend security modules compile into protected binary extensions verified at launch against an embedded SHA-256 runtime manifest, blocking unauthorized modifications or database-clone spoofing.</p>
    </div>
  </div>

  <div class="callout">
    <strong>8-Layer Startup Self-Diagnostics &amp; Rule 013 Upgrades:</strong> Prior to applying any version update over an existing installation, the Windows installer automatically executes a full database backup snapshot, preserves your encrypted <code>\\data</code> cluster and <code>.env</code> secrets, and evolves schema safely in place.
  </div>
</section>

<!-- PAGE 3: INDIA DPDP ACT 2023 & ACCOUNTING AUDIT COMPLIANCE -->
<section class="page">
  <p class="eyebrow">02 &middot; Regulatory &amp; Statutory Alignment</p>
  <h2>India DPDP Act 2023 &amp; Chartered Accountant Audit Readiness.</h2>
  <p class="muted">How local-first campus custody simplifies compliance for coaching institutes handling minor student profiles, guardian mobile numbers, and annual fee collections.</p>

  <table>
    <thead>
      <tr>
        <th style="width:26%;">Compliance / Audit Requirement</th>
        <th style="width:34%;">Typical Cloud Coaching Software Risk</th>
        <th style="width:40%;">PrathamOne EduOS Guarantee</th>
      </tr>
    </thead>
    <tbody>
      <tr>
        <td><strong>DPDP Act 2023 Data Custody</strong></td>
        <td>Student &amp; parent phone numbers replicated to multi-tenant third-party cloud servers.</td>
        <td class="col-win">Zero third-party processor upload; PII resides physically inside the institute campus PC.</td>
      </tr>
      <tr>
        <td><strong>Cross-Border Transfer Exposure</strong></td>
        <td>Cloud CDN logs or analytics scripts route Indian learner records offshore.</td>
        <td class="col-win">Zero external telemetry; works 100% offline with external Wi-Fi disconnected.</td>
      </tr>
      <tr>
        <td><strong>Breach &amp; Staff Export Control</strong></td>
        <td>Front-desk logins bulk-download Excel sheets containing 5+ years of parent numbers.</td>
        <td class="col-win">View-First locks, 7-role RBAC scopes &amp; CodeX masking restrict bulk export paths.</td>
      </tr>
      <tr>
        <td><strong>Receipt Audit Continuity</strong></td>
        <td>Deleted or overwritten receipts cause reconciliation mismatches for CA tax audits.</td>
        <td class="col-win">Sequential immutable receipts + Maker-Checker waivers + denomination cash drawer closings.</td>
      </tr>
      <tr>
        <td><strong>Backup Retention &amp; Recovery</strong></td>
        <td>Stopped subscription severs access to historical multi-year financial archives.</td>
        <td class="col-win">Portable <code>.edu v3</code> vaults belong exclusively to the institute on local SSD/USB media.</td>
      </tr>
    </tbody>
  </table>

  <p class="eyebrow" style="margin-top:8px;">03 &middot; Binary &amp; Checksum Verification For IT Teams</p>
  <div class="card white navy-left">
    <h3>Verify Every Official Release Before Running Setup ({PRODUCT_VERSION})</h3>
    <p style="font-size:8.2pt;">All 4 runtime executables are Authenticode-signed by <strong>PrathamOne Solutions</strong> with published SHA-256 verification checksums on <code>prathamone.com/downloads/</code>. Runtime logs isolate cleanly under <code>%LOCALAPPDATA%\\PrathamOneEduOS\\logs</code> with zero sensitive install-folder clutter.</p>
    <p style="margin:4px 0 0;"><code>Get-AuthenticodeSignature .\PrathamOne_EduOS_Setup_{PRODUCT_VERSION}.exe | Select-Object Status, SignerCertificate</code></p>
  </div>
</section>

<!-- PAGE 4: 3-2-1 CAMPUS BACKUP SOP & CONTACT -->
<section class="page">
  <p class="eyebrow">04 &middot; Recommended Institute Vault Policy</p>
  <h2>3-2-1 Encrypted Backup Best Practices &amp; Live Audit Sign-Off.</h2>
  <p class="muted">We recommend coaching institutes follow this simple 3-2-1 routine inside the Housekeeping module so hardware failure or ransomware never interrupts admissions.</p>

  <div class="grid-3">
    <div class="card white navy-left">
      <div class="card-tag">Copy 1 &middot; Automated Host</div>
      <h3>Daily SSD Snapshots</h3>
      <p style="font-size:8.2pt;margin:0;">Scheduled automatic <code>.edu v3</code> vault exports run silently on the Windows Host PC with integrity-freshness alerts (&lt;36h threshold).</p>
    </div>
    <div class="card white accent-left">
      <div class="card-tag">Copy 2 &middot; Physical Media</div>
      <h3>Weekly USB / External Drive</h3>
      <p style="font-size:8.2pt;margin:0;">Copy the encrypted <code>.edu v3</code> file onto a Director-held USB drive or secondary campus laptop every Saturday evening.</p>
    </div>
    <div class="card white green-left">
      <div class="card-tag">Copy 3 &middot; Private Cloud</div>
      <h3>Director&rsquo;s Personal Drive</h3>
      <p style="font-size:8.2pt;margin:0;">Because <code>.edu v3</code> files are already AES-256-GCM encrypted before leaving PrathamOne, uploading to the owner&rsquo;s private Google Drive keeps zero plaintext exposed.</p>
    </div>
  </div>

  <div style="background:#1a1a50;color:#ffffff;border-radius:10px;padding:18px 22px;margin-top:12px;">
    <p class="eyebrow" style="color:#f6ba86;margin-bottom:4px;">Verify It Yourself With Our Engineers</p>
    <h2 style="color:#ffffff;margin-bottom:6px;">Request a Live Wi-Fi-Off Security &amp; Vault Demonstration.</h2>
    <p style="color:#d8daee;font-size:8.8pt;margin-bottom:12px;">Inspect Authenticode certificates, test CodeX numeric counter masking, and verify <code>.edu v3</code> vault recovery directly with our systems engineering desk.</p>
    <div class="grid-2" style="margin-bottom:0;">
      <div style="background:rgba(255,255,255,0.08);padding:10px 12px;border-radius:7px;">
        <strong style="color:#f6ba86;font-size:8pt;text-transform:uppercase;">Security &amp; Compliance Desk</strong><br />
        <span style="font-size:8.8pt;">Phone / WhatsApp: <strong>+91 9323 023 007 &middot; +91 9324 117 007</strong><br />Email: <strong>contact@prathamone.com</strong> &middot; <strong>support@prathamone.com</strong><br />Trust Portal: <strong>https://prathamone.com/trust/</strong></span>
      </div>
      <div style="background:rgba(255,255,255,0.08);padding:10px 12px;border-radius:7px;">
        <strong style="color:#f6ba86;font-size:8pt;text-transform:uppercase;">Whitepaper Authority &amp; Author</strong><br />
        <span style="font-size:8.5pt;"><strong>Author &amp; System Architect:</strong> Jawahar R. Mallah<br /><strong>Founder &amp; Managing Director:</strong> Pushpa M<br /><strong>Organization:</strong> SmritiSys &amp; AITDL Networks<br /><strong>Edition:</strong> Coaching Institute Edition ({PRODUCT_VERSION})</span>
      </div>
    </div>
  </div>
</section>

</body>
</html>
"""


def build_security_pdf(pdf_path: Path) -> None:
    """Renders Security & DPDP Whitepaper PDF with running SVG headers, author footers & metadata."""
    html = build_security_pdf_html()
    temp_pdf = pdf_path.with_suffix(".raw.pdf")
    mark_uri = _file_b64_uri(OFFICIAL_MARK_SVG, "image/svg+xml")
    mark_img = f'<img src="{mark_uri}" style="height:12px;width:auto;vertical-align:-2px;margin-right:6px;" />'

    header_html = f"""
    <div style="width:100%;font-family:'Segoe UI',sans-serif;font-size:7.5pt;color:#60627a;
                padding:0 14mm 4px 14mm;border-bottom:1px solid #e1e2ec;
                display:flex;justify-content:space-between;align-items:center;">
      <span style="display:flex;align-items:center;">{mark_img}<strong style="color:#1a1a50;">PrathamOne EduOS</strong>&nbsp;&middot; Security &amp; DPDP Act 2023 Whitepaper ({PRODUCT_VERSION})</span>
      <span style="color:#eb8b3a;font-weight:700;">Zero-Server-Access Architecture &middot; prathamone.com/trust/</span>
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
            "title": f"PrathamOne EduOS {PRODUCT_VERSION} — Security, AES-256 Vaults & DPDP Act 2023 Whitepaper",
            "author": "Jawahar R. Mallah (System Architect) | Pushpa M (Founder & MD) — SmritiSys & AITDL Networks",
            "subject": "Zero-Server-Access Architecture, Rule 010 View-First Governance, 7-Table Delete Blocks & DPDP Act 2023",
            "keywords": "PrathamOne Security, DPDP Act 2023, AES-256-GCM, edu v3, CodeX, Jawahar R. Mallah, Pushpa M",
            "creator": "SmritiSys & AITDL Networks (https://prathamone.com/trust/)",
        }
    )
    doc.save(str(pdf_path))
    doc.close()
    temp_pdf.unlink(missing_ok=True)


def build_security_pptx(pptx_path: Path) -> None:
    """Generates a 6-slide Security & DPDP Presentation Deck with native OOXML SVG, headers & footers."""
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    prs.core_properties.title = f"PrathamOne EduOS {PRODUCT_VERSION} — Security, Vault & DPDP Act 2023 Deck"
    prs.core_properties.author = "Jawahar R. Mallah"
    prs.core_properties.subject = "Enterprise Security Safeguards, AES-256-GCM Vaults & DPDP Act 2023 Alignment"
    prs.core_properties.comments = (
        "Author & System Architect: Jawahar R. Mallah | Founder & Managing Director: Pushpa M | "
        "SmritiSys & AITDL Networks | https://prathamone.com/trust/"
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

    # SLIDE 1: COVER
    s1 = prs.slides.add_slide(blank)
    _rect(s1, 0, 0, 13.333, 7.5, BG_LIGHT)
    _rect(s1, 0, 0, 13.333, 0.42, NAVY)
    _rect(s1, 0, 0.42, 13.333, 0.04, ORANGE)
    _tb(s1, 0.6, 0.07, 8.2, 0.28, f"PRATHAMONE EduOS  ·  SECURITY, VAULT & DPDP ACT 2023 BRIEFING ({PRODUCT_VERSION})", size=9, color=WHITE, bold=True, anchor=MSO_ANCHOR.MIDDLE)
    _tb(s1, 9.0, 0.07, 3.73, 0.28, "prathamone.com/trust/  ·  +91 9323 023 007", size=9, color=RGBColor(246, 186, 134), bold=True, align=PP_ALIGN.RIGHT, anchor=MSO_ANCHOR.MIDDLE)

    _card(s1, 0.6, 0.72, 12.133, 6.02, fill=WHITE, border=ORANGE, radius_pt=1.5)
    _add_svg_picture(s1, prs, svg_part, fallback_png, 1.0, 1.12, 3.9)

    _tb(s1, 1.0, 2.15, 7.2, 0.30, "ZERO-SERVER-ACCESS  ·  CRYPTOGRAPHIC DATA SOVEREIGNTY", size=10.5, color=ORANGE_DEEP, bold=True)
    _tb(s1, 1.0, 2.48, 7.3, 1.15, "Security, Ledger Immutability & DPDP Act 2023 Compliance.", size=29, color=NAVY, bold=True)
    _tb(
        s1,
        1.0,
        3.68,
        7.1,
        1.05,
        "How PrathamOne EduOS protects coaching institute leads, student KYC profiles, and fee collections using local campus storage, Rule 010 View-First locks, 7-table delete blocks, and triple-key AES-256-GCM vaults.",
        size=12.5,
        color=MUTED,
    )

    stats = [("0 Bytes", "In Vendor Cloud"), ("AES-256", ".edu v3 Vault"), ("52 .pyd", "Compiled Core"), ("8-Layer", "Integrity Checks")]
    for idx, (val, lbl) in enumerate(stats):
        bx = 1.0 + idx * 1.75
        _card(s1, bx, 4.95, 1.60, 1.35, fill=BG_LIGHT, border=BORDER)
        _rect(s1, bx, 4.95, 1.60, 0.06, NAVY if idx % 2 == 0 else ORANGE)
        _tb(s1, bx + 0.1, 5.15, 1.40, 0.55, val, size=20, color=NAVY, bold=True, align=PP_ALIGN.CENTER)
        _tb(s1, bx + 0.1, 5.72, 1.40, 0.42, lbl, size=9.2, color=MUTED, bold=True, align=PP_ALIGN.CENTER)

    _card(s1, 8.55, 1.05, 3.80, 5.25, fill=NAVY, border=NAVY)
    _tb(s1, 8.85, 1.28, 3.20, 0.30, "WHITEPAPER AUTHOR & LEADERSHIP", size=9.5, color=RGBColor(246, 186, 134), bold=True)
    _rect(s1, 8.85, 1.64, 3.20, 0.015, RGBColor(70, 74, 132))
    _tb(s1, 8.85, 1.85, 3.20, 0.32, "Jawahar R. Mallah", size=14.5, color=WHITE, bold=True)
    _tb(s1, 8.85, 2.18, 3.20, 0.32, "System Architect & Principal Systems Engineer", size=9.5, color=RGBColor(246, 186, 134), bold=True)
    _tb(s1, 8.85, 2.50, 3.20, 0.85, "Architect of Rule 010 View-First locks, AES-256-GCM .edu v3 cryptography, CodeX privacy & SHA-256 binary integrity.", size=9.2, color=RGBColor(215, 218, 238))
    _rect(s1, 8.85, 3.45, 3.20, 0.015, RGBColor(70, 74, 132))
    _tb(s1, 8.85, 3.65, 3.20, 0.32, "Pushpa M", size=14.5, color=WHITE, bold=True)
    _tb(s1, 8.85, 3.98, 3.20, 0.32, "Founder & Managing Director", size=9.5, color=RGBColor(246, 186, 134), bold=True)
    _tb(s1, 8.85, 4.30, 3.20, 0.80, "Signatory of the Zero-Server-Access Guarantee Pledge for Indian coaching institutes.", size=9.2, color=RGBColor(215, 218, 238))
    _rect(s1, 8.85, 5.20, 3.20, 0.015, RGBColor(70, 74, 132))
    _tb(s1, 8.85, 5.38, 3.20, 0.72, "Desk: +91 9323 023 007  (8 AM–8 PM IST)\nEmail: contact@prathamone.com\nTrust Portal: https://prathamone.com/trust/", size=9.2, color=WHITE, bold=True)

    _rect(s1, 0.6, 6.95, 12.133, 0.015, BORDER)
    _tb(
        s1, 0.6, 7.01, 10.9, 0.32,
        "Author: Jawahar R. Mallah (System Architect)  ·  Leadership: Pushpa M (Founder & MD)  ·  SmritiSys & AITDL Networks  ·  +91 9323 023 007  ·  prathamone.com",
        size=8.2, color=MUTED, anchor=MSO_ANCHOR.MIDDLE,
    )
    _tb(s1, 11.6, 7.01, 1.133, 0.32, f"Slide 01 / {total:02d}", size=8.8, color=NAVY, bold=True, align=PP_ALIGN.RIGHT, anchor=MSO_ANCHOR.MIDDLE)

    # SLIDE 2: 6 DEFENSE-IN-DEPTH LAYERS
    s2 = prs.slides.add_slide(blank)
    _chrome(s2, prs, "01 · Defense-in-Depth Architecture", "Six Non-Negotiable Security & Ledger Safeguards", "Enforced across database schema, FastAPI policies & compiled runtime binaries.", 2, total, logo_w, svg_part, fallback_png)
    layers = [
        ("Layer 01 · Rule 010", "View-First Read-Only Default", "Workspaces open locked. Scoped Edit Mode auto-resets on navigation, logout, or 8h timeout.", NAVY),
        ("Layer 02 · Immutability", "7-Table Permanent Delete Block", "Posted receipts, invoices, waivers & payouts lock permanently against silent deletions.", ORANGE),
        ("Layer 03 · Anti-Poaching", "CodeX Masking & PIN Reveal", "Front-desk staff work without copying raw fee totals or exporting parent phone registers.", EMERALD),
        ("Layer 04 · Vault Crypto", "Triple-Key .edu v3 Backups", "AES-256-GCM + HMAC-SHA256 encrypted backups via License Key, OTP & X25519 escrow.", NAVY),
        ("Layer 05 · LAN Security", "Local Root CA & Device Binding", "Issued per-campus Root CA secures internal staff Wi-Fi HTTPS across laptops & tablets.", ORANGE),
        ("Layer 06 · Anti-Tamper", "52 Cython .pyd & SHA-256 Manifest", "Critical security core compiled to protected binaries verified at startup against tamper hash.", EMERALD),
    ]
    for i, (tag, head, desc, acc) in enumerate(layers):
        _feature_card(s2, 0.6 + (i % 3) * 4.14, 1.95 + (i // 3) * 2.40, 3.85, 2.15, tag, head, desc, acc)

    # SLIDE 3: DPDP ACT 2023 MATRIX
    s3 = prs.slides.add_slide(blank)
    _chrome(s3, prs, "02 · DPDP Act 2023 & Audit Readiness", "Eliminating Cloud Breach & Statutory Audit Risk", "Why physical campus storage outperforms third-party multi-tenant cloud SaaS.", 3, total, logo_w, svg_part, fallback_png)
    rows = [
        ("Compliance Requirement", "Cloud Coaching CRM Exposure", "PrathamOne EduOS Guarantee"),
        ("DPDP Act 2023 Custody", "PII replicated on third-party multi-tenant servers.", "Zero vendor upload; stays inside physical campus SSD."),
        ("Offshore Routing Risk", "Analytics & CDN scripts mirror telemetry externally.", "Zero external upload; operates 100% with Wi-Fi off."),
        ("Staff Bulk Export Risk", "Counsellors download CSV registers effortlessly.", "View-First locks, 7-role RBAC & CodeX prevent poaching."),
        ("CA Financial Audits", "Overwritten receipts create tax audit gaps.", "Sequential immutable receipts + denomination closing."),
    ]
    tbl = s3.shapes.add_table(len(rows), 3, Inches(0.6), Inches(1.95), Inches(12.133), Inches(3.85)).table
    tbl.columns[0].width = Inches(2.8)
    tbl.columns[1].width = Inches(4.5)
    tbl.columns[2].width = Inches(4.833)
    for r_idx, row in enumerate(rows):
        for c_idx, val in enumerate(row):
            cell = tbl.cell(r_idx, c_idx)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            cell.fill.solid()
            cell.fill.fore_color.rgb = NAVY if r_idx == 0 else (EMERALD_BG if c_idx == 2 else (WHITE if r_idx % 2 == 1 else BG_LIGHT))
            p = cell.text_frame.paragraphs[0]
            p.text = val
            p.font.name = FONT_BODY
            p.font.size = Pt(11 if r_idx == 0 else 10.5)
            p.font.bold = r_idx == 0 or c_idx in (0, 2)
            p.font.color.rgb = WHITE if r_idx == 0 else (RGBColor(20, 75, 58) if c_idx == 2 else INK)
    _card(s3, 0.6, 6.00, 12.133, 0.72, fill=NAVY_SOFT, border=NAVY)
    _tb(s3, 0.85, 6.14, 11.6, 0.44, "Signed Zero-Server-Access Guarantee available for trustees & auditors at prathamone.com/trust/", size=11, color=NAVY, bold=True)

    # SLIDE 4: CODEX + AUTHENTICODE
    s4 = prs.slides.add_slide(blank)
    _chrome(s4, prs, "03 · Counter Masking & Binary Signing", "CodeX Privacy Studio & Windows Authenticode Proof", "Stop front-desk lead harvesting while verifying executable integrity locally.", 4, total, logo_w, svg_part, fallback_png)
    _card(s4, 0.6, 1.95, 7.65, 4.70, fill=WHITE, border=BORDER)
    if CODEX_IMG_PATH.exists():
        s4.shapes.add_picture(str(CODEX_IMG_PATH), Inches(0.75), Inches(2.10), width=Inches(7.35))
    _feature_card(s4, 8.50, 1.95, 4.23, 2.20, "Owner-Controlled Privacy", "Bijective CodeX Masking", "Optional 0–9 numeric mapping masks totals & phone numbers on counter PCs without touching accounting math.", NAVY)
    _feature_card(s4, 8.50, 4.40, 4.23, 2.25, "Cryptographic Releases", "Signed by PrathamOne Solutions", "All 4 executables carry Authenticode signatures + published SHA-256 hashes verifiable via Get-AuthenticodeSignature.", ORANGE)

    # SLIDE 5: 3-2-1 CAMPUS BACKUP POLICY
    s5 = prs.slides.add_slide(blank)
    _chrome(s5, prs, "04 · Business Continuity", "Recommended 3-2-1 Encrypted Campus Vault Routine", "Protect your institute permanently against hardware failure or ransomware.", 5, total, logo_w, svg_part, fallback_png)
    _feature_card(s5, 0.6, 2.00, 3.85, 3.20, "Copy 01 · Host PC", "Daily Scheduled .edu v3 Vaults", "Silent RAM-only AES-256-GCM snapshots save automatically on the Windows host drive with <36h freshness checks.", NAVY)
    _feature_card(s5, 4.74, 2.00, 3.85, 3.20, "Copy 02 · Offline USB", "Weekly Director Pen Drive Copy", "Copy encrypted vault files to a physical USB drive or standby laptop every Saturday so hardware failure recovers fast.", ORANGE)
    _feature_card(s5, 8.88, 2.00, 3.85, 3.20, "Copy 03 · Owner Drive", "Encrypted Off-Campus Copy", "Because .edu v3 files are already AES-256 encrypted locally, even personal cloud copies expose zero plaintext.", EMERALD)
    _card(s5, 0.6, 5.48, 12.133, 1.12, fill=AMBER_BG, border=ORANGE)
    _tb(s5, 0.85, 5.66, 11.6, 0.76, "Rule 013 Upgrade Guarantee: Newer Windows installers take a mandatory pre-upgrade database backup automatically, preserve your {app}\\data cluster and .env secrets, and never require uninstalling first.", size=11, color=NAVY, bold=True)

    # SLIDE 6: VERIFY & CONTACT
    s6 = prs.slides.add_slide(blank)
    _chrome(s6, prs, "05 · Verify Security Live", "Book a 15-Minute Wi-Fi-Off Security Walkthrough", "Test local HTTPS, CodeX masking & vault recovery directly with our engineers.", 6, total, logo_w, svg_part, fallback_png)
    _card(s6, 0.6, 2.05, 12.133, 4.30, fill=NAVY, border=ORANGE, radius_pt=1.5)
    _tb(s6, 1.0, 2.40, 7.2, 0.35, "DIRECT SECURITY & ENGINEERING DESK", size=10, color=RGBColor(246, 186, 134), bold=True)
    _tb(s6, 1.0, 2.82, 7.2, 0.60, "Zero Cloud Access. 100% Verifiable.", size=24, color=WHITE, bold=True)
    _tb(s6, 1.0, 3.60, 7.2, 1.40, "Phone / WhatsApp: +91 9323 023 007  ·  +91 9324 117 007  ·  08779-123-007\nEmail: contact@prathamone.com  ·  support@prathamone.com\nDaily Engineering Hours: 8 AM – 8 PM IST\nTrust & Guarantee Portal: https://prathamone.com/trust/", size=11.5, color=RGBColor(225, 228, 244))
    _card(s6, 8.45, 2.55, 3.85, 3.25, fill=RGBColor(35, 38, 102), border=RGBColor(95, 102, 168))
    _tb(s6, 8.70, 2.80, 3.35, 2.75, "WHITEPAPER AUTHORSHIP\n\nSystem Architect & Author:\nJawahar R. Mallah\n\nFounder & Managing Director:\nPushpa M\n\nSmritiSys & AITDL Networks\nEdition v1.201.0", size=10.5, color=WHITE, bold=True)

    prs.save(str(pptx_path))
    fallback_png.unlink(missing_ok=True)


def main() -> None:
    COMMERCIAL_DIR.mkdir(parents=True, exist_ok=True)
    WEBONE_BROCHURES_DIR.mkdir(parents=True, exist_ok=True)

    pdf_out = COMMERCIAL_DIR / SEC_PDF_NAME
    pptx_out = COMMERCIAL_DIR / SEC_PPTX_NAME

    build_security_pdf(pdf_out)
    build_security_pptx(pptx_out)

    shutil.copy2(pdf_out, WEBONE_BROCHURES_DIR / SEC_PDF_NAME.replace("_", "-"))
    shutil.copy2(pptx_out, WEBONE_BROCHURES_DIR / SEC_PPTX_NAME.replace("_", "-"))

    print(f"Security PDF generated : {pdf_out} ({pdf_out.stat().st_size} bytes)")
    print(f"Security PPTX generated: {pptx_out} ({pptx_out.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
