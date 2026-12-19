"""
app/routes/pdf.py
Generate a PDF report for a saved ReviewSession using ReportLab.
GET /api/report/<session_id>/pdf
"""
import io
import logging
from datetime import datetime, timezone

from flask import Blueprint, send_file, jsonify
from flask_login import login_required, current_user

from extensions import db
from app.models import ReviewSession

pdf_bp = Blueprint("pdf", __name__, url_prefix="/api/report")
logger = logging.getLogger(__name__)


def _build_pdf(session: ReviewSession, username: str) -> bytes:
    """Build a PDF and return bytes."""
    try:
        from reportlab.lib.pagesizes import A4
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib.units import cm
        from reportlab.lib import colors
        from reportlab.platypus import (
            SimpleDocTemplate, Paragraph, Spacer,
            Table, TableStyle, HRFlowable
        )
        from reportlab.lib.enums import TA_LEFT, TA_CENTER
    except ImportError:
        raise RuntimeError("reportlab is not installed. Run: pip install reportlab")

    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf, pagesize=A4,
        leftMargin=2 * cm, rightMargin=2 * cm,
        topMargin=2 * cm, bottomMargin=2 * cm
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        'Title2', parent=styles['Title'],
        fontSize=20, spaceAfter=6, textColor=colors.HexColor('#4f46e5')
    )
    h2_style = ParagraphStyle(
        'H2', parent=styles['Heading2'],
        fontSize=13, spaceAfter=4, textColor=colors.HexColor('#1e293b')
    )
    body_style = ParagraphStyle(
        'Body2', parent=styles['Normal'],
        fontSize=10, spaceAfter=4, leading=14
    )
    code_style = ParagraphStyle(
        'Code', parent=styles['Code'],
        fontSize=8, leading=11, leftIndent=10,
        backColor=colors.HexColor('#f1f5f9')
    )
    meta_style = ParagraphStyle(
        'Meta', parent=styles['Normal'],
        fontSize=9, textColor=colors.HexColor('#64748b')
    )

    result = session.get_result()
    feature = session.feature_type.replace('_', ' ').title()
    story = []

    # Header
    story.append(Paragraph("AI CodeReview Pro", title_style))
    story.append(Paragraph(f"{feature} Report", h2_style))
    story.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor('#e2e8f0')))
    story.append(Spacer(1, 0.3 * cm))

    meta_rows = [
        ("Language", session.language),
        ("Feature", feature),
        ("Generated", datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")),
        ("Author", username),
        ("Review ID", str(session.id)),
    ]
    for label, value in meta_rows:
        story.append(Paragraph(f"<b>{label}:</b> {value}", meta_style))
    story.append(Spacer(1, 0.4 * cm))

    # Summary
    summary = result.get("summary") or result.get("description") or ""
    if summary:
        story.append(Paragraph("Summary", h2_style))
        story.append(Paragraph(str(summary), body_style))
        story.append(Spacer(1, 0.3 * cm))

    # Scores table
    score_fields = [
        ("Quality Score", result.get("quality_score")),
        ("Readability", result.get("readability")),
        ("Maintainability", result.get("maintainability")),
        ("Complexity", result.get("complexity")),
        ("Reliability", result.get("reliability")),
        ("Security Score", result.get("security_score")),
        ("Originality", result.get("originality_score")),
        ("Performance Before", result.get("performance_score_before")),
        ("Performance After", result.get("performance_score_after")),
        ("Skill Score", result.get("skill_score")),
        ("Test Coverage Est.", result.get("coverage_estimate")),
    ]
    score_rows = [(k, f"{v}/100") for k, v in score_fields if v is not None]
    if score_rows:
        story.append(Paragraph("Scores", h2_style))
        table_data = [["Metric", "Score"]] + score_rows
        t = Table(table_data, colWidths=[9 * cm, 5 * cm])
        t.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#4f46e5')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1),
             [colors.HexColor('#f8fafc'), colors.HexColor('#f1f5f9')]),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#e2e8f0')),
            ('PADDING', (0, 0), (-1, -1), 5),
        ]))
        story.append(t)
        story.append(Spacer(1, 0.4 * cm))

    # Issues / vulnerabilities / errors
    for key, label in [("issues", "Issues Found"), ("vulnerabilities", "Security Vulnerabilities"),
                       ("errors", "Errors Detected")]:
        items = result.get(key)
        if items and isinstance(items, list):
            story.append(Paragraph(label, h2_style))
            for item in items[:20]:
                desc = item.get("description", "")
                sev = item.get("severity", "")
                line = item.get("line")
                fix = item.get("fix", "") or item.get("fixed_code_snippet", "")
                line_str = f" (line {line})" if line else ""
                story.append(Paragraph(
                    f"<b>[{sev.upper()}]{line_str}</b> {desc}", body_style
                ))
                if fix:
                    story.append(Paragraph(f"Fix: {fix}", body_style))
                story.append(Spacer(1, 0.15 * cm))
            story.append(Spacer(1, 0.3 * cm))

    # List fields
    for key, label in [
        ("suggestions", "Suggestions"), ("best_practices", "Best Practices"),
        ("recommendations", "Recommendations"), ("improvements", "Improvements"),
        ("strengths", "Strengths"), ("weaknesses", "Weaknesses"),
        ("debug_steps", "Debug Steps"), ("hotspots", "Performance Hotspots"),
        ("notes", "Conversion Notes"), ("warnings", "Warnings"),
    ]:
        items = result.get(key)
        if items and isinstance(items, list):
            story.append(Paragraph(label, h2_style))
            for item in items[:10]:
                story.append(Paragraph(f"• {item}", body_style))
            story.append(Spacer(1, 0.3 * cm))

    # Code fields
    for key, label in [
        ("corrected_code", "Corrected Code"),
        ("optimized_code", "Optimized Code"),
        ("converted_code", "Converted Code"),
        ("documented_code", "Documented Code"),
        ("full_test_file", "Test File"),
    ]:
        code = result.get(key, "")
        if code and str(code).strip():
            story.append(Paragraph(label, h2_style))
            # Limit code to 100 lines in PDF
            lines = str(code).split("\n")[:100]
            for line in lines:
                safe = line.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
                story.append(Paragraph(safe or " ", code_style))
            if len(str(code).split("\n")) > 100:
                story.append(Paragraph("… (truncated to 100 lines)", meta_style))
            story.append(Spacer(1, 0.3 * cm))

    # Complexity table
    funcs = result.get("functions")
    if funcs and isinstance(funcs, list):
        story.append(Paragraph("Function Complexity", h2_style))
        rows = [["Function", "Time", "Space", "Bottleneck"]]
        for f in funcs[:15]:
            rows.append([
                f.get("name", "?"),
                f.get("time_complexity", ""),
                f.get("space_complexity", ""),
                "Yes" if f.get("bottleneck") else "No",
            ])
        t = Table(rows, colWidths=[7 * cm, 3 * cm, 3 * cm, 3 * cm])
        t.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#0f172a')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('FONTSIZE', (0, 0), (-1, -1), 9),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#e2e8f0')),
            ('PADDING', (0, 0), (-1, -1), 4),
        ]))
        story.append(t)
        story.append(Spacer(1, 0.3 * cm))

    # Code snippet from DB
    snippet = session.code_snippet or ""
    if snippet.strip():
        story.append(Paragraph("Original Code Snippet", h2_style))
        for line in snippet.split("\n"):
            safe = line.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            story.append(Paragraph(safe or " ", code_style))
        story.append(Spacer(1, 0.3 * cm))

    # Footer
    story.append(HRFlowable(width="100%", thickness=0.5, color=colors.HexColor('#e2e8f0')))
    story.append(Paragraph(
        f"Generated by AI CodeReview Pro on {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}",
        meta_style
    ))

    doc.build(story)
    return buf.getvalue()


@pdf_bp.get("/<int:session_id>/pdf")
@login_required
def download_pdf(session_id: int):
    s = db.session.get(ReviewSession, session_id)
    if not s or s.user_id != current_user.id:
        return jsonify({"success": False, "error": "Not found."}), 404

    try:
        pdf_bytes = _build_pdf(s, current_user.username)
    except RuntimeError as e:
        return jsonify({"success": False, "error": str(e)}), 503
    except Exception:
        logger.exception("PDF generation failed for session %d", session_id)
        return jsonify({"success": False, "error": "PDF generation failed. Check server logs."}), 500

    buf = io.BytesIO(pdf_bytes)
    buf.seek(0)
    filename = f"review_{session_id}_{s.feature_type}.pdf"
    return send_file(buf, mimetype="application/pdf",
                     as_attachment=True, download_name=filename)
