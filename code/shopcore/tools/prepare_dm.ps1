# Generate DM scaffolds, extract platform-common from the monolith, then build and test build 02.
$root = Split-Path -Parent $PSScriptRoot
Push-Location $root
$log = "results\prepare-dm.log"
New-Item -ItemType Directory -Force -Path results | Out-Null
python tools\gen_dm_scaffold.py 2>&1 | ForEach-Object { "$_" } | Out-File $log -Encoding utf8
python tools\extract_platform_common.py 2>&1 | ForEach-Object { "$_" } | Out-File -Append $log -Encoding utf8
Pop-Location
& powershell -NoProfile -ExecutionPolicy Bypass -File "$PSScriptRoot\build.ps1" -Folder 02-distributed-monolith
"BUILD02_EXIT=$LASTEXITCODE" | Out-File -Append (Join-Path $root $log) -Encoding utf8
