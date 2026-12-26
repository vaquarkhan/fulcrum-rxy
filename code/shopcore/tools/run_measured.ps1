# Measured local runs (after record_all): loopback, then a modelled 1 ms network hop; analysis and charts.
$root = Split-Path -Parent $PSScriptRoot
if (-not $env:JAVA_HOME) { $env:JAVA_HOME = 'C:\Program Files\Amazon Corretto\jdk21.0.12_12' }
Push-Location $root
$log = "results\measured.log"
"start $(Get-Date -Format s)" | Out-File $log -Encoding utf8
python harness\run_experiment.py --requests 2000 --concurrency 16 --drill 40 2>&1 | ForEach-Object { "$_" } | Out-File -Append $log -Encoding utf8
python harness\run_experiment.py --requests 1000 --concurrency 16 --drill 20 --hop-delay-micros 1000 2>&1 | ForEach-Object { "$_" } | Out-File -Append $log -Encoding utf8
python harness\analyze.py 2>&1 | ForEach-Object { "$_" } | Out-File -Append $log -Encoding utf8
python harness\analyze.py --hop 1000 2>&1 | ForEach-Object { "$_" } | Out-File -Append $log -Encoding utf8
python harness\charts.py --summary results\summary.json --tag local 2>&1 | ForEach-Object { "$_" } | Out-File -Append $log -Encoding utf8
python harness\charts.py --summary results\summary-hop1000.json --tag hop1000 2>&1 | ForEach-Object { "$_" } | Out-File -Append $log -Encoding utf8
"end $(Get-Date -Format s)" | Out-File -Append $log -Encoding utf8
Pop-Location
