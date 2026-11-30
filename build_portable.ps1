$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $root

& "$root\.venv\Scripts\pyinstaller.exe" --noconfirm --clean "$root\OfflineFileToolkit.spec"
if ($LASTEXITCODE -ne 0) {
    throw "PyInstaller failed with exit code $LASTEXITCODE"
}

$portable = Join-Path $root "dist\Offline-File-Toolkit-Portable"
$licenses = Join-Path $portable "LICENSES"
New-Item -ItemType Directory -Force -Path $licenses | Out-Null
Copy-Item "$root\README.txt" (Join-Path $portable "README.txt") -Force

$bundledLicenses = Join-Path $portable "_internal\LICENSES"
if (Test-Path $bundledLicenses) {
    Copy-Item (Join-Path $bundledLicenses "*") $licenses -Recurse -Force
}
Copy-Item "$root\LICENSES\README.txt" (Join-Path $licenses "README.txt") -Force
Write-Output "Portable application created at $portable"
