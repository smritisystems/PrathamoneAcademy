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
from typing import Any, Dict, Optional

import fitz  # PyMuPDF
from sqlalchemy import desc, func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload


def sanitize_report_card_filename(student_name: str, exam_name: str) -> str:
    """Build a safe PDF filename for a student examination report card."""
    s_clean = re.sub(r"[^A-Za-z0-9_-]+", "_", (student_name or "Student").strip()).strip("_") or "Student"
    e_clean = re.sub(r"[^A-Za-z0-9_-]+", "_", (exam_name or "Exam").strip()).strip("_") or "Exam"
    return f"ReportCard_{s_clean}_{e_clean}.pdf"


def sanitize_statement_filename(student_name: str) -> str:
    """Build a safe PDF filename for a consolidated student academic & fee statement."""
    s_clean = re.sub(r"[^A-Za-z0-9_-]+", "_", (student_name or "Student").strip()).strip("_") or "Student"
    return f"StudentStatement_{s_clean}.pdf"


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


class StudentStatementPdfService:
    """Renders a consolidated Student Academic, Attendance & Fee Ledger Statement PDF."""

    @classmethod
    def generate_statement_pdf(cls, payload: Dict[str, Any]) -> bytes:
        inst = payload.get("institution") or {}
        student = payload.get("student") or {}
        fees = payload.get("fees") or {}
        att = payload.get("attendance") or {}
        payments = payload.get("payments") or []

        inst_name = html.escape(str(inst.get("name") or "PrathamOne EduOS"))
        student_name = html.escape(str(student.get("full_name") or "Student"))
        adm_no = html.escape(str(student.get("admission_number") or "—"))
        batch = html.escape(str(student.get("batch_label") or "—"))
        guardian = html.escape(str(student.get("guardian_name") or "—"))
        phone = html.escape(str(student.get("phone") or "—"))

        total_billed = fees.get("total_billed", 0)
        total_paid = fees.get("total_paid", 0)
        total_due = fees.get("total_pending", 0)
        att_pct = att.get("percentage", 0)
        present_days = att.get("present_days", 0)
        total_days = att.get("total_days", 0)

        pay_rows = []
        for idx, p in enumerate(payments[:15], start=1):
            bg = "#ffffff" if idx % 2 == 1 else "#f8fafc"
            pay_rows.append(
                f"<tr style='background:{bg};'>"
                f"<td>{idx}</td>"
                f"<td>{html.escape(str(p.get('date') or '—'))}</td>"
                f"<td>{html.escape(str(p.get('method') or '—'))}</td>"
                f"<td>{html.escape(str(p.get('reference') or '—'))}</td>"
                f"<td style='text-align:right;font-weight:700;'>INR {float(p.get('amount') or 0):,.2f}</td>"
                f"</tr>"
            )
        if not pay_rows:
            pay_rows.append(
                "<tr><td colspan='5' style='text-align:center;color:#64748b;padding:14px;'>"
                "No recorded fee payments yet.</td></tr>"
            )

        html_doc = f"""<!DOCTYPE html>
<html>
<head>
<style>
  @page {{ size: A4 portrait; margin: 16mm 14mm; }}
  body {{ font-family: Helvetica, Arial, sans-serif; color: #1e293b; font-size: 9.5pt; line-height: 1.4; }}
  .hdr {{ background: #1a1a50; color: #ffffff; padding: 14px 16px; border-radius: 8px; border-bottom: 4px solid #eb8b3a; }}
  .hdr h1 {{ margin: 0; font-size: 16pt; }}
  .hdr p {{ margin: 3px 0 0; font-size: 8.5pt; color: #cbd5e1; }}
  h2 {{ font-size: 11.5pt; color: #1a1a50; border-bottom: 1.5px solid #cbd5e1; padding-bottom: 5px; margin: 14px 0 8px; text-transform: uppercase; }}
  table {{ width: 100%; border-collapse: collapse; margin-bottom: 12px; }}
  .meta td, .kpi td {{ border: 1px solid #cbd5e1; padding: 7px 10px; background: #f8fafc; }}
  .lbl {{ color: #64748b; font-size: 8pt; text-transform: uppercase; font-weight: 700; display: block; }}
  .tx th {{ background: #1a1a50; color: #fff; padding: 7px 8px; text-align: left; font-size: 8.5pt; }}
  .tx td {{ border: 1px solid #cbd5e1; padding: 6px 8px; }}
  .ftr {{ margin-top: 20px; border-top: 1px solid #cbd5e1; padding-top: 8px; font-size: 8pt; color: #64748b; }}
</style>
</head>
<body>
  <div class="hdr">
    <h1>{inst_name}</h1>
    <p>Official Student Academic, Attendance &amp; Fee Statement</p>
  </div>
  <h2>Student Overview</h2>
  <table class="meta">
    <tr>
      <td><span class="lbl">Student</span><strong>{student_name}</strong></td>
      <td><span class="lbl">Admission ID</span>{adm_no}</td>
      <td><span class="lbl">Phone</span>{phone}</td>
    </tr>
    <tr>
      <td colspan="2"><span class="lbl">Batch / Standard</span>{batch}</td>
      <td><span class="lbl">Guardian</span>{guardian}</td>
    </tr>
  </table>
  <h2>Fee &amp; Attendance Summary</h2>
  <table class="kpi">
    <tr>
      <td><span class="lbl">Total Billed</span><strong>INR {float(total_billed):,.2f}</strong></td>
      <td><span class="lbl">Total Paid</span><strong style="color:#166534;">INR {float(total_paid):,.2f}</strong></td>
      <td><span class="lbl">Pending Dues</span><strong style="color:#991b1b;">INR {float(total_due):,.2f}</strong></td>
      <td><span class="lbl">Attendance</span><strong>{att_pct}% ({present_days}/{total_days})</strong></td>
    </tr>
  </table>
  <h2>Recent Fee Payments</h2>
  <table class="tx">
    <thead>
      <tr><th>#</th><th>Date</th><th>Mode</th><th>Reference</th><th style="text-align:right;">Amount</th></tr>
    </thead>
    <tbody>{"".join(pay_rows)}</tbody>
  </table>
  <div class="ftr">Generated officially by PrathamOne EduOS Coaching Institute Edition</div>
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


async def build_student_statement_payload(
    db: AsyncSession,
    student_id: int,
    institution_id: Optional[int] = None,
) -> Optional[Dict[str, Any]]:
    """Assemble consolidated academic, attendance, and fee statement data for PDF generation."""
    from app.models.division import Division
    from app.models.enrollment import StudentEnrollment
    from app.models.fee import FeeInvoice
    from app.models.institution import Institution
    from app.models.payment import Payment, Refund
    from app.models.standard import Standard
    from app.models.student import Student
    from app.models.attendance import Attendance

    stu_res = await db.execute(
        select(Student)
        .options(selectinload(Student.guardians))
        .where(Student.id == student_id)
    )
    student = stu_res.scalar_one_or_none()
    if not student:
        return None
    if institution_id is not None and student.institution_id != institution_id:
        return None

    inst = (
        await db.execute(select(Institution).where(Institution.id == student.institution_id))
    ).scalar_one_or_none()

    enr_res = await db.execute(
        select(StudentEnrollment, Standard, Division)
        .join(Standard, StudentEnrollment.standard_id == Standard.id)
        .outerjoin(Division, StudentEnrollment.division_id == Division.id)
        .where(StudentEnrollment.student_id == student_id)
        .order_by(desc(StudentEnrollment.id))
        .limit(1)
    )
    enr_row = enr_res.first()
    if enr_row:
        _, std, div = enr_row
        batch_label = " · ".join(p for p in (std.name, div.name if div else None) if p) or "—"
    else:
        batch_label = "—"

    primary_guardian = None
    for g in student.guardians or []:
        if getattr(g, "is_primary", False):
            primary_guardian = g
            break
    if primary_guardian is None and student.guardians:
        primary_guardian = student.guardians[0]
    guardian_name = (
        f"{primary_guardian.first_name} {primary_guardian.last_name}".strip()
        if primary_guardian
        else "—"
    )
    guardian_phone = primary_guardian.phone if primary_guardian else None

    att_stats = (
        await db.execute(
            select(
                func.count(Attendance.id).label("total"),
                func.count(func.nullif(Attendance.status != "present", True)).label("present"),
            ).where(Attendance.student_id == student_id)
        )
    ).one()
    att_total = int(att_stats.total or 0)
    att_present = int(att_stats.present or 0)
    att_pct = round((att_present / att_total) * 100, 1) if att_total > 0 else 100.0

    invoices = (
        await db.execute(
            select(FeeInvoice).where(
                FeeInvoice.student_id == student_id,
                FeeInvoice.status != "cancelled",
            )
        )
    ).scalars().all()
    payments = (
        await db.execute(
            select(Payment)
            .options(selectinload(Payment.receipt))
            .where(Payment.student_id == student_id)
            .order_by(desc(Payment.payment_date), desc(Payment.id))
        )
    ).scalars().all()
    refunds_completed = float(
        (
            await db.execute(
                select(func.coalesce(func.sum(Refund.amount), 0)).where(
                    Refund.student_id == student_id,
                    Refund.status == "completed",
                )
            )
        ).scalar()
        or 0.0
    )

    total_billed = sum(float(inv.net_amount or 0) for inv in invoices)
    gross_paid = sum(float(p.amount or 0) for p in payments if p.status in ("completed", "posted"))
    total_paid = max(0.0, gross_paid - refunds_completed)
    total_due = sum(
        float(inv.outstanding_amount or 0) for inv in invoices if inv.status != "written_off"
    )

    return {
        "institution_id": student.institution_id,
        "institution": {
            "name": inst.name if inst else "PrathamOne EduOS",
        },
        "student": {
            "id": student.id,
            "full_name": f"{student.first_name} {student.last_name}".strip(),
            "admission_number": student.admission_number or "—",
            "batch_label": batch_label,
            "guardian_name": guardian_name,
            "phone": student.phone or guardian_phone or "—",
        },
        "fees": {
            "total_billed": total_billed,
            "total_paid": total_paid,
            "total_pending": total_due,
        },
        "attendance": {
            "percentage": att_pct,
            "present_days": att_present,
            "total_days": att_total,
        },
        "payments": [
            {
                "date": str(p.payment_date),
                "method": str(p.payment_method or "—").upper(),
                "reference": (
                    p.receipt.receipt_number
                    if p.receipt
                    else (p.transaction_reference or f"PMT-{p.id}")
                ),
                "amount": float(p.amount or 0),
            }
            for p in payments[:15]
        ],
    }
