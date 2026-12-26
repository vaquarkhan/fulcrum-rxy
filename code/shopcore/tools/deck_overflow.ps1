# Load the deck in headless Edge and print which pages have clipped content (reads the marker the deck's script sets).
$root = Split-Path -Parent $PSScriptRoot
$html = (Resolve-Path (Join-Path $root "deck\fulcrum-deck.html")).Path
$out = Join-Path $env:TEMP "deck-dom.html"
$edge = "C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
$p = Start-Process -FilePath $edge -ArgumentList "--headless=new", "--disable-gpu", "--window-size=1920,1080", "--virtual-time-budget=5000",
    "--user-data-dir=$env:TEMP\edge-deck-dom", "--dump-dom", ([System.Uri]$html).AbsoluteUri -PassThru -NoNewWindow `
    -RedirectStandardOutput $out -RedirectStandardError "$env:TEMP\edge-deck-dom.err"
if (-not $p.WaitForExit(90000)) { $p.Kill() }
$m = [regex]::Match((Get-Content $out -Raw), "id=`"overflow`" data-pages=`"([^`"]*)`"")
"clipped pages: " + $(if ($m.Success) { $m.Groups[1].Value } else { "marker not found" })
