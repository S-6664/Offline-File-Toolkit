from __future__ import annotations

import os
import shutil
import tempfile
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

from app.settings import DEFAULT_OUTPUT_DIR


def get_output_directory() -> Path:
    directory = DEFAULT_OUTPUT_DIR.resolve()
    directory.mkdir(parents=True, exist_ok=True)
    return directory


def unique_path(destination: str | Path, sources: list[Path] | None = None) -> Path:
    requested = Path(destination).expanduser().resolve()
    requested.parent.mkdir(parents=True, exist_ok=True)
    originals = {Path(source).expanduser().resolve() for source in sources or []}
    index = 0
    while True:
        suffix = requested.suffix
        stem = requested.stem
        name = f"{stem}{suffix}" if index == 0 else f"{stem}_{index}{suffix}"
        candidate = requested.with_name(name)
        if candidate in originals:
            index += 1
            continue
        try:
            descriptor = os.open(candidate, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o666)
        except FileExistsError:
            index += 1
            continue
        os.close(descriptor)
        return candidate


@contextmanager
def atomic_output(destination: str | Path) -> Iterator[Path]:
    target = Path(destination).expanduser().resolve()
    try:
        reservation = target.stat()
    except FileNotFoundError as exc:
        raise ValueError("Output path was not reserved by the output manager.") from exc
    if not target.is_file() or reservation.st_size != 0:
        raise FileExistsError(f"Output path is not an empty reservation: {target.name}")

    descriptor, temporary_name = tempfile.mkstemp(
        prefix=f".{target.stem}_", suffix=target.suffix, dir=target.parent
    )
    os.close(descriptor)
    temporary = Path(temporary_name)
    committed = False
    try:
        current = target.stat()
        if (current.st_dev, current.st_ino) != (reservation.st_dev, reservation.st_ino):
            raise FileExistsError(f"Output reservation changed before saving: {target.name}")
        yield temporary
        current = target.stat()
        if (current.st_dev, current.st_ino) != (reservation.st_dev, reservation.st_ino):
            raise FileExistsError(f"Output reservation changed before commit: {target.name}")
        os.replace(temporary, target)
        committed = True
        if not target.is_file():
            raise OSError(f"Conversion did not create an output file: {target.name}")
    finally:
        temporary.unlink(missing_ok=True)
        if not committed:
            try:
                current = target.stat()
            except FileNotFoundError:
                current = None
            if current is not None and (
                current.st_dev == reservation.st_dev
                and current.st_ino == reservation.st_ino
            ):
                target.unlink(missing_ok=True)


def save_file(
    source: str | Path,
    destination: str | Path,
    sources: list[Path] | None = None,
) -> Path:
    original = Path(source).expanduser().resolve()
    if not original.is_file():
        raise FileNotFoundError(f"Input file not found: {original.name}")
    target = unique_path(destination, sources=sources or [original])
    with atomic_output(target) as temporary:
        with original.open("rb") as input_stream, temporary.open("wb") as output_stream:
            shutil.copyfileobj(input_stream, output_stream)
    return target


def save_files(
    sources: list[str | Path], output_directory: str | Path | None = None
) -> list[Path]:
    folder = Path(output_directory).resolve() if output_directory else get_output_directory()
    folder.mkdir(parents=True, exist_ok=True)
    saved = []
    for source in sources:
        original = Path(source).expanduser().resolve()
        saved.append(save_file(original, folder / original.name, sources=[original]))
    return saved
