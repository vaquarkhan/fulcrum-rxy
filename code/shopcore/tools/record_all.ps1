# Snapshot the split system, then apply and record F01..F07 one at a time; stops at the first failure.
# Afterwards: verify the history replays exactly and generate one project folder per change.
$root = Split-Path -Parent $PSScriptRoot
$sum = Join-Path $root "results\record-summary.txt"
New-Item -ItemType Directory -Force -Path (Join-Path $root "results") | Out-Null
Push-Location $root
python tools\changeset.py snapshot 2>&1 | ForEach-Object { "$_" } | Out-File $sum -Encoding utf8
Pop-Location
foreach ($f in @('F01-gift-message', 'F02-tax-holiday', 'F03-fuel-surcharge', 'F04-gold-free-shipping', 'F05-high-value-review', 'F06-regional-hold-time', 'F07-order-tracking')) {
    & powershell -NoProfile -ExecutionPolicy Bypass -File "$PSScriptRoot\record.ps1" -Name $f
    $tail = Get-Content (Join-Path $root "results\record-$f.log") -Raw
    "--- $f`n$tail" | Out-File -Append $sum -Encoding utf8
    if ($tail -notmatch 'RECORD_DONE') { "STOP at $f" | Out-File -Append $sum -Encoding utf8; break }
}
Push-Location $root
python tools\changeset.py verify 2>&1 | ForEach-Object { "$_" } | Out-File -Append $sum -Encoding utf8
python tools\make_change_folders.py 2>&1 | ForEach-Object { "$_" } | Out-File -Append $sum -Encoding utf8
Pop-Location
"ALL_DONE" | Out-File -Append $sum -Encoding utf8
