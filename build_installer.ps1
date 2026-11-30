$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $root

$compiler = Get-Command ISCC.exe -ErrorAction SilentlyContinue
$compilerPath = if ($compiler) { $compiler.Source } else { $null }
if (-not $compilerPath) {
    $candidates = @(
        "C:\Program Files (x86)\Inno Setup 6\ISCC.exe",
        "C:\Program Files\Inno Setup 6\ISCC.exe",
        "$env:LOCALAPPDATA\Programs\Inno Setup 6\ISCC.exe"
    )
    foreach ($candidate in $candidates) {
        if (Test-Path $candidate) {
            $compilerPath = $candidate
            break
        }
    }
}
if (-not $compilerPath) {
    throw "Inno Setup 6 was not found. Install it with: winget install --id JRSoftware.InnoSetup --exact"
}

& "$root\build_portable.ps1"
if ($LASTEXITCODE -ne 0) {
    throw "Portable application build failed with exit code $LASTEXITCODE"
}

$installerScript = Join-Path $root "installer\OfflineFileToolkit.iss"
& $compilerPath $installerScript
if ($LASTEXITCODE -ne 0) {
    throw "Inno Setup failed with exit code $LASTEXITCODE"
}

$installer = Join-Path $root "dist\Offline-File-Toolkit-Setup.exe"
if (-not (Test-Path $installer)) {
    throw "Inno Setup completed without creating the expected installer: $installer"
}
Write-Output "Windows installer created at $installer"
