from importlib.metadata import distributions
from pathlib import Path

from PyInstaller.utils.hooks import collect_submodules

root = Path(SPECPATH)
data_files = [
    (str(root / "README.txt"), "."),
    (str(root / "LICENSES" / "README.txt"), "LICENSES"),
    (str(root / "assets" / "offline_file_toolkit.ico"), "assets"),
]
included_packages = {
    "pymupdf",
    "pypdf",
    "pillow",
    "reportlab",
    "python-docx",
    "openpyxl",
    "python-pptx",
    "pdfplumber",
    "pyinstaller",
}
for distribution in distributions():
    name = distribution.metadata.get("Name", "").lower()
    if name not in included_packages:
        continue
    for package_file in distribution.files or ():
        basename = Path(str(package_file)).name.upper()
        if not (basename.startswith(("LICENSE", "COPYING", "NOTICE"))):
            continue
        license_file = Path(package_file.locate())
        if license_file.is_file():
            data_files.append(
                (str(license_file), f"LICENSES/{name.replace('-', '_')}")
            )

analysis = Analysis(
    [str(root / "run.py")],
    pathex=[str(root)],
    binaries=[],
    datas=data_files,
    hiddenimports=collect_submodules("pymupdf"),
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=["pytest"],
    noarchive=False,
)
pyz = PYZ(analysis.pure)
executable = EXE(
    pyz,
    analysis.scripts,
    [],
    exclude_binaries=True,
    name="OfflineFileToolkit",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,
    icon=str(root / "assets" / "offline_file_toolkit.ico"),
    disable_windowed_traceback=False,
)
COLLECT(
    executable,
    analysis.binaries,
    analysis.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name="Offline-File-Toolkit-Portable",
)
