from __future__ import annotations

from pathlib import Path

from docx import Document
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from app.engines.output_manager import atomic_output, unique_path
from app.file_manager import validate_inputs


def word_to_pdf(source: str | Path, destination: str | Path) -> Path:
    path = validate_inputs([source], {".docx"})[0]
    document = Document(path)
    styles = getSampleStyleSheet()
    story = []
    for paragraph in document.paragraphs:
        text = paragraph.text.strip()
        if text:
            style = styles["Heading2"] if paragraph.style.name.startswith("Heading") else styles["BodyText"]
            story.extend([Paragraph(text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"), style), Spacer(1, 5)])
    for table in document.tables:
        data = [[cell.text for cell in row.cells] for row in table.rows]
        if data:
            rendered = Table(data, repeatRows=1)
            rendered.setStyle(TableStyle([
                ("GRID", (0, 0), (-1, -1), 0.4, colors.grey),
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#eaf0fa")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ]))
            story.extend([rendered, Spacer(1, 10)])
    if not story:
        story.append(Paragraph("This document is empty.", styles["BodyText"]))
    target = unique_path(destination, sources=[path])
    with atomic_output(target) as temporary:
        SimpleDocTemplate(str(temporary), pagesize=letter).build(story)
    return target.resolve()
