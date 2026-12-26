# Re-extract shared copies, generate scaffolds, then build and test the microservices build (03).
# Also re-extracts DM platform-common because the monolith model changed (carrier getters).
$root = Split-Path -Parent $PSScriptRoot
Push-Location $root
$log = "results\prepare-ms.log"
New-Item -ItemType Directory -Force -Path results | Out-Null
python tools\extract_platform_common.py 2>&1 | ForEach-Object { "$_" } | Out-File $log -Encoding utf8
python tools\gen_ms_scaffold.py 2>&1 | ForEach-Object { "$_" } | Out-File -Append $log -Encoding utf8
python tools\extract_ms_domain.py 2>&1 | ForEach-Object { "$_" } | Out-File -Append $log -Encoding utf8
Pop-Location
& powershell -NoProfile -ExecutionPolicy Bypass -File "$PSScriptRoot\build.ps1" -Folder 03-microservices
"BUILD03_EXIT=$LASTEXITCODE" | Out-File -Append (Join-Path $root $log) -Encoding utf8
Push-Location $root
python tools\errors.py results\build-03-microservices.log results\errors-03.txt
Pop-Location
