"""
Export utilities: generate downloadable PDF and DOCX files
for chat history and summaries.
"""

import io
from datetime import datetime
from typing import List, Dict, Any


# ── PDF export (ReportLab) ─────────────────────────────────────────────────────

def export_text_to_pdf(title: str, content: str) -> bytes:
    """Render plain text content as a downloadable PDF."""
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import cm
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
    from reportlab.lib import colors

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=2 * cm,
        rightMargin=2 * cm,
        topMargin=2 * cm,
        bottomMargin=2 * cm,
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "CustomTitle",
        parent=styles["Title"],
        fontSize=18,
        textColor=colors.HexColor("#7C3AED"),
        spaceAfter=20,
    )
    body_style = ParagraphStyle(
        "CustomBody",
        parent=styles["Normal"],
        fontSize=11,
        leading=16,
        spaceAfter=8,
    )
    meta_style = ParagraphStyle(
        "Meta",
        parent=styles["Normal"],
        fontSize=9,
        textColor=colors.grey,
        spaceAfter=20,
    )

    story = []
    story.append(Paragraph(title, title_style))
    story.append(Paragraph(f"Generated on {datetime.now().strftime('%Y-%m-%d %H:%M')}", meta_style))
    story.append(Spacer(1, 0.5 * cm))

    # Split content into paragraphs
    for para in content.split("\n"):
        para = para.strip()
        if not para:
            story.append(Spacer(1, 0.3 * cm))
        else:
            # Escape HTML entities for ReportLab
            safe = para.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            story.append(Paragraph(safe, body_style))

    doc.build(story)
    buffer.seek(0)
    return buffer.read()


def export_chat_to_pdf(chat_messages: List[Dict[str, Any]]) -> bytes:
    """Export full chat history as a formatted PDF."""
    lines = []
    for msg in chat_messages:
        role = "You" if msg["role"] == "user" else "AI Assistant"
        ts = ""
        if hasattr(msg.get("created_at", None), "strftime"):
            ts = msg["created_at"].strftime(" (%H:%M)")
        lines.append(f"{role}{ts}:")
        lines.append(msg["content"])
        if msg.get("confidence"):
            lines.append(f"[Confidence: {msg['confidence']*100:.0f}%]")
        lines.append("")  # blank line between messages

    content = "\n".join(lines)
    return export_text_to_pdf("Chat History", content)


# ── DOCX export (python-docx) ─────────────────────────────────────────────────

def export_text_to_docx(title: str, content: str) -> bytes:
    """Render plain text content as a downloadable DOCX."""
    from docx import Document
    from docx.shared import Pt, RGBColor
    from docx.enum.text import WD_ALIGN_PARAGRAPH

    doc = Document()

    # Title
    heading = doc.add_heading(title, 0)
    heading.alignment = WD_ALIGN_PARAGRAPH.CENTER
    for run in heading.runs:
        run.font.color.rgb = RGBColor(0x7C, 0x3A, 0xED)

    doc.add_paragraph(f"Generated on {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    doc.add_paragraph("")

    for line in content.split("\n"):
        doc.add_paragraph(line)

    buffer = io.BytesIO()
    doc.save(buffer)
    buffer.seek(0)
    return buffer.read()
