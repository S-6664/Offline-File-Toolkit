import tempfile
import unittest
from pathlib import Path

import pymupdf as fitz
from PIL import Image, ImageChops
from pypdf import PdfReader, PdfWriter
from pptx import Presentation

from app.engines import pdf_engine


class PdfToolsTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.output = self.root / "output"
        self.output.mkdir()
        self.pdf = self.root / "sample.pdf"
        with fitz.open() as document:
            for index in range(2):
                page = document.new_page(width=300, height=400)
                page.insert_text((30, 50), f"Toolkit test page {index + 1}")
            document.save(self.pdf)
        self.image = self.root / "sample.png"
        Image.new("RGB", (120, 80), "navy").save(self.image)

    def tearDown(self):
        self.temp.cleanup()

    def test_images_to_pdf_and_pdf_to_jpg_png(self):
        generated = pdf_engine.image_to_pdf([self.image], self.output / "images.pdf")
        self.assertEqual(len(PdfReader(generated).pages), 1)
        jpgs = pdf_engine.pdf_to_images(generated, self.output / "jpg", "jpg", dpi=72)
        pngs = pdf_engine.pdf_to_images(generated, self.output / "png", "png", dpi=72)
        self.assertEqual(len(jpgs), 1)
        self.assertEqual(len(pngs), 1)
        repeated_jpgs = pdf_engine.pdf_to_images(generated, self.output / "jpg", "jpg", dpi=72)
        self.assertEqual(repeated_jpgs[0].name, "images_page_1_1.jpg")
        with Image.open(jpgs[0]) as rendered:
            self.assertEqual(rendered.format, "JPEG")

    def test_jpeg_to_pdf_preserves_input_pixels(self):
        source = self.root / "photo.jpg"
        Image.new("RGB", (240, 160), (35, 115, 210)).save(source, quality=95)
        output = pdf_engine.image_to_pdf([source], self.output / "photo.pdf")
        with Image.open(source) as original, fitz.open(output) as document:
            rendered = document[0].get_pixmap(matrix=fitz.Matrix(150 / 72, 150 / 72), alpha=False)
            self.assertEqual(rendered.width, original.width)
            self.assertEqual(rendered.height, original.height)
            converted = Image.frombytes("RGB", (rendered.width, rendered.height), rendered.samples)
            difference = ImageChops.difference(original.convert("RGB"), converted)
            self.assertLessEqual(max(difference.getextrema()[channel][1] for channel in range(3)), 2)

    def test_merge_split_rotate_compress_and_image_powerpoint(self):
        merged = pdf_engine.merge_pdfs([self.pdf, self.pdf], self.output / "merged.pdf")
        self.assertEqual(len(PdfReader(merged).pages), 4)
        pages = pdf_engine.split_pdf(self.pdf, self.output / "split")
        self.assertEqual(len(pages), 2)
        repeated_pages = pdf_engine.split_pdf(self.pdf, self.output / "split")
        self.assertEqual(repeated_pages[0].name, "sample_page_1_1.pdf")
        rotated = pdf_engine.rotate_pdf(self.pdf, self.output / "rotated.pdf", 90)
        self.assertEqual(PdfReader(rotated).pages[0].get("/Rotate"), 90)
        compressed = pdf_engine.compress_pdf(self.pdf, self.output / "compressed.pdf")
        self.assertEqual(len(PdfReader(compressed).pages), 2)
        slides = pdf_engine.pdf_to_powerpoint(self.pdf, self.output / "pages.pptx", dpi=72)
        self.assertEqual(len(Presentation(slides).slides), 2)
        self.assertTrue(all(Presentation(slides).slides[i].shapes[0].shape_type == 13 for i in range(2)))

    def test_text_formats_and_editable_exports(self):
        text = pdf_engine.pdf_to_text(self.pdf, self.output / "text.txt")
        self.assertIn("Toolkit test page 1", text.read_text(encoding="utf-8"))
        html = pdf_engine.pdf_to_html(self.pdf, self.output / "text.html")
        self.assertIn("<section>", html.read_text(encoding="utf-8"))
        word = pdf_engine.pdf_to_word(self.pdf, self.output / "editable.docx")
        from docx import Document
        self.assertIn("Toolkit test page 1", "\n".join(p.text for p in Document(word).paragraphs))
        excel = pdf_engine.pdf_to_excel(self.pdf, self.output / "tables.xlsx")
        from openpyxl import load_workbook
        workbook = load_workbook(excel, read_only=True)
        self.assertEqual(len(workbook.sheetnames), 2)
        first_row = next(workbook.worksheets[0].iter_rows(values_only=True))
        self.assertIn("Toolkit test page 1", first_row[0])
        workbook.close()
        powerpoint = pdf_engine.pdf_to_editable_powerpoint(self.pdf, self.output / "editable.pptx")
        presentation = Presentation(powerpoint)
        self.assertEqual(len(presentation.slides), 2)
        self.assertTrue(any(shape.has_text_frame for shape in presentation.slides[0].shapes))

    def test_password_protected_pdf_rejects_missing_password(self):
        reader = PdfReader(self.pdf)
        writer = PdfWriter()
        for page in reader.pages:
            writer.add_page(page)
        writer.encrypt("correct horse")
        protected = self.root / "protected.pdf"
        with protected.open("wb") as stream:
            writer.write(stream)
        with self.assertRaisesRegex(ValueError, "password-protected"):
            pdf_engine.pdf_to_images(protected, self.output, "png")
        self.assertEqual(len(pdf_engine.pdf_to_images(protected, self.output, "png", password="correct horse")), 2)

    def test_existing_outputs_and_originals_are_preserved(self):
        existing = self.output / "already.pdf"
        existing.write_bytes(b"keep this")
        created = pdf_engine.compress_pdf(self.pdf, existing)
        self.assertEqual(existing.read_bytes(), b"keep this")
        self.assertEqual(created.name, "already_1.pdf")
        rotated = pdf_engine.rotate_pdf(self.pdf, self.pdf, 90)
        self.assertEqual(rotated.name, "sample_1.pdf")
        self.assertEqual(len(PdfReader(self.pdf).pages), 2)

    def test_pdf_compression_preserves_rendered_page_pixels(self):
        compressed = pdf_engine.compress_pdf(self.pdf, self.output / "lossless.pdf")
        with fitz.open(self.pdf) as original, fitz.open(compressed) as optimized:
            self.assertEqual(original.page_count, optimized.page_count)
            for original_page, optimized_page in zip(original, optimized):
                original_pixmap = original_page.get_pixmap(alpha=False)
                optimized_pixmap = optimized_page.get_pixmap(alpha=False)
                self.assertEqual(original_pixmap.samples, optimized_pixmap.samples)


if __name__ == "__main__":
    unittest.main()
