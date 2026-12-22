[CmdletBinding()]
param([string]$Tap = "C:\Program Files\OpenTAP")
$ErrorActionPreference = 'Stop'
$Project = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
if (-not (Test-Path "$Tap\tap.exe")) { throw "OpenTAP not found. See README.md." }
Write-Host "This deploys the project to the selected OpenTAP bench."
$backup = Join-Path $env:LOCALAPPDATA ("Antsis\BenchBackup\" + (Get-Date -Format "yyyyMMdd_HHmmss_fff"))
New-Item -ItemType Directory $backup -Force | Out-Null
if (Test-Path "$Tap\Settings") { Copy-Item "$Tap\Settings" "$backup\Settings" -Recurse -Force }
if (Test-Path "$Tap\simulation_instrument.yaml") { Copy-Item "$Tap\simulation_instrument.yaml" $backup -Force }
if (Test-Path "$Tap\Packages\AntsisSteps") { Copy-Item "$Tap\Packages\AntsisSteps" "$backup\AntsisSteps" -Recurse -Force }
Write-Host "Backup: $backup"
$plugin = Join-Path $Tap "Packages\AntsisSteps"
New-Item -ItemType Directory $plugin -Force | Out-Null
New-Item -ItemType Directory "$Tap\Settings\Bench\Default" -Force | Out-Null
Copy-Item "$Project\src\AntsisSteps\*.py" $plugin -Force
Copy-Item "$Project\config\Instruments.xml" "$Tap\Settings\Bench\Default\Instruments.xml" -Force
Copy-Item "$Project\config\PythonVisa.xml" "$Tap\Settings\PythonVisa.xml" -Force
Copy-Item "$Project\simulation\gui_scenarios.yaml" "$Tap\simulation_instrument.yaml" -Force
New-Item -ItemType Directory "$Project\results\gui" -Force | Out-Null
Write-Host "Installed all eight simulated resources. No tests have run." -ForegroundColor Green
Write-Host "Open the editor with Open_GUI.cmd."
