from __future__ import annotations

from io import BytesIO
from pathlib import Path

import pymupdf as fitz
from PIL import Image, ImageOps
from pypdf import PdfReader, PdfWriter

from app.engines.output_manager import atomic_output, unique_path
from app.file_manager import validate_inputs
from app.settings import IMAGE_EXTENSIONS, PDF_EXTENSIONS


def image_to_pdf(
    sources: list[str | Path],
    destination: str | Path,
) -> Path:
    images = validate_inputs(sources, IMAGE_EXTENSIONS)
    if not images:
        raise ValueError("Select at least one image.")
    target = unique_path(destination, sources=images)
    with atomic_output(target) as temporary:
        document = fitz.open()
        try:
            for path in images:
                with Image.open(path) as source:
                    image = ImageOps.exif_transpose(source)
                    width, height = image.size
                    page = document.new_page(width=width * 72 / 150, height=height * 72 / 150)
                    use_original_jpeg = (
                        source.format == "JPEG"
                        and image is source
                        and source.getexif().get(274, 1) == 1
                    )
                    try:
                        if use_original_jpeg:
                            page.insert_image(page.rect, filename=str(path))
                        else:
                            rgb_image = image.convert("RGB")
                            try:
                                buffer = BytesIO()
                                rgb_image.save(buffer, format="JPEG", quality=92, optimize=True)
                                page.insert_image(page.rect, stream=buffer.getvalue())
                            finally:
                                if rgb_image is not image:
                                    rgb_image.close()
                    finally:
                        if image is not source:
                            image.close()
            document.save(str(temporary), garbage=4, deflate=True)
        finally:
            document.close()
    return target


def _reader(path: Path, password: str = "") -> PdfReader:
    reader = PdfReader(str(path))
    if reader.is_encrypted:
        if not password or not reader.decrypt(password):
            raise ValueError("This PDF is password-protected. Enter the correct password.")
    if not reader.pages:
        raise ValueError("The PDF contains no pages.")
    return reader


def pdf_to_images(
    source: str | Path,
    output_dir: str | Path,
    image_format: str,
    *,
    password: str = "",
    dpi: int = 150,
) -> list[Path]:
    path = validate_inputs([source], PDF_EXTENSIONS)[0]
    kind = image_format.upper()
    if kind not in {"JPG", "JPEG", "PNG"}:
        raise ValueError("Choose JPG or PNG as the image format.")
    if dpi < 36 or dpi > 600:
        raise ValueError("DPI must be between 36 and 600.")
    output = Path(output_dir).expanduser().resolve()
    output.mkdir(parents=True, exist_ok=True)
    saved = []
    with fitz.open(path) as document:
        if document.needs_pass and not document.authenticate(password):
            raise ValueError("This PDF is password-protected. Enter the correct password.")
        scale = dpi / 72
        matrix = fitz.Matrix(scale, scale)
        for index, page in enumerate(document, start=1):
            pixmap = page.get_pixmap(matrix=matrix, alpha=False)
            target = unique_path(
                output / f"{path.stem}_page_{index}.{ 'jpg' if kind in {'JPG', 'JPEG'} else 'png'}",
                sources=[path],
            )
            with atomic_output(target) as temporary:
                pixmap.save(str(temporary), jpg_quality=90)
            saved.append(target)
    return saved


def pdf_to_powerpoint(
    source: str | Path,
    destination: str | Path,
    *,
    password: str = "",
    dpi: int = 150,
) -> Path:
    from pptx import Presentation
    from pptx.util import Inches

    path = validate_inputs([source], PDF_EXTENSIONS)[0]
    if dpi < 36 or dpi > 600:
        raise ValueError("DPI must be between 36 and 600.")
    target = unique_path(destination, sources=[path])
    with fitz.open(path) as document:
        if document.needs_pass and not document.authenticate(password):
            raise ValueError("This PDF is password-protected. Enter the correct password.")
        if document.page_count == 0:
            raise ValueError("The PDF contains no pages.")
        first = document[0].rect
        ratio = first.width / first.height
        slide_height = Inches(7.5)
        slide_width = int(slide_height * ratio)
        presentation = Presentation()
        presentation.slide_width = slide_width
        presentation.slide_height = slide_height
        blank = presentation.slide_layouts[6]
        matrix = fitz.Matrix(dpi / 72, dpi / 72)
        for page in document:
            pixmap = page.get_pixmap(matrix=matrix, alpha=False)
            slide = presentation.slides.add_slide(blank)
            image_stream = pixmap.tobytes("png")
            scale = min(presentation.slide_width / pixmap.width, presentation.slide_height / pixmap.height)
            width, height = int(pixmap.width * scale), int(pixmap.height * scale)
            left = (presentation.slide_width - width) // 2
            top = (presentation.slide_height - height) // 2
            slide.shapes.add_picture(
                BytesIO(image_stream), left, top, width=width, height=height
            )
        with atomic_output(target) as temporary:
            presentation.save(str(temporary))
    return target.resolve()


def merge_pdfs(
    sources: list[str | Path], destination: str | Path, *, password: str = ""
) -> Path:
    paths = validate_inputs(sources, PDF_EXTENSIONS)
    if len(paths) < 2:
        raise ValueError("Select at least two PDF files to merge.")
    writer = PdfWriter()
    try:
        for path in paths:
            reader = _reader(path, password)
            for page in reader.pages:
                writer.add_page(page)
        target = unique_path(destination, sources=paths)
        with atomic_output(target) as temporary:
            with temporary.open("wb") as stream:
                writer.write(stream)
    finally:
        writer.close()
    return target


def split_pdf(
    source: str | Path,
    output_dir: str | Path,
    *,
    password: str = "",
) -> list[Path]:
    path = validate_inputs([source], PDF_EXTENSIONS)[0]
    reader = _reader(path, password)
    folder = Path(output_dir).expanduser().resolve()
    folder.mkdir(parents=True, exist_ok=True)
    outputs = []
    for index, page in enumerate(reader.pages, start=1):
        writer = PdfWriter()
        writer.add_page(page)
        if reader.metadata:
            writer.add_metadata({k: str(v) for k, v in reader.metadata.items() if v is not None})
        target = unique_path(folder / f"{path.stem}_page_{index}.pdf", sources=[path])
        with atomic_output(target) as temporary:
            with temporary.open("wb") as stream:
                writer.write(stream)
        writer.close()
        outputs.append(target)
    return outputs


def compress_pdf(
    source: str | Path, destination: str | Path, *, password: str = ""
) -> Path:
    path = validate_inputs([source], PDF_EXTENSIONS)[0]
    target = unique_path(destination, sources=[path])
    with fitz.open(path) as document:
        if document.needs_pass and not document.authenticate(password):
            raise ValueError("This PDF is password-protected. Enter the correct password.")
        with atomic_output(target) as temporary:
            document.save(
                str(temporary),
                garbage=4,
                deflate=True,
                deflate_images=True,
                deflate_fonts=True,
                use_objstms=1,
            )
    return target.resolve()


def rotate_pdf(
    source: str | Path,
    destination: str | Path,
    degrees: int = 90,
    *,
    password: str = "",
) -> Path:
    if degrees not in {90, 180, 270}:
        raise ValueError("Rotation must be 90, 180, or 270 degrees.")
    path = validate_inputs([source], PDF_EXTENSIONS)[0]
    reader = _reader(path, password)
    writer = PdfWriter()
    for page in reader.pages:
        page.rotate(degrees)
        writer.add_page(page)
    target = unique_path(destination, sources=[path])
    with atomic_output(target) as temporary:
        with temporary.open("wb") as stream:
            writer.write(stream)
    writer.close()
    return target.resolve()


def pdf_to_text(source: str | Path, destination: str | Path, *, password: str = "") -> Path:
    path = validate_inputs([source], PDF_EXTENSIONS)[0]
    with fitz.open(path) as document:
        if document.needs_pass and not document.authenticate(password):
            raise ValueError("This PDF is password-protected. Enter the correct password.")
        text = "\n\n".join(page.get_text("text") for page in document)
    target = unique_path(destination, sources=[path])
    with atomic_output(target) as temporary:
        temporary.write_text(text, encoding="utf-8")
    return target.resolve()


def pdf_to_html(source: str | Path, destination: str | Path, *, password: str = "") -> Path:
    import html

    path = validate_inputs([source], PDF_EXTENSIONS)[0]
    with fitz.open(path) as document:
        if document.needs_pass and not document.authenticate(password):
            raise ValueError("This PDF is password-protected. Enter the correct password.")
        sections = []
        for page in document:
            text = html.escape(page.get_text("text"))
            sections.append(f"<section><pre>{text}</pre></section>")
    content = "<!doctype html><html><head><meta charset=\"utf-8\"><title>PDF export</title></head><body>" + "\n".join(sections) + "</body></html>"
    target = unique_path(destination, sources=[path])
    with atomic_output(target) as temporary:
        temporary.write_text(content, encoding="utf-8")
    return target.resolve()


def pdf_to_word(source: str | Path, destination: str | Path, *, password: str = "") -> Path:
    from docx import Document

    path = validate_inputs([source], PDF_EXTENSIONS)[0]
    with fitz.open(path) as pdf:
        if pdf.needs_pass and not pdf.authenticate(password):
            raise ValueError("This PDF is password-protected. Enter the correct password.")
        document = Document()
        for page_index, page in enumerate(pdf):
            if page_index:
                document.add_page_break()
            for line in page.get_text("text").splitlines():
                if line.strip():
                    document.add_paragraph(line)
    target = unique_path(destination, sources=[path])
    with atomic_output(target) as temporary:
        document.save(str(temporary))
    return target.resolve()


def pdf_to_excel(source: str | Path, destination: str | Path, *, password: str = "") -> Path:
    import pdfplumber
    from openpyxl import Workbook

    path = validate_inputs([source], PDF_EXTENSIONS)[0]
    workbook = Workbook()
    workbook.remove(workbook.active)
    with pdfplumber.open(path, password=password or None) as pdf:
        for page_index, page in enumerate(pdf.pages, start=1):
            sheet = workbook.create_sheet(f"Page {page_index}"[:31])
            tables = page.extract_tables()
            if tables:
                for table in tables:
                    for row in table:
                        sheet.append([cell or "" for cell in row])
                    sheet.append([])
            else:
                for line in (page.extract_text() or "").splitlines():
                    sheet.append([line])
    if not workbook.sheetnames:
        workbook.create_sheet("Page 1")
    target = unique_path(destination, sources=[path])
    with atomic_output(target) as temporary:
        workbook.save(temporary)
    return target.resolve()


def pdf_to_editable_powerpoint(
    source: str | Path, destination: str | Path, *, password: str = ""
) -> Path:
    from pptx import Presentation
    from pptx.util import Inches, Pt

    path = validate_inputs([source], PDF_EXTENSIONS)[0]
    presentation = Presentation()
    blank = presentation.slide_layouts[6]
    with fitz.open(path) as pdf:
        if pdf.needs_pass and not pdf.authenticate(password):
            raise ValueError("This PDF is password-protected. Enter the correct password.")
        for page in pdf:
            slide = presentation.slides.add_slide(blank)
            width, height = page.rect.width, page.rect.height
            scale = min(Inches(12) / width, Inches(6.75) / height)
            presentation.slide_width = int(width * scale)
            presentation.slide_height = int(height * scale)
            for block in page.get_text("dict")["blocks"]:
                if "lines" not in block:
                    continue
                x0, y0, x1, y1 = block["bbox"]
                shape = slide.shapes.add_textbox(
                    int(x0 * scale), int(y0 * scale), max(1, int((x1 - x0) * scale)), max(1, int((y1 - y0) * scale))
                )
                frame = shape.text_frame
                frame.clear()
                for line in block["lines"]:
                    paragraph = frame.paragraphs[0] if not frame.text else frame.add_paragraph()
                    paragraph.text = "".join(span["text"] for span in line["spans"])
                    if line["spans"]:
                        paragraph.font.size = Pt(
                            max(5, line["spans"][0]["size"] * scale / 914400)
                        )
    target = unique_path(destination, sources=[path])
    with atomic_output(target) as temporary:
        presentation.save(str(temporary))
    return target.resolve()
