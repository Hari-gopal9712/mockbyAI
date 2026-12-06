from collections import defaultdict
from io import BytesIO
from typing import Dict, List

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from sqlalchemy.orm import Session

from app.models.entities import Interview, Report, User


def generate_or_update_report(db: Session, interview: Interview) -> Report:
    """Compute overall, category, and topic scores and persist a Report row."""
    evaluated_pairs = []
    for q in interview.questions:
        if q.answer and q.answer.evaluation:
            evaluated_pairs.append((q, q.answer.evaluation))

    if evaluated_pairs:
        avg_ten = sum(ev.score for _, ev in evaluated_pairs) / len(evaluated_pairs)
        overall_score = round(avg_ten * 10.0, 2)

        category_totals: Dict[str, List[float]] = defaultdict(list)
        topic_totals: Dict[str, List[float]] = defaultdict(list)
        all_missing: List[str] = []

        for q, ev in evaluated_pairs:
            for cat, val in (ev.rubric_scores or {}).items():
                category_totals[cat].append(float(val) * 10.0)
            topic_totals[q.topic].append(float(ev.score) * 10.0)
            all_missing.extend(ev.missing_concepts or [])

        category_scores = {
            cat: round(sum(vals) / len(vals), 2) for cat, vals in category_totals.items()
        }
        topic_scores = {
            topic: round(sum(vals) / len(vals), 2) for topic, vals in topic_totals.items()
        }

        weak_topics = [t for t, sc in sorted(topic_scores.items(), key=lambda x: x[1]) if sc < 70.0]
        strong_topics = [t for t, sc in sorted(topic_scores.items(), key=lambda x: -x[1]) if sc >= 70.0]

        summary_parts = [
            f"Completed {len(evaluated_pairs)} evaluated question(s) for {interview.role} "
            f"({interview.difficulty} {interview.interview_type}).",
            f"Practice estimate score: {overall_score:.1f}/100.",
        ]
        if strong_topics:
            summary_parts.append(f"Strongest areas: {', '.join(strong_topics[:3])}.")
        if weak_topics:
            summary_parts.append(f"Needs targeted practice in: {', '.join(weak_topics[:3])}.")
        summary = " ".join(summary_parts)

        recommendations: List[str] = []
        for topic in weak_topics[:3]:
            recommendations.append(
                f"Review core principles and practice 3 structured answers on {topic}."
            )
        for item in all_missing[:3]:
            if item not in recommendations:
                recommendations.append(item)
        if not recommendations:
            recommendations.append(
                "Continue practicing harder follow-up questions and edge-case explanations."
            )
    else:
        overall_score = 0.0
        category_scores = {}
        topic_scores = {}
        summary = (
            f"Session ended for {interview.role} without evaluated answers. "
            "Submit and evaluate at least one answer to generate detailed rubric metrics."
        )
        recommendations = [
            "Start a new session and answer at least 2–3 questions to unlock topic analytics."
        ]

    report = db.query(Report).filter(Report.interview_id == interview.interview_id).first()
    if report is None:
        report = Report(
            interview_id=interview.interview_id,
            overall_score=overall_score,
            category_scores=category_scores,
            topic_scores=topic_scores,
            summary=summary,
            recommendations=recommendations,
        )
        db.add(report)
    else:
        report.overall_score = overall_score
        report.category_scores = category_scores
        report.topic_scores = topic_scores
        report.summary = summary
        report.recommendations = recommendations

    db.commit()
    db.refresh(report)
    return report


def build_report_pdf(user: User, interview: Interview, report: Report) -> bytes:
    """Render a downloadable PDF interview report using ReportLab."""
    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=letter,
        leftMargin=0.65 * inch,
        rightMargin=0.65 * inch,
        topMargin=0.65 * inch,
        bottomMargin=0.65 * inch,
    )
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "ReportTitle",
        parent=styles["Heading1"],
        fontSize=18,
        textColor=colors.HexColor("#0f172a"),
        spaceAfter=6,
    )
    h2_style = ParagraphStyle(
        "SectionHeader",
        parent=styles["Heading2"],
        fontSize=13,
        textColor=colors.HexColor("#312e81"),
        spaceBefore=12,
        spaceAfter=6,
    )
    body_style = ParagraphStyle(
        "Body",
        parent=styles["Normal"],
        fontSize=10,
        leading=14,
        textColor=colors.HexColor("#1e293b"),
    )
    disclaimer_style = ParagraphStyle(
        "Disclaimer",
        parent=styles["Normal"],
        fontSize=8.5,
        leading=12,
        textColor=colors.HexColor("#475569"),
    )

    elements = [
        Paragraph("InterviewPro AI — Practice Assessment Report", title_style),
        Paragraph(
            f"Candidate: <b>{user.name}</b> ({user.email})<br/>"
            f"Role: <b>{interview.role}</b> | Level: {interview.experience_level} | "
            f"Type: {interview.interview_type} | Difficulty: {interview.difficulty}<br/>"
            f"Overall Practice Score: <b>{report.overall_score:.1f} / 100</b>",
            body_style,
        ),
        Spacer(1, 8),
        Paragraph(
            "<i>Disclaimer: AI-generated scores and feedback are practice estimates based on a "
            "configured rubric and are not formal hiring assessments.</i>",
            disclaimer_style,
        ),
        Paragraph("Executive Summary", h2_style),
        Paragraph(report.summary, body_style),
    ]

    if report.category_scores:
        elements.append(Paragraph("Rubric Breakdown (out of 100)", h2_style))
        rows = [["Category", "Score"]]
        for cat, val in report.category_scores.items():
            rows.append([cat.replace("_", " ").title(), f"{val:.1f}%"])
        tbl = Table(rows, colWidths=[3.8 * inch, 1.5 * inch])
        tbl.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0f172a")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
                    ("PADDING", (0, 0), (-1, -1), 6),
                ]
            )
        )
        elements.append(tbl)

    if report.recommendations:
        elements.append(Paragraph("Personalized Improvement Plan", h2_style))
        for rec in report.recommendations:
            elements.append(Paragraph(f"• {rec}", body_style))

    elements.append(Paragraph("Question-by-Question Feedback", h2_style))
    for q in interview.questions:
        elements.append(
            Paragraph(
                f"<b>Q{q.sequence_no} [{q.topic} • {q.difficulty}]:</b> {q.question_text}",
                body_style,
            )
        )
        if q.answer:
            ans_preview = (q.answer.answer_text or "")[:600]
            elements.append(Paragraph(f"<i>Your Answer:</i> {ans_preview}", body_style))
            if q.answer.evaluation:
                ev = q.answer.evaluation
                elements.append(
                    Paragraph(
                        f"<b>Score:</b> {ev.score:.1f}/10 — {ev.feedback}<br/>"
                        f"<b>Suggested Answer:</b> {ev.ideal_answer}",
                        body_style,
                    )
                )
        elements.append(Spacer(1, 8))

    doc.build(elements)
    return buffer.getvalue()
