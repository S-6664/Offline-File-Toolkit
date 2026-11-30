import os
import sys
from pathlib import Path

APP_NAME = "Offline File Toolkit"
APP_DIR = (
    Path(sys.executable).resolve().parent
    if getattr(sys, "frozen", False)
    else Path(__file__).resolve().parent.parent
)
RESOURCE_DIR = Path(getattr(sys, "_MEIPASS", APP_DIR))
APP_ICON_PATH = RESOURCE_DIR / "assets" / "offline_file_toolkit.ico"


def _default_output_directory() -> Path:
    if not getattr(sys, "frozen", False):
        return APP_DIR / "Output"

    local_app_data = os.environ.get("LOCALAPPDATA")
    base = Path(local_app_data) if local_app_data else Path.home() / "AppData" / "Local"
    return base / APP_NAME / "Output"


DEFAULT_OUTPUT_DIR = _default_output_directory()
IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp", ".tif", ".tiff", ".webp"}
PDF_EXTENSIONS = {".pdf"}
