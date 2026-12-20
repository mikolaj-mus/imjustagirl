# Build dist\imjustagirl\imjustagirl.exe and the installer dist\imjustagirl-windows-setup.exe.
# Runs on Windows (GitHub Actions does it for each release):  powershell -File tools\build_windows.ps1
# Needs: Python with requirements.txt and requirements-build.txt installed, and Inno Setup 6.
$ErrorActionPreference = "Stop"
Set-Location (Split-Path -Parent $PSScriptRoot)

$py = if ($env:PYTHON) { $env:PYTHON } elseif (Test-Path ".venv\Scripts\python.exe") { ".venv\Scripts\python.exe" } else { "python" }
$version = (Select-String -Path "hamster\__init__.py" -Pattern '__version__ = "(.+?)"').Matches[0].Groups[1].Value

Write-Host "==> icon"
& $py tools\make_icon.py
if ($LASTEXITCODE) { throw "make_icon failed" }

Write-Host "==> app"
& $py -m PyInstaller --clean --noconfirm imjustagirl.spec
if ($LASTEXITCODE) { throw "PyInstaller failed" }

Write-Host "==> installer ($version)"
$iscc = (Get-Command iscc -ErrorAction SilentlyContinue).Source
if (-not $iscc) {
    $iscc = @("${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe", "$env:ProgramFiles\Inno Setup 6\ISCC.exe",
              "$env:LOCALAPPDATA\Programs\Inno Setup 6\ISCC.exe") | Where-Object { Test-Path $_ } | Select-Object -First 1
}
if (-not $iscc) { throw "Inno Setup 6 not found (install it from https://jrsoftware.org/isdl.php)" }
& $iscc "/DAppVersion=$version" installer\imjustagirl.iss
if ($LASTEXITCODE) { throw "Inno Setup failed" }

$size = [math]::Round((Get-Item dist\imjustagirl-windows-setup.exe).Length / 1MB)
Write-Host "Done: dist\imjustagirl-windows-setup.exe ($size MB)"
