# /**
#  * @file        report_card_pdf_service.py
#  * @project     PrathamOne Academy Coaching Institute Management System
#  * @module      backend.app.services
#  *
#  * @author      Jawahar R. Mallah
#  * @organization Smritisys & AITDL Networks
#  * @client      Prashant Academy Coaching Institute
#  * @copyright   Copyright (c) 2026 PrathamOne EduOS
#  * @license     Proprietary
#  *
#  * @version     1.0.0
#  * @created     2026-12-03
#  * @updated     2026-12-03
#  *
#  * @description High-fidelity A4 PDF generator for official student examination report cards using PyMuPDF.
#  */

import html
import io
import re
from typing import Any, Dict

import fitz  # PyMuPDF


def sanitize_report_card_filename(student_name: str, exam_name: str) -> str:
    """Build a safe PDF filename for a student examination report card."""
    s_clean = re.sub(r"[^A-Za-z0-9_-]+", "_", (student_name or "Student").strip()).strip("_") or "Student"
    e_clean = re.sub(r"[^A-Za-z0-9_-]+", "_", (exam_name or "Exam").strip()).strip("_") or "Exam"
    return f"ReportCard_{s_clean}_{e_clean}.pdf"


class ReportCardPdfService:
    """Renders structured examination report card data into a standalone A4 PDF."""

    @classmethod
    def generate_report_card_pdf(cls, report: Dict[str, Any]) -> bytes:
        inst = report.get("institution") or {}
        student = report.get("student") or {}
        exam = report.get("examination") or {}
        summary = report.get("summary") or {}
        subjects = report.get("subjects") or []

        inst_name = html.escape(str(inst.get("name") or "PrathamOne EduOS"))
        inst_tagline = html.escape(str(inst.get("tagline") or "Coaching Institute Management System"))
        inst_addr = html.escape(
            ", ".join(p for p in (inst.get("address"), inst.get("city"), inst.get("phone")) if p)
        )

        student_name = html.escape(str(student.get("full_name") or "Student"))
        adm_no = html.escape(str(student.get("admission_number") or "—"))
        roll_no = html.escape(str(student.get("roll_number") or "—"))
        batch_label = html.escape(
            " · ".join(p for p in (student.get("standard_name"), student.get("division_name")) if p) or "—"
        )
        guardian = html.escape(str(student.get("guardian_name") or "—"))

        exam_name = html.escape(str(exam.get("name") or "Examination"))
        exam_type = html.escape(str(exam.get("exam_type") or "Assessment"))

        pct = summary.get("percentage", 0)
        grade = html.escape(str(summary.get("grade") or "—"))
        result_txt = html.escape(str(summary.get("result") or "—"))
        rank_txt = html.escape(str(summary.get("class_rank") or "—"))
        total_obt = summary.get("total_obtained", 0)
        total_max = summary.get("total_max_marks", 0)

        rows_html = []
        for idx, subj in enumerate(subjects, start=1):
            s_name = html.escape(str(subj.get("subject_name") or f"Subject {idx}"))
            max_m = html.escape(str(subj.get("max_marks") or "—"))
            pass_m = html.escape(str(subj.get("passing_marks") or "—"))
            obt = html.escape(str(subj.get("marks_obtained") or "—"))
            s_pct = f"{subj.get('percentage', 0):.1f}%"
            s_grade = html.escape(str(subj.get("grade") or "—"))
            s_status = html.escape(str(subj.get("status") or "—"))
            bg = "#ffffff" if idx % 2 == 1 else "#f8fafc"
            rows_html.append(
                f"<tr style='background:{bg};'>"
                f"<td>{idx}</td>"
                f"<td style='font-weight:600;color:#0f172a;'>{s_name}</td>"
                f"<td style='text-align:right;'>{max_m}</td>"
                f"<td style='text-align:right;'>{pass_m}</td>"
                f"<td style='text-align:right;font-weight:700;'>{obt}</td>"
                f"<td style='text-align:right;'>{s_pct}</td>"
                f"<td style='text-align:center;font-weight:700;'>{s_grade}</td>"
                f"<td style='text-align:center;'>{s_status}</td>"
                f"</tr>"
            )

        if not rows_html:
            rows_html.append(
                "<tr><td colspan='8' style='text-align:center;color:#64748b;padding:16px;'>"
                "No subject marks recorded for this examination yet.</td></tr>"
            )

        result_badge_bg = "#dcfce7" if result_txt.upper() == "PASS" else "#fee2e2"
        result_badge_fg = "#166534" if result_txt.upper() == "PASS" else "#991b1b"

        html_doc = f"""<!DOCTYPE html>
<html>
<head>
<style>
  @page {{ size: A4 portrait; margin: 16mm 14mm; }}
  body {{ font-family: Helvetica, Arial, sans-serif; color: #1e293b; font-size: 9.5pt; line-height: 1.4; }}
  .hdr {{ background: #1a1a50; color: #ffffff; padding: 14px 16px; border-radius: 8px; border-bottom: 4px solid #eb8b3a; }}
  .hdr h1 {{ margin: 0; font-size: 16pt; letter-spacing: 0.3px; }}
  .hdr p {{ margin: 3px 0 0; font-size: 8.5pt; color: #cbd5e1; }}
  .title-bar {{ margin: 12px 0 10px; display: flex; justify-content: space-between; border-bottom: 1.5px solid #cbd5e1; padding-bottom: 6px; }}
  .title-bar h2 {{ margin: 0; font-size: 12pt; color: #1a1a50; text-transform: uppercase; }}
  .meta-box {{ width: 100%; border-collapse: collapse; margin-bottom: 12px; background: #f8fafc; border: 1px solid #cbd5e1; }}
  .meta-box td {{ padding: 6px 10px; font-size: 9pt; border: 1px solid #e2e8f0; }}
  .meta-lbl {{ color: #64748b; font-size: 8pt; text-transform: uppercase; font-weight: 700; display: block; }}
  .marks-tbl {{ width: 100%; border-collapse: collapse; margin-bottom: 14px; }}
  .marks-tbl th {{ background: #1a1a50; color: #ffffff; padding: 7px 8px; font-size: 8.5pt; text-align: left; border: 1px solid #1a1a50; }}
  .marks-tbl td {{ padding: 6px 8px; font-size: 9pt; border: 1px solid #cbd5e1; }}
  .sum-tbl {{ width: 100%; border-collapse: collapse; margin-bottom: 16px; }}
  .sum-tbl td {{ padding: 9px 10px; border: 1px solid #cbd5e1; background: #f8fafc; font-size: 9.5pt; }}
  .badge {{ display: inline-block; padding: 3px 10px; border-radius: 10px; font-weight: 700; background: {result_badge_bg}; color: {result_badge_fg}; }}
  .ftr {{ margin-top: 24px; border-top: 1px solid #cbd5e1; padding-top: 8px; font-size: 8pt; color: #64748b; }}
</style>
</head>
<body>
  <div class="hdr">
    <h1>{inst_name}</h1>
    <p>{inst_tagline}</p>
    {f"<p>{inst_addr}</p>" if inst_addr else ""}
  </div>

  <div class="title-bar">
    <h2>Official Academic Report Card &mdash; {exam_name} ({exam_type})</h2>
  </div>

  <table class="meta-box">
    <tr>
      <td><span class="meta-lbl">Student Name</span><strong>{student_name}</strong></td>
      <td><span class="meta-lbl">Admission / ID</span>{adm_no}</td>
      <td><span class="meta-lbl">Roll Number</span>{roll_no}</td>
    </tr>
    <tr>
      <td colspan="2"><span class="meta-lbl">Batch &amp; Course</span>{batch_label}</td>
      <td><span class="meta-lbl">Parent / Guardian</span>{guardian}</td>
    </tr>
  </table>

  <table class="marks-tbl">
    <thead>
      <tr>
        <th style="width:6%;">#</th>
        <th style="width:32%;">Subject</th>
        <th style="width:10%;text-align:right;">Max</th>
        <th style="width:10%;text-align:right;">Pass</th>
        <th style="width:12%;text-align:right;">Obtained</th>
        <th style="width:10%;text-align:right;">%</th>
        <th style="width:10%;text-align:center;">Grade</th>
        <th style="width:10%;text-align:center;">Status</th>
      </tr>
    </thead>
    <tbody>
      {"".join(rows_html)}
    </tbody>
  </table>

  <table class="sum-tbl">
    <tr>
      <td><span class="meta-lbl">Aggregate Score</span><strong>{total_obt} / {total_max}</strong></td>
      <td><span class="meta-lbl">Overall Percentage</span><strong>{pct}%</strong></td>
      <td><span class="meta-lbl">Grade &amp; Rank</span><strong>{grade} &middot; Rank {rank_txt}</strong></td>
      <td><span class="meta-lbl">Final Result</span><span class="badge">{result_txt}</span></td>
    </tr>
  </table>

  <div class="ftr">
    Generated officially by PrathamOne EduOS Coaching Institute Edition &middot; Authoritative Institutional Record
  </div>
</body>
</html>"""

        story = fitz.Story(html=html_doc)
        mediabox = fitz.paper_rect("a4")
        where = mediabox + (36, 36, -36, -36)
        buf = io.BytesIO()
        writer = fitz.DocumentWriter(buf)
        more = 1
        while more:
            dev = writer.begin_page(mediabox)
            more, _ = story.place(where)
            story.draw(dev, None)
            writer.end_page()
        writer.close()
        return buf.getvalue()
