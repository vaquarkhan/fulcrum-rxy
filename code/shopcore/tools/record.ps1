# Record one feature: apply its edits, build + test everything offline, save the diff as changesets\<name>.patch.
# Usage: powershell -NoProfile -ExecutionPolicy Bypass -File tools\record.ps1 -Name F01-gift-message
param([Parameter(Mandatory = $true)][string]$Name)
$root = Split-Path -Parent $PSScriptRoot
$log = Join-Path $root "results\record-$Name.log"
Push-Location $root
python tools\features.py $Name 2>&1 | ForEach-Object { "$_" } | Out-File $log -Encoding utf8
$ok = $LASTEXITCODE
Pop-Location
if ($ok -ne 0) { "NOT RECORDED: edits did not apply" | Out-File -Append $log -Encoding utf8; exit 1 }
& powershell -NoProfile -ExecutionPolicy Bypass -File "$PSScriptRoot\build.ps1" -Folder . -Offline -Log "$root\results\build-$Name.log"
$rc = $LASTEXITCODE
"build exit=$rc" | Out-File -Append $log -Encoding utf8
if ($rc -ne 0) { "NOT RECORDED: build failed, see results\build-$Name.log" | Out-File -Append $log -Encoding utf8; exit 1 }
Push-Location $root
python tools\changeset.py record $Name 2>&1 | ForEach-Object { "$_" } | Out-File -Append $log -Encoding utf8
Pop-Location
"RECORD_DONE" | Out-File -Append $log -Encoding utf8
