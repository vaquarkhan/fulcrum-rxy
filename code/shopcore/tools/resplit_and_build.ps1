# After a change to the monolith model: re-run the one-time split for builds 02 and 03, rebuild
# everything with tests, then analyze the smoke data.
$root = Split-Path -Parent $PSScriptRoot
Push-Location $root
$log = "results\resplit.log"
python tools\oneoff\apply_source_fixes.py 2>&1 | ForEach-Object { "$_" } | Out-File $log -Encoding utf8
python tools\extract_platform_common.py 2>&1 | ForEach-Object { "$_" } | Out-File -Append $log -Encoding utf8
python tools\extract_ms_domain.py 2>&1 | ForEach-Object { "$_" } | Out-File -Append $log -Encoding utf8
Pop-Location
& powershell -NoProfile -ExecutionPolicy Bypass -File "$PSScriptRoot\build.ps1" -Folder . -Log "$root\results\build-all.log"
"BUILD_ALL_EXIT=$LASTEXITCODE" | Out-File -Append (Join-Path $root $log) -Encoding utf8
Push-Location $root
python tools\errors.py results\build-all.log results\errors-all.txt
python harness\analyze.py --raw results\smoke --out results\smoke 2>&1 | ForEach-Object { "$_" } | Out-File -Append $log -Encoding utf8
Pop-Location
