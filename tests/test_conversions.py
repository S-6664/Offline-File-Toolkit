import tempfile
import unittest
from pathlib import Path

from docx import Document
from openpyxl import Workbook, load_workbook
from pptx import Presentation
from pptx.util import Inches
from pypdf import PdfReader

from app.engines import excel_engine, powerpoint_engine, word_engine


class OfficeConversionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.docx = self.root / "sample.docx"
        document = Document()
        document.add_heading("Local conversion", level=1)
        document.add_paragraph("No cloud is involved.")
        table = document.add_table(rows=2, cols=2)
        table.cell(0, 0).text = "Item"
        table.cell(0, 1).text = "Count"
        table.cell(1, 0).text = "Local"
        table.cell(1, 1).text = "1"
        document.save(self.docx)
        self.xlsx = self.root / "sample.xlsx"
        workbook = Workbook()
        workbook.active.append(["Name", "Value"])
        workbook.active.append(["Local", 42])
        workbook.save(self.xlsx)
        self.pptx = self.root / "sample.pptx"
        presentation = Presentation()
        slide = presentation.slides.add_slide(presentation.slide_layouts[6])
        slide.shapes.add_textbox(Inches(1), Inches(1), Inches(5), Inches(1)).text = "Slide title"
        presentation.save(self.pptx)

    def tearDown(self):
        self.temp.cleanup()

    def test_word_and_excel_exports(self):
        word_pdf = word_engine.word_to_pdf(self.docx, self.root / "word.pdf")
        self.assertEqual(len(PdfReader(word_pdf).pages), 1)
        excel_pdf = excel_engine.excel_to_pdf(self.xlsx, self.root / "excel.pdf")
        self.assertGreaterEqual(len(PdfReader(excel_pdf).pages), 1)
        csv_path = excel_engine.excel_to_csv(self.xlsx, self.root / "sheet.csv")
        self.assertIn("Name,Value", csv_path.read_text(encoding="utf-8-sig"))

    def test_powerpoint_exports(self):
        pdf = powerpoint_engine.powerpoint_to_pdf(self.pptx, self.root / "slides.pdf")
        self.assertEqual(len(PdfReader(pdf).pages), 1)
        images = powerpoint_engine.powerpoint_to_images(self.pptx, self.root / "slide-images")
        self.assertEqual(len(images), 1)
        self.assertTrue(images[0].exists())


if __name__ == "__main__":
    unittest.main()
