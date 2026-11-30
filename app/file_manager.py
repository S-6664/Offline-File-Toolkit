from __future__ import annotations

from pathlib import Path


def validate_inputs(paths: list[str | Path], allowed_extensions: set[str]) -> list[Path]:
    if not paths:
        raise ValueError("Select at least one input file.")
    resolved: list[Path] = []
    for item in paths:
        path = Path(item).expanduser().resolve()
        if not path.is_file():
            raise FileNotFoundError(f"Input file not found: {path.name}")
        if path.suffix.lower() not in allowed_extensions:
            allowed = ", ".join(sorted(allowed_extensions))
            raise ValueError(f"{path.name} is not a supported file type. Supported: {allowed}")
        resolved.append(path)
    return resolved
