from __future__ import annotations

import csv
from pathlib import Path

from openpyxl import load_workbook
from reportlab.lib import colors
from reportlab.lib.pagesizes import landscape, letter
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from app.engines.output_manager import atomic_output, unique_path
from app.file_manager import validate_inputs


def excel_to_csv(source: str | Path, destination: str | Path) -> Path:
    path = validate_inputs([source], {".xlsx", ".xlsm"})[0]
    workbook = load_workbook(path, read_only=True, data_only=True)
    try:
        sheet = workbook.active
        target = unique_path(destination, sources=[path])
        with atomic_output(target) as temporary:
            with temporary.open("w", encoding="utf-8-sig", newline="") as stream:
                writer = csv.writer(stream)
                for row in sheet.iter_rows(values_only=True):
                    writer.writerow(["" if value is None else value for value in row])
    finally:
        workbook.close()
    return target


def excel_to_pdf(source: str | Path, destination: str | Path) -> Path:
    path = validate_inputs([source], {".xlsx", ".xlsm"})[0]
    workbook = load_workbook(path, read_only=True, data_only=True)
    styles = getSampleStyleSheet()
    story = []
    try:
        for sheet in workbook.worksheets:
            story.extend([Paragraph(sheet.title, styles["Heading2"]), Spacer(1, 6)])
            rows = []
            for row in sheet.iter_rows(values_only=True):
                values = ["" if value is None else str(value) for value in row]
                while values and not values[-1]:
                    values.pop()
                if values:
                    rows.append([Paragraph(value.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"), styles["BodyText"]) for value in values])
            if rows:
                rendered = Table(rows, repeatRows=1, hAlign="LEFT")
                rendered.setStyle(TableStyle([
                    ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#aab4c4")),
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#eaf0fa")),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("FONTSIZE", (0, 0), (-1, -1), 7),
                    ("LEFTPADDING", (0, 0), (-1, -1), 3),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 3),
                ]))
                story.extend([rendered, Spacer(1, 12)])
        if not story:
            story.append(Paragraph("This workbook is empty.", styles["BodyText"]))
    finally:
        workbook.close()
    target = unique_path(destination, sources=[path])
    with atomic_output(target) as temporary:
        SimpleDocTemplate(
            str(temporary), pagesize=landscape(letter), leftMargin=0.35 * inch,
            rightMargin=0.35 * inch, topMargin=0.35 * inch, bottomMargin=0.35 * inch,
        ).build(story)
    return target.resolve()
