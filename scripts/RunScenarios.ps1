[CmdletBinding()]
param(
    [ValidateSet("all", "required", "normal", "fail_5v", "fail_3v3", "timeout", "fail_both", "unstable")]
    [string]$Scenario = "all",
    [string]$Tap = "C:\Program Files\OpenTAP"
)
$ErrorActionPreference = "Stop"
$Project = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
if (-not (Test-Path "$Tap\tap.exe")) { throw "OpenTAP not found: $Tap" }
[xml]$plan = Get-Content "$Project\test_plans\PowerSupplyTest.TapPlan" -Raw
$step = $plan.SelectSingleNode("//TestStep[DMM]")
if ($null -eq $step -or $step.SelectSingleNode("DMM").InnerText -ne "DMM") {
    throw "For CLI regression select the standard DMM in the GUI, then save the plan."
}
$defaults = @{InputVoltage=12.0; MinInputVoltage=11.4; MaxInputVoltage=12.6; CurrentLimit=0.5; Min5V=4.75; Max5V=5.25; Min3V3=3.135; Max3V3=3.465; SampleCount=10; SettlingTime=0.5; RetryCount=1}
foreach ($key in $defaults.Keys) {
    $node = $step.SelectSingleNode($key)
    if ($null -ne $node -and [double]::Parse($node.InnerText, [System.Globalization.CultureInfo]::InvariantCulture) -ne $defaults[$key]) {
        throw "Restore the default $key setting before running the regression."
    }
}


# Deploy the project-owned modules and the settings templates.
$plugin = Join-Path $Tap "Packages\AntsisSteps"
New-Item -ItemType Directory $plugin -Force | Out-Null
Copy-Item "$Project\src\AntsisSteps\*.py" $plugin -Force
Copy-Item "$Project\config\Instruments.xml" "$Tap\Settings\Bench\Default\Instruments.xml" -Force
Copy-Item "$Project\config\PythonVisa.xml" "$Tap\Settings\PythonVisa.xml" -Force

New-Item -ItemType Directory "$Project\results" -Force | Out-Null
$previousScenario = $env:ANTSIM_SCENARIO
$previousDir = $env:ANTSIM_RESULTS_DIR
$savedYaml = Join-Path $env:TEMP ("antsis-yaml-" + [guid]::NewGuid().ToString() + ".yaml")
$yamlExisted = Test-Path "$Tap\simulation_instrument.yaml"
if ($yamlExisted) { Copy-Item "$Tap\simulation_instrument.yaml" $savedYaml -Force }

$expectedCode = @{normal=0; fail_5v=30; fail_3v3=30; timeout=50; fail_both=30; unstable=30}
$expectedVerdict = @{normal="PASS"; fail_5v="FAIL"; fail_3v3="FAIL"; timeout="ERROR"; fail_both="FAIL"; unstable="FAIL"}
$checks = @()

function Test-RailSamples($row, [int]$count, [double]$minResponse, [double]$maxResponse, [int]$expectedOutside) {
    if ($null -eq $row -or [string]::IsNullOrEmpty($row.sample_count) -or [int]$row.sample_count -ne $count) { return $false }
    if ([int]$row.requested_samples -ne 10 -or [string]::IsNullOrEmpty($row.sample_values)) { return $false }
    if ($count -eq 0) { return ($row.sample_values -eq "[]" -and [int]$row.out_of_limit_count -eq 0) }
    $samples = @((ConvertFrom-Json -InputObject $row.sample_values))
    if ($samples.Count -ne $count -or [int]$row.out_of_limit_count -ne $expectedOutside) { return $false }
    foreach ($v in $samples) {
        if ([double]$v -lt $minResponse - 0.000001 -or [double]$v -gt $maxResponse + 0.000001) { return $false }
    }
    $stats = $samples | Measure-Object -Minimum -Maximum -Average
    $culture = [System.Globalization.CultureInfo]::InvariantCulture
    try {
        $avg = [double]::Parse($row.average, $culture)
        $min = [double]::Parse($row.minimum, $culture)
        $max = [double]::Parse($row.maximum, $culture)
        $deviation = [double]::Parse($row.deviation_pct, $culture)
        $nominal = [double]::Parse($row.nominal_value, $culture)
        return ([math]::Abs($avg - $stats.Average) -lt 0.000001 -and
                [math]::Abs($min - $stats.Minimum) -lt 0.000001 -and
                [math]::Abs($max - $stats.Maximum) -lt 0.000001 -and
                [math]::Abs($deviation - (($avg - $nominal) / $nominal * 100)) -lt 0.000002)
    } catch { return $false }
}
try {
    $env:ANTSIM_RESULTS_DIR = "$Project\results"
    $scenarios = if ($Scenario -eq "all") { @("normal","fail_5v","fail_3v3","timeout","fail_both","unstable") } elseif ($Scenario -eq "required") { @("normal","fail_5v","fail_3v3","timeout") } else { @($Scenario) }
    foreach ($case in $scenarios) {
        Write-Host "`n===== SCENARIO: $case =====" -ForegroundColor Cyan
        $env:ANTSIM_SCENARIO = $case
        $csv = "$Project\results\$case.csv"
        # Remove only this scenario's stale CSV so a previous run cannot appear current.
        if (Test-Path $csv) { Remove-Item $csv -Force }
        $html = "$Project\results\$case.html"
        if (Test-Path $html) { Remove-Item $html -Force }
        Copy-Item "$Project\simulation\$case.yaml" "$Tap\simulation_instrument.yaml" -Force
        Push-Location $Tap
        try {
            & .\tap.exe run --non-interactive "$Project\test_plans\PowerSupplyTest.TapPlan" |
                Tee-Object -FilePath "$Project\results\$case.log"
            $code = $LASTEXITCODE
        } finally {
            Pop-Location
        }
        $rows = @()
        if (Test-Path $csv) { $rows = @(Import-Csv $csv) }
        $shutdown = @($rows | Where-Object { $_.step -eq "Disable PSU output" -and $_.step_result -eq "PASS" -and $_.measured_value -eq "0" })
        $inputGuard = @($rows | Where-Object { $_.step -eq "Validate DUT input voltage" -and $_.step_result -eq "PASS" -and [double]$_.measured_value -eq 12.0 -and [double]$_.lower_limit -eq 11.4 -and [double]$_.upper_limit -eq 12.6 })
        $initialOff = @($rows | Where-Object { $_.step -eq "Verify PSU off before configuration" -and $_.step_result -eq "PASS" -and $_.measured_value -eq "0" })
        $readback = @($rows | Where-Object { $_.step -eq "Set input voltage" -and $_.step_result -eq "PASS" -and [double]$_.measured_value -eq 12.0 -and [double]$_.lower_limit -eq 11.4 -and [double]$_.upper_limit -eq 12.6 })
        $inputGuardVerified = ($inputGuard.Count -eq 1 -and $initialOff.Count -eq 1 -and $readback.Count -eq 1)
        $wrongVerdicts = @($rows | Where-Object { $_.overall_result -ne $expectedVerdict[$case] })
        $m5 = @($rows | Where-Object { $_.step -eq "Measure 5 V" })
        $m33 = @($rows | Where-Object { $_.step -eq "Measure 3.3 V" })
        $expected5 = @{normal="PASS"; fail_5v="FAIL"; fail_3v3="PASS"; timeout="ERROR"; fail_both="FAIL"; unstable="FAIL"}
        $expected33 = @{normal="PASS"; fail_5v="PASS"; fail_3v3="FAIL"; timeout="NOT_RUN"; fail_both="FAIL"; unstable="PASS"}
        $measurementsVerified = ($m5.Count -eq 1 -and $m33.Count -eq 1 -and $m5[0].step_result -eq $expected5[$case] -and $m33[0].step_result -eq $expected33[$case])
        $range5 = @{normal=@(5.02,5.02); fail_5v=@(4.6,4.6); fail_3v3=@(5.02,5.02); timeout=@(0,0); fail_both=@(4.6,4.6); unstable=@(4.4,4.7)}
        $range33 = @{normal=@(3.31,3.31); fail_5v=@(3.31,3.31); fail_3v3=@(3.55,3.55); timeout=@(0,0); fail_both=@(3.55,3.55); unstable=@(3.2,3.4)}
        $count = if ($case -eq "timeout") { 0 } else { 10 }
        $outside5 = if ($expected5[$case] -eq "FAIL") { 10 } else { 0 }
        $outside33 = if ($expected33[$case] -eq "FAIL") { 10 } else { 0 }
        $samplesVerified = $false
        $retryVerified = $false
        if ($m5.Count -eq 1 -and $m33.Count -eq 1) {
            $bounds5 = $range5[$case]
            $bounds33 = $range33[$case]
            $samplesVerified = ((Test-RailSamples $m5[0] $count $bounds5[0] $bounds5[1] $outside5) -and
                                (Test-RailSamples $m33[0] $count $bounds33[0] $bounds33[1] $outside33))
            $retryVerified = ($case -ne "timeout" -or [int]$m5[0].retry_count -eq 1)
        }
        $runIds = @($rows | Select-Object -ExpandProperty run_id -Unique)
        $serials = @($rows | Select-Object -ExpandProperty serial_number -Unique)
        $reportsVerified = (Test-Path $html) -and $runIds.Count -eq 1 -and $serials.Count -eq 1 -and
                           -not [string]::IsNullOrWhiteSpace($runIds[0]) -and -not [string]::IsNullOrWhiteSpace($serials[0])
        if ($reportsVerified) {
            $reportsVerified = (Get-Content $html -Raw).Contains($runIds[0])
        }
        $checks += [pscustomobject]@{
            Scenario=$case
            ExitCode=$code
            Expected=$expectedCode[$case]
            CsvRows=$rows.Count
            InputGuardVerified=$inputGuardVerified
            ShutdownVerified=($shutdown.Count -eq 1)
            MeasurementsVerified=$measurementsVerified
            SamplesVerified=$samplesVerified
            RetryVerified=$retryVerified
            ReportsVerified=$reportsVerified
            Verified=($code -eq $expectedCode[$case] -and $rows.Count -eq 12 -and $inputGuardVerified -and $wrongVerdicts.Count -eq 0 -and $shutdown.Count -eq 1 -and $measurementsVerified -and $samplesVerified -and $retryVerified -and $reportsVerified)
        }
    }
} finally {
    if ($yamlExisted) {
        Copy-Item $savedYaml "$Tap\simulation_instrument.yaml" -Force
        Remove-Item $savedYaml -Force
    } else {
        Copy-Item "$Project\simulation\gui_scenarios.yaml" "$Tap\simulation_instrument.yaml" -Force
    }
    $env:ANTSIM_SCENARIO = $previousScenario
    $env:ANTSIM_RESULTS_DIR = $previousDir
}
$checks | Format-Table -AutoSize
$checks | Export-Csv -NoTypeInformation -Encoding UTF8 "$Project\results\verification_summary.csv"
if (@($checks | Where-Object { -not $_.Verified }).Count -gt 0) {
    throw "One or more scenario checks failed. Review the actual logs and CSV reports."
}
