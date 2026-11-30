# Offline File Toolkit

Offline File Toolkit is a Windows 10/11 desktop utility for local PDF, image, Word, Excel, and PowerPoint conversions. Files are processed on this computer; the application does not use network services, telemetry, or cloud uploads.

## Features

- PDF: create from images, export pages to JPG/PNG, create image-based or editable PowerPoint files, merge, split, compress, rotate, and export to Word, Excel, TXT, or HTML.
- Images: compress, resize, convert JPG to PNG, and convert PNG to JPG.
- Word, Excel, and PowerPoint: export DOCX/XLSX/XLSM/PPTX files to PDF, export Excel to CSV, and render PowerPoint slides to images.
- All processing uses local libraries. No Office, Python, Node.js, or internet connection is required to run an installed build.

## Run from source

Use Python 3.12, then create and install into a virtual environment:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python run.py
```

## Using the app

Start from the category cards or search for a tool, then select the source file and
output folder. Optional settings stay collapsed until requested. The Settings button
lets you change the default output folder for the current app session.

## Build a portable folder

```powershell
.\.venv\Scripts\pyinstaller.exe --noconfirm --clean OfflineFileToolkit.spec
```

The `dist\Offline-File-Toolkit-Portable` folder contains the one-folder application and `README.txt`. Copy the complete folder to the target Windows computer. Python and Microsoft Office are not required there.

## Build the Windows installer

Install Inno Setup 6 once on the build computer, then run these commands from the project folder:

```powershell
winget install --id JRSoftware.InnoSetup --exact --accept-package-agreements --accept-source-agreements
.\build_installer.ps1
```

The first command installs the installer compiler, which is only needed to build releases. The second rebuilds the portable app and creates `dist\Offline-File-Toolkit-Setup.exe`. The setup wizard installs the app, creates Start Menu and desktop shortcuts, and registers an uninstaller.

## Publish a GitHub Release

1. Create an empty GitHub repository named `Offline-File-Toolkit` (do not add a README, license, or `.gitignore` from GitHub).
2. From PowerShell in this project folder, review the files and push the source:

   ```powershell
   git status --short
   git add .
   git commit -m "Prepare Offline File Toolkit for release"
   git branch -M main
   git remote add origin https://github.com/YOUR-USERNAME/Offline-File-Toolkit.git
   git push -u origin main
   ```

   Replace `YOUR-USERNAME` with your GitHub username. The `.gitignore` excludes local build artifacts and common secret files. Review `git status` before staging; never add credentials or personal access tokens.
3. In GitHub, choose **Releases → Draft a new release**, create a version tag such as `v1.0.0`, enter release notes, and publish the release.
4. The `Build Windows installer` GitHub Actions workflow runs on a published release. It installs the build dependencies, runs the test suite, creates the installer, and attaches `Offline-File-Toolkit-Setup.exe` to that release.
5. Open the release page and download the attached installer. Windows may show an unknown-publisher warning because the installer is not code-signed.

The workflow uses GitHub's short-lived built-in token with release-write permission; no personal access token or repository secret is needed. The placeholder [LICENSE](LICENSE) is not a grant of rights: choose and replace it with an appropriate license before public distribution.

## Notes and limitations

- PDF-to-Word, PDF-to-Excel, and editable PDF-to-PowerPoint reconstruct text and detected tables/positions; complex layouts, scanned pages, unusual fonts, and graphics may not be faithfully editable.
- PPTX-to-PDF uses a local text-and-shape renderer. It is not a full Office rendering engine; complex slides may differ.
- PPTX-to-images renders available text and basic shapes locally. For exact slide appearance, use PDF-to-PowerPoint, which rasterizes each PDF page.
- PDF image exports use 150 DPI by default; PDF-to-PPT uses 150 DPI.
- Password-protected PDFs require the correct password.
- Packaged Windows builds save converted files by default in `%LOCALAPPDATA%\Offline File Toolkit\Output`, a writable per-user folder. Source runs use the project `Output` folder. Existing files are never replaced; the next available suffix (`_1`, `_2`, etc.) is selected automatically.

## Tests

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

Run the local conversion timing benchmark with generated sample files:

```powershell
.\.venv\Scripts\python.exe benchmarks\benchmark_conversions.py --iterations 5
```
