from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE_TYPE
from reportlab.lib.pagesizes import landscape, letter
from reportlab.pdfgen import canvas

from app.engines.output_manager import atomic_output, unique_path
from app.file_manager import validate_inputs


def _shape_text(shape) -> str:
    if not getattr(shape, "has_text_frame", False):
        return ""
    return "\n".join(paragraph.text for paragraph in shape.text_frame.paragraphs).strip()


def powerpoint_to_pdf(source: str | Path, destination: str | Path) -> Path:
    path = validate_inputs([source], {".pptx"})[0]
    presentation = Presentation(path)
    page_width, page_height = landscape(letter)
    target = unique_path(destination, sources=[path])
    with atomic_output(target) as temporary:
        pdf = canvas.Canvas(str(temporary), pagesize=(page_width, page_height), pageCompression=1)
        slide_width = presentation.slide_width
        slide_height = presentation.slide_height
        for slide in presentation.slides:
            pdf.setFillColorRGB(1, 1, 1)
            pdf.rect(0, 0, page_width, page_height, stroke=0, fill=1)
            for shape in slide.shapes:
                text = _shape_text(shape)
                if not text:
                    continue
                x = shape.left / slide_width * page_width
                y_top = shape.top / slide_height * page_height
                width = max(1, shape.width / slide_width * page_width)
                y = page_height - y_top - max(10, shape.height / slide_height * page_height)
                pdf.setFillColorRGB(0.08, 0.10, 0.14)
                pdf.setFont("Helvetica", 10)
                for line in text.splitlines():
                    if y < 16:
                        break
                    pdf.drawString(x, y, line[:200])
                    y -= 13
            pdf.showPage()
        pdf.save()
    return target.resolve()


def powerpoint_to_images(
    source: str | Path,
    output_dir: str | Path,
    *,
    image_format: str = "PNG",
) -> list[Path]:
    path = validate_inputs([source], {".pptx"})[0]
    presentation = Presentation(path)
    kind = image_format.upper()
    if kind not in {"PNG", "JPG", "JPEG"}:
        raise ValueError("Choose PNG or JPG as the slide image format.")
    folder = Path(output_dir).expanduser().resolve()
    folder.mkdir(parents=True, exist_ok=True)
    width = 1600
    height = max(1, round(width * presentation.slide_height / presentation.slide_width))
    outputs = []
    for index, slide in enumerate(presentation.slides, start=1):
        image = Image.new("RGB", (width, height), "white")
        draw = ImageDraw.Draw(image)
        for shape in slide.shapes:
            x = round(shape.left / presentation.slide_width * width)
            y = round(shape.top / presentation.slide_height * height)
            w = round(shape.width / presentation.slide_width * width)
            h = round(shape.height / presentation.slide_height * height)
            if shape.shape_type == MSO_SHAPE_TYPE.AUTO_SHAPE:
                draw.rectangle((x, y, x + w, y + h), outline="#d1d8e3", width=1)
            text = _shape_text(shape)
            if text:
                draw.multiline_text((x + 4, y + 4), text, fill="#172033", font=ImageFont.load_default(), spacing=3)
        suffix = ".png" if kind == "PNG" else ".jpg"
        target = unique_path(folder / f"{path.stem}_slide_{index:03d}{suffix}", sources=[path])
        with atomic_output(target) as temporary:
            image.save(temporary, format="PNG" if suffix == ".png" else "JPEG", quality=90)
        image.close()
        outputs.append(target)
    return outputs
