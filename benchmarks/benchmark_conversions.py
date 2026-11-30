from __future__ import annotations

import argparse
from io import BytesIO
import os
import statistics
import sys
import shutil
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pymupdf
from PIL import Image, ImageDraw, ImageOps
from openpyxl import Workbook

from app.engines import image_engine, pdf_engine


def legacy_compress_pdf(source: Path, destination: Path) -> Path:
    descriptor, temporary_name = tempfile.mkstemp(
        prefix=".legacy_", suffix=destination.suffix, dir=destination.parent
    )
    os.close(descriptor)
    temporary = Path(temporary_name)
    try:
        with pymupdf.open(source) as document:
            document.save(
                temporary,
                garbage=4,
                deflate=True,
                deflate_images=True,
                deflate_fonts=True,
            )
        os.replace(temporary, destination)
    finally:
        temporary.unlink(missing_ok=True)
    return destination


def legacy_pdf_to_png(source: Path, output_dir: Path) -> list[Path]:
    output_dir.mkdir(parents=True, exist_ok=True)
    paths = []
    with pymupdf.open(source) as document:
        for index, page in enumerate(document, start=1):
            matrix = pymupdf.Matrix(150 / 72, 150 / 72)
            pixmap = page.get_pixmap(matrix=matrix, alpha=False)
            path = output_dir / f"legacy_page_{index}.png"
            descriptor, temporary_name = tempfile.mkstemp(
                prefix=".legacy_", suffix=".png", dir=output_dir
            )
            os.close(descriptor)
            temporary = Path(temporary_name)
            try:
                pixmap.save(str(temporary))
                os.replace(temporary, path)
            finally:
                temporary.unlink(missing_ok=True)
            paths.append(path)
    return paths


def legacy_compress_image(source: Path, destination: Path) -> Path:
    descriptor, temporary_name = tempfile.mkstemp(
        prefix=".legacy_", suffix=destination.suffix, dir=destination.parent
    )
    os.close(descriptor)
    temporary = Path(temporary_name)
    try:
        with Image.open(source) as original:
            ImageOps.exif_transpose(original).convert("RGB").save(
                temporary, format="JPEG", quality=85, optimize=True
            )
        os.replace(temporary, destination)
    finally:
        temporary.unlink(missing_ok=True)
    return destination


def legacy_image_to_pdf(source: Path, destination: Path) -> Path:
    descriptor, temporary_name = tempfile.mkstemp(
        prefix=".legacy_", suffix=destination.suffix, dir=destination.parent
    )
    os.close(descriptor)
    temporary = Path(temporary_name)
    document = pymupdf.open()
    try:
        with Image.open(source) as opened:
            image = ImageOps.exif_transpose(opened).convert("RGB")
            try:
                width, height = image.size
                buffer = BytesIO()
                image.save(buffer, format="JPEG", quality=92, optimize=True)
                page = document.new_page(width=width * 72 / 150, height=height * 72 / 150)
                page.insert_image(page.rect, stream=buffer.getvalue())
            finally:
                image.close()
        document.save(temporary, garbage=4, deflate=True)
        os.replace(temporary, destination)
    finally:
        document.close()
        temporary.unlink(missing_ok=True)
    return destination


def legacy_pdf_to_excel(source: Path, destination: Path) -> Path:
    import pdfplumber

    workbook = Workbook()
    workbook.remove(workbook.active)
    with pdfplumber.open(source) as pdf:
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
    workbook.save(destination)
    return destination


def legacy_batch_image_convert(sources: list[Path], output_dir: Path) -> list[Path]:
    output_dir.mkdir(parents=True, exist_ok=True)
    return [
        legacy_compress_image(source, output_dir / f"{source.stem}.jpg")
        for source in sources
    ]


def create_samples(folder: Path) -> tuple[Path, Path]:
    image_path = folder / "sample_photo.png"
    image = Image.new("RGB", (1800, 1200), "#336699")
    draw = ImageDraw.Draw(image)
    for y in range(0, 1200, 40):
        draw.line((0, y, 1800, y), fill=(40 + y % 180, 95, 155), width=3)
    for x in range(0, 1800, 120):
        draw.rectangle((x, 0, x + 60, 1200), outline="#d9e7f2", width=2)
    draw.text((80, 80), "Offline File Toolkit benchmark sample", fill="white")
    image.save(image_path)
    image.close()

    pdf_path = folder / "sample_document.pdf"
    document = pymupdf.open()
    for index in range(10):
        page = document.new_page(width=612, height=792)
        page.insert_text((48, 65), f"Benchmark page {index + 1}", fontsize=22)
        for line in range(45):
            page.insert_text(
                (48, 110 + line * 13),
                f"Line {line + 1:02d}: repeated content for extraction and raster performance.",
                fontsize=9,
            )
        if index % 2 == 0:
            page.insert_image(pymupdf.Rect(60, 680, 300, 760), filename=str(image_path))
    document.save(pdf_path)
    document.close()
    return image_path, pdf_path


def measure(label: str, action, iterations: int) -> None:
    durations = []
    result = None
    for index in range(iterations):
        started = time.perf_counter()
        result = action(index)
        durations.append(time.perf_counter() - started)
    median = statistics.median(durations)
    print(f"{label}: median={median:.4f}s runs=" + ",".join(f"{item:.4f}" for item in durations))
    if isinstance(result, Path) and result.is_file():
        print(f"{label}_output_bytes={result.stat().st_size}")
    elif isinstance(result, list) and result and all(isinstance(item, Path) for item in result):
        print(f"{label}_output_bytes={sum(item.stat().st_size for item in result)}")


def run(iterations: int = 3) -> None:
    with tempfile.TemporaryDirectory(prefix="oft_benchmark_") as temporary:
        root = Path(temporary)
        output = root / "Output"
        output.mkdir()
        image, pdf = create_samples(root)
        jpeg_image = root / "sample_photo.jpg"
        with Image.open(image) as source:
            source.save(jpeg_image, format="JPEG", quality=95, optimize=False)
        batch_sources = []
        for index in range(4):
            batch_source = root / f"batch_{index}.png"
            shutil.copyfile(image, batch_source)
            batch_sources.append(batch_source)
        print(f"sample_pdf_bytes={pdf.stat().st_size}; sample_image_bytes={image.stat().st_size}")
        measure(
            "legacy_image_to_pdf_jpeg",
            lambda _index: legacy_image_to_pdf(jpeg_image, output / "legacy_image.pdf"),
            iterations,
        )
        measure(
            "image_to_pdf_jpeg",
            lambda _index: pdf_engine.image_to_pdf([jpeg_image], output / "image.pdf"),
            iterations,
        )
        measure(
            "legacy_pdf_to_png_10_pages",
            lambda _index: legacy_pdf_to_png(pdf, output / "legacy_pages"),
            iterations,
        )
        measure(
            "pdf_to_png_10_pages",
            lambda _index: pdf_engine.pdf_to_images(pdf, output, "png", dpi=150),
            iterations,
        )
        measure(
            "legacy_compress_pdf_10_pages",
            lambda index: legacy_compress_pdf(pdf, output / f"legacy_compressed_{index}.pdf"),
            iterations,
        )
        measure(
            "compress_pdf_10_pages",
            lambda index: pdf_engine.compress_pdf(pdf, output / f"compressed_{index}.pdf"),
            iterations,
        )
        measure(
            "legacy_pdf_to_excel_10_pages",
            lambda index: legacy_pdf_to_excel(pdf, output / f"legacy_tables_{index}.xlsx"),
            iterations,
        )
        measure(
            "pdf_to_excel_10_pages",
            lambda index: pdf_engine.pdf_to_excel(pdf, output / f"tables_{index}.xlsx"),
            iterations,
        )
        measure(
            "pdf_to_word_10_pages",
            lambda index: pdf_engine.pdf_to_word(pdf, output / f"word_{index}.docx"),
            iterations,
        )
        measure(
            "pdf_to_powerpoint_10_pages",
            lambda index: pdf_engine.pdf_to_powerpoint(
                pdf, output / f"slides_{index}.pptx", dpi=100
            ),
            iterations,
        )
        measure(
            "legacy_image_compress",
            lambda index: legacy_compress_image(image, output / f"legacy_compressed_{index}.jpg"),
            iterations,
        )
        measure(
            "image_compress",
            lambda index: image_engine.compress_image(image, output / f"compressed_{index}.jpg", 85),
            iterations,
        )
        measure(
            "legacy_image_batch_4",
            lambda _index: legacy_batch_image_convert(batch_sources, output / "legacy_batch"),
            iterations,
        )
        measure(
            "image_batch_4",
            lambda _index: image_engine.convert_images(
                batch_sources, output / "batch", output_format="jpg"
            ),
            iterations,
        )
        measure(
            "image_resize",
            lambda index: image_engine.resize_image(image, output / f"resized_{index}.jpg", 1200, 800),
            iterations,
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--iterations", type=int, default=3)
    run(max(1, parser.parse_args().iterations))
