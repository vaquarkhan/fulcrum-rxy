# Render an SVG to PNG with headless Edge (no extra installs). Size defaults to the SVG viewBox.
# Usage: powershell -NoProfile -ExecutionPolicy Bypass -File tools\render_png.ps1 -Svg article\img\architecture.svg
param([Parameter(Mandatory = $true)][string]$Svg, [string]$Png = "")
$svgPath = (Resolve-Path $Svg).Path
if (-not $Png) { $Png = [System.IO.Path]::ChangeExtension($svgPath, ".png") }
$text = Get-Content $svgPath -Raw
$m = [regex]::Match($text, "viewBox='?`"?0 0 (\d+) (\d+)")
$w = if ($m.Success) { $m.Groups[1].Value } else { 960 }
$h = if ($m.Success) { $m.Groups[2].Value } else { 640 }
$edge = "C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
$p = Start-Process -FilePath $edge -ArgumentList "--headless=new", "--disable-gpu", "--hide-scrollbars",
    "--user-data-dir=$env:TEMP\edge-diagram", "--screenshot=$Png", "--window-size=$w,$h",
    ([System.Uri]$svgPath).AbsoluteUri -PassThru -NoNewWindow `
    -RedirectStandardError "$env:TEMP\edge-diagram.err" -RedirectStandardOutput "$env:TEMP\edge-diagram.out"
if (-not $p.WaitForExit(90000)) { $p.Kill() }
"rendered $Png (${w}x${h}) exists=$(Test-Path $Png)"
