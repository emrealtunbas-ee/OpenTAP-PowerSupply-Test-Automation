[CmdletBinding()]
param([string]$Tap = "C:\Program Files\OpenTAP")
$ErrorActionPreference = 'Stop'
$Project = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
if (-not (Test-Path "$Tap\tap.exe")) { throw "OpenTAP not found. See README.md." }
if (-not (Test-Path "$Tap\Packages\AntsisSteps\reporting.py")) { throw "Run Setup_GUI.cmd first." }
Remove-Item Env:ANTSIM_SCENARIO -ErrorAction SilentlyContinue
$env:ANTSIM_RESULTS_DIR = "$Project\results\gui"
New-Item -ItemType Directory $env:ANTSIM_RESULTS_DIR -Force | Out-Null
Push-Location $Tap
try {
    & .\tap.exe editor --open "$Project\test_plans\PowerSupplyTest.TapPlan"
    if ($LASTEXITCODE -ne 0) { throw "Editor could not start. Check Developer System and license." }
} finally { Pop-Location }
