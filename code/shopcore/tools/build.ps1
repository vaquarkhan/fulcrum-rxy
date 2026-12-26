# Build and test with Maven (Spring Boot 3.5.9, Java 21, in-memory H2).
#   powershell -NoProfile -ExecutionPolicy Bypass -File tools\build.ps1                    # everything
#   powershell -NoProfile -ExecutionPolicy Bypass -File tools\build.ps1 -Folder 01-monolith
param([string]$Folder = ".", [switch]$Offline, [string]$Log = "")
$root = Split-Path -Parent $PSScriptRoot
if (-not $Log) { $Log = Join-Path $root ("results\build-" + ($Folder -replace '[\\/.]', '') + ".log") }
if (-not [System.IO.Path]::IsPathRooted($Log)) { $Log = Join-Path (Get-Location).Path $Log }
if (-not $env:JAVA_HOME -or -not (Test-Path "$env:JAVA_HOME\bin\java.exe")) {
    $env:JAVA_HOME = 'C:\Program Files\Amazon Corretto\jdk21.0.12_12'
}
$mvn = if (Get-Command mvn -ErrorAction SilentlyContinue) { 'mvn' } else { 'C:\tools\apache-maven-3.9.11\bin\mvn.cmd' }
New-Item -ItemType Directory -Force -Path (Split-Path $Log) | Out-Null
$mvnArgs = @('-B', '-ntp', 'package')
if ($Offline) { $mvnArgs = @('-o') + $mvnArgs }
$ErrorActionPreference = 'Continue'
Push-Location (Join-Path $root $Folder)
& $mvn @mvnArgs 2>&1 | ForEach-Object { "$_" } | Out-File -FilePath $Log -Encoding utf8
$rc = $LASTEXITCODE
Pop-Location
Add-Content -Path $Log -Value "BUILD_EXIT=$rc" -Encoding ascii
exit $rc
