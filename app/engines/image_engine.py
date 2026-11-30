from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from PIL import Image, ImageOps

from app.engines.output_manager import atomic_output, unique_path
from app.file_manager import validate_inputs
from app.settings import IMAGE_EXTENSIONS


def convert_image(
    source: str | Path,
    destination: str | Path,
    *,
    quality: int = 85,
) -> Path:
    path = validate_inputs([source], IMAGE_EXTENSIONS)[0]
    target = unique_path(destination, sources=[path])
    with Image.open(path) as original:
        image = ImageOps.exif_transpose(original)
        with atomic_output(target) as temporary:
            _save_to_temporary(image, temporary, target.suffix, quality)
    return target


def _save_to_temporary(image: Image.Image, temporary: Path, suffix: str, quality: int) -> None:
    if suffix.lower() in {".jpg", ".jpeg"}:
        converted = image if image.mode == "RGB" else image.convert("RGB")
        try:
            converted.save(temporary, format="JPEG", quality=max(1, min(95, quality)), optimize=True)
        finally:
            if converted is not image:
                converted.close()
    elif suffix.lower() == ".png":
        converted = image if image.mode == "RGBA" else image.convert("RGBA")
        try:
            converted.save(temporary, format="PNG", optimize=True)
        finally:
            if converted is not image:
                converted.close()
    else:
        raise ValueError("Image output must use .jpg, .jpeg, or .png.")


def convert_images(
    sources: list[str | Path],
    output_dir: str | Path,
    *,
    output_format: str,
    quality: int = 85,
) -> list[Path]:
    paths = validate_inputs(sources, IMAGE_EXTENSIONS)
    folder = Path(output_dir).expanduser().resolve()
    folder.mkdir(parents=True, exist_ok=True)
    suffix = ".jpg" if output_format.lower() in {"jpg", "jpeg"} else ".png"
    targets = [folder / f"{source.stem}{suffix}" for source in paths]
    if len(paths) == 1:
        return [convert_image(paths[0], targets[0], quality=quality)]
    with ThreadPoolExecutor(max_workers=min(2, len(paths))) as executor:
        return list(
            executor.map(
                lambda pair: convert_image(pair[0], pair[1], quality=quality),
                zip(paths, targets),
            )
        )


def resize_image(
    source: str | Path,
    destination: str | Path,
    width: int,
    height: int,
    *,
    quality: int = 85,
) -> Path:
    if width < 1 or height < 1:
        raise ValueError("Width and height must be positive integers.")
    path = validate_inputs([source], IMAGE_EXTENSIONS)[0]
    target = unique_path(destination, sources=[path])
    with Image.open(path) as original:
        image = ImageOps.exif_transpose(original)
        image.thumbnail((width, height), Image.Resampling.LANCZOS)
        with atomic_output(target) as temporary:
            _save_to_temporary(image, temporary, target.suffix, quality)
    return target


def compress_image(
    source: str | Path,
    destination: str | Path,
    quality: int = 70,
) -> Path:
    path = validate_inputs([source], IMAGE_EXTENSIONS)[0]
    requested = Path(destination)
    if requested.suffix.lower() not in {".jpg", ".jpeg", ".png"}:
        raise ValueError("Compressed image output must use .jpg or .png.")
    target = unique_path(requested, sources=[path])
    with Image.open(path) as original:
        image = ImageOps.exif_transpose(original)
        with atomic_output(target) as temporary:
            _save_to_temporary(image, temporary, target.suffix, quality)
    return target
