# Print deck/fulcrum-deck.html to a 1920x1080 landscape PDF with headless Edge (no extra installs).
# Usage: powershell -NoProfile -ExecutionPolicy Bypass -File tools\print_deck.ps1
param(
    [string]$Html = "deck\fulcrum-deck.html",
    [string]$Pdf = "deck\Fulcrum-RVx-ShopCore-Proof.pdf"
)
$root = Split-Path -Parent $PSScriptRoot
$htmlPath = (Resolve-Path (Join-Path $root $Html)).Path
$pdfPath = Join-Path $root $Pdf
if (Test-Path $pdfPath) { Remove-Item $pdfPath -Force }
$edge = "C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
$p = Start-Process -FilePath $edge -ArgumentList "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
    "--user-data-dir=$env:TEMP\edge-deck", "--print-to-pdf=$pdfPath", ([System.Uri]$htmlPath).AbsoluteUri `
    -PassThru -NoNewWindow -RedirectStandardError "$env:TEMP\edge-deck.err" -RedirectStandardOutput "$env:TEMP\edge-deck.out"
if (-not $p.WaitForExit(120000)) { $p.Kill() }
"printed $pdfPath exists=$(Test-Path $pdfPath)"
