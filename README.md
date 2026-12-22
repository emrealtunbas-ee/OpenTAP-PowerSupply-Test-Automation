# OpenTAP — Power Supply Test Automation

**Technical assessment · Emre Altunbaş · December 2026**

An automated functional test for a simulated 12 V DC input power-supply DUT with 5 V and 3.3 V output rails. The test communicates with virtual instruments using SCPI over VISA, evaluates measurements against configurable limits, records the evidence and verifies safe shutdown.

## Revision: input-voltage guard (22 December 2026)

The **Power supply** group now shows **PSU output voltage**, **DUT input lower
limit** and **DUT input upper limit**, in addition to current limit. The
default input interval is **11.4–12.6 V (12 V ±5%)**, an explicitly chosen
simulation/test-policy assumption; the assessment does not specify a DUT
input tolerance or hardware rating. The limits are editable independently
of the output-rail acceptance limits. The original internal InputVoltage
property remains compatible with saved plans.

Before enabling the output, the step rejects non-finite, out-of-capacity,
reversed or out-of-limit input settings, including the 1 mV rounded setpoint.
It verifies the PSU is OFF before programming it and checks voltage readback
against the input bounds. Rejection gives ERROR/NOT_RUN, a useful message,
and an attempted verified shutdown. For example, 8 or 20 V with the default
bounds is rejected; 11.4, 12 and 12.6 V can proceed to the ordinary rail tests.
This software-only guard does not model electrical DUT behavior or provide
independent hardware protection.

**35 Python-layer tests passed (including 10 new guard tests); 1 optional
direct PyVISA-sim test skipped because the dependency is absent in the review
environment.** The updated Windows CLI and GUI were exercised successfully on
22 December. The four captured 16 V rejections (normal and custom resources)
proved the overvoltage guard in the simulator; additional boundary,
undervoltage, rounding and readback-failure checks were exercised with fake
instruments. This does not establish a physical DUT rating or hardware safety.

## Current verification highlights (22 December 2026)

All six file-based scenarios were verified with the updated source and saved
default plan. Every field in the automatic verification summary is True,
including InputGuardVerified and ShutdownVerified. The current evidence
contains **17 CSV/HTML pairs (6 CLI + 11 GUI), 220 acquired DUT voltage
samples and 17 successful simulated final OFF readbacks**. Four GUI runs
requested 16 V and correctly returned ERROR without enabling output or
measuring either rail. Custom at 12 V returned PASS.

| Case | Mean 5 V (V) | Mean 3.3 V (V) | Actual verdict |
|---|---:|---:|---|
| Normal | 5.020 | 3.310 | PASS |
| Fail 5 V | 4.600 | 3.310 | FAIL |
| Fail 3.3 V | 5.020 | 3.550 | FAIL |
| Timeout | No response | NOT_RUN | ERROR |
| Both outputs fail | 4.600 | 3.550 | FAIL |
| Unstable response | 4.5416 | 3.3316 | FAIL |
| GUI 16 V request (4 runs) | NOT_RUN | NOT_RUN | ERROR |
| GUI custom 12 V | 5.000 | 3.300 | PASS |

See [current regression summary](results/verification_summary.csv),
[full evidence index](results/README.md), and
[requirements verification](docs/Verification.md). All raw samples, statistics,
limits, run IDs and HTML contents were independently cross-checked.

## Historical verification highlights (before input guard)

The previous assessment implementation was run on Windows with OpenTAP
9.35.3 on **21 December 2026**. All four required scenarios, both additional
file-based scenarios and both custom-input demonstrations produced their
expected verdicts. The repository contains **11 real CSV/HTML report pairs**
(6 CLI regression runs and 5 GUI runs), with successful simulated PSU shutdown
verification in every run.

| Case | Mean 5 V (V) | Mean 3.3 V (V) | Actual verdict |
|---|---:|---:|---|
| Normal | 5.020 | 3.310 | PASS |
| Fail 5 V | 4.600 | 3.310 | FAIL |
| Fail 3.3 V | 5.020 | 3.550 | FAIL |
| Timeout | No response | NOT_RUN | ERROR |
| Both outputs fail | 4.600 | 3.550 | FAIL |
| Unstable response | 4.5069 | 3.2691 | FAIL |
| Custom A (SIM-DUT-001) | 4.600 | 3.550 | FAIL |
| Custom B (SIM-DUT-002) | 5.000 | 3.300 | PASS |

FAIL and ERROR are the expected **DUT test verdicts** for the injected faults;
the regression check therefore succeeded for all six file-based cases.
See [baseline verification summary](results/baseline_20261221/verification_summary.csv),
[evidence index](results/baseline_20261221/README.md) and [requirements verification](docs/Verification.md).

![Actual 10-sample traces from the unstable case, with in-limit and out-of-limit readings](docs/images/unstable-measurements.png)

This historical preview (21 December, pre-interlock) is generated directly from the captured [unstable CSV](results/baseline_20261221/unstable.csv).
Download/open the matching [HTML report](results/baseline_20261221/unstable.html) locally for the
standalone graphical report and complete execution table.

## Quick start (existing Windows installation)

1. Close all Test Automation / OpenTAP editor sessions.
2. Right-click **Setup_GUI.cmd → Run as administrator**. It backs up the existing OpenTAP settings, deploys the Python step, and installs the combined GUI simulation configuration. It does not run tests.
3. Double-click **Open_GUI.cmd**. Keysight Test Automation opens the project TapPlan. If the editor is already running, close it first so the new modules and environment are loaded.
4. Click **Power Supply Test**, enter a DUT serial number and select a DMM under **Instruments → Measurement scenario (DMM)**. Adjust the Measurement settings if needed. Press the green Run button when ready. Open the CSV and HTML report paths from the Log panel or results/gui/.
5. For the new guard, try 8 V and 20 V with the standard DMM and default 11.4–12.6 V bounds. Expect ERROR, NOT_RUN for both rails, and confirmed OFF. Then restore 12 V. Before final regression, restore the default DMM and parameters (including input bounds), save the plan, close the editor, and run **Run_Regression.cmd** as administrator. The regression runs six file-based cases by default (the four required cases plus both-rail failure and unstable voltage), verifies actual measurements, statistics, retries, shutdown and report creation, and restores the active simulator file.

The installer changes the local OpenTAP bench and one simulator file; use a dedicated assessment installation if possible. Backups are placed in the local application data folder. No project files are uploaded by these scripts.

## Test specification

| Parameter | Default | Lower limit | Upper limit |
|---|---:|---:|---:|
| DUT input / PSU output | 12.000 V | 11.400 V | 12.600 V |
| PSU current limit | 0.500 A | — | — |
| 5 V rail | 5.000 V | 4.750 V | 5.250 V |
| 3.3 V rail | 3.300 V | 3.135 V | 3.465 V |

The DUT input interval is an assumed, configurable test guard, separate from the PSU simulator capability (0–30 V). It is not a specified physical device limit. All acceptance intervals are inclusive. PASS requires every requested sample on both rails to be within its limits; FAIL means at least one valid measurement is outside its interval; ERROR means configuration, communication, measurement, reporting or shutdown verification failed. No verdict is assigned from a scenario name.

## Graphical scenario selection

| DMM resource | VISA socket port | 5 V response | 3.3 V response | Expected verdict |
|---|---:|---:|---:|---|
| DMM | 20003 | 5.020 V | 3.310 V | PASS |
| DMM - Fail 5V | 20004 | 4.600 V | 3.310 V | FAIL |
| DMM - Fail 3V3 | 20005 | 5.020 V | 3.550 V | FAIL |
| DMM - Timeout | 20006 | no response | not run | ERROR |
| DMM - Custom Scenario | 20007 | user-defined | user-defined | PASS or FAIL |
| DMM - Fail Both | 20008 | 4.600 V | 3.550 V | FAIL (both) |
| DMM - Unstable | 20009 | random 4.400–4.700 V | random 3.200–3.400 V | FAIL (5 V) |

PSU uses port 20002. GUI cases are presented as separate DMM resources defined in simulation/gui_scenarios.yaml, so selecting a resource changes the simulation configuration, not the Python algorithm or acceptance rules. The CLI regression uses six separate YAML files and the same saved default DMM resource at port 20003. Its scenario selection changes only the simulator file.

### Custom scenario (optional extension)

Select **DMM - Custom Scenario** and edit **Custom scenario → Simulated 5 V output**
and **Simulated 3.3 V output**. Defaults are 5.000 V and 3.300 V; accepted simulation
settings range from -30 to +30 V, with 1 mV resolution. The values are ignored
for all other scenarios. The test sends simulation-only SCPI setters
to the verified ANTSim DMM-CUSTOM resource, queries back the configured voltage,
then performs the ordinary measurement and numeric limit comparison. Custom
runs record the two simulator configuration operations as separate CSV rows.

| Custom 5 V | Custom 3.3 V | Expected result with default limits |
|---:|---:|---|
| 5.000 V | 3.300 V | PASS |
| 4.600 V | 3.300 V | FAIL (5 V) |
| 5.000 V | 3.550 V | FAIL (3.3 V) |
| 4.600 V | 3.550 V | FAIL (both) |

Files are named `custom_<serial>_<run_id>.csv` (with a matching .html report),
and their scenario column is `custom`. The four required CLI cases are
preserved; custom is an additional interactive demonstration.

### Advanced measurement settings

| Setting | Default | Valid range / behavior |
|---|---:|---|
| Samples per output | 10 | 1–100 actual SCPI queries per rail |
| Settling time | 0.5 s | 0–10 s after verified output enable |
| Query retries | 1 | 0–3 additional attempts per recognized communication/query error |
| Serial number | SIM-DUT-001 | DUT identifier; 1–80 printable characters |

The CSV records the arithmetic mean, minimum, maximum, number of samples,
raw sample values, count outside limits, and signed mean deviation
`(mean - nominal) / nominal × 100` in percent. Limits are evaluated against
**every sample**, not merely the average; an average within limits cannot
hide an out-of-limit sample. A partially completed measurement is ERROR
and preserves any samples already acquired. On transport timeout the code
retries recognized read/query failures only; no SCPI writes are retried
automatically (in particular OUTP 1). With the default 2-second I/O timeout
and one retry, a permanently missing measurement response takes roughly
4 seconds plus settling and overhead.

The unstable DMM uses PyVISA-sim RANDOM responses. Its 5 V values are
deliberately below the lower limit and the 3.3 V values stay inside their
default limits, so fluctuations are visible but the expected default
verdict is stable. This is variability of simulated readings, not a real
ripple or oscillation model. Each completed run emits a standalone
HTML report with per-rail plots, acceptance bands, statistics, retry
details and shutdown status. Open it locally in any modern browser.

The simulation explicitly models PSU setpoint and output state. DMM responses are independent of the PSU, as permitted by the assessment; the project is not a circuit simulator.

## Architecture and implementation

```mermaid
flowchart TD
    UI[Test Automation GUI / OpenTAP CLI] --> Plan[PowerSupplyTest.TapPlan]
    Plan --> Logic[PowerSupplyTest.py]
    Logic --> Drivers[drivers.py]
    Logic --> Reports[reporting.py]
    Logic --> Stats[measurement.py]
    Reports --> Evidence[CSV and HTML reports with run IDs]
    Drivers --> Resource[OpenTAP ScpiInstrument]
    Resource --> Visa[PythonVisa]
    Visa --> Sim[PyVISA-sim]
    Sim --> PSU[Stateful virtual PSU]
    Sim --> DMM[Virtual DMM scenarios]
```

Read [architecture and execution flow](docs/Architecture.md) and [SCPI command reference](docs/SCPI_Commands.md) for the technical design. The composite OpenTAP test step preserves a single try/finally cleanup scope; each logical operation is separately identified and recorded in its CSV and HTML.

## Configuration through OpenTAP

Select the Power Supply Test step. Edit PSU output voltage, DUT input lower/upper limits, current limit, 5 V and 3.3 V acceptance limits, sample count, settling, query retries and DUT serial number in the right panel without changing any source code. Resource configuration (VISA address and I/O timeout) is available through the Instruments area / bench settings. Defaults are 2000 ms and `TCPIP0::localhost::<port>::SOCKET`. The PythonVisa settings use `LoadFirst=true` and `./simulation_instrument.yaml@sim`. Each YAML TCPIP SOCKET declares LF message termination. To add a file-based fault case, copy a standalone YAML definition, change DMM response values or omit a response for a timeout, and keep the two VISA addresses unchanged. No test algorithm or limit change is needed.

A missing DMM measurement response produces a VISA timeout; retries are bounded and recorded. Even after FAIL or ERROR, the finally block attempts OUTP 0, reads OUTP? and requires the returned value to be 0. A shutdown-verification failure is separately marked ERROR.

## Reproducible environment

| Tool | Version used for the validated setup |
|---|---|
| OpenTAP | 9.35.3 |
| OpenTAP Python plugin | 3.2.2 |
| OpenTAP PythonVisa | 0.1.0-beta.25+4501b527 |
| Python x64 | 3.12.10 |
| PyVISA | 1.16.2 |
| PyVISA-py | 0.8.1 |
| PyVISA-sim | 0.7.1 |
| .NET runtime / build SDK | 9 / 10.0.405 |
| Git | 2.56.1 |

The Keysight Test Automation Developer System Community editor is optional for CLI testing, but recommended for live demonstration.

### New computer installation

1. Install OpenTAP x64 with its Python plugin from https://doc.opentap.io/ and the Keysight Developer System Community editor from https://www.keysight.com/find/tapinstall. Install Python 3.12 x64, Git and a compatible .NET SDK.
2. In a PowerShell terminal in the project folder install the pinned Python dependencies:

       py -3.12 -m pip install -r requirements.txt

3. In an administrator PowerShell session in the OpenTAP installation directory (typically `C:\Program Files\OpenTAP`), set the Python installation folder and library to the actual Python 3.12 paths. The installed Python location can be discovered with the first command below:

       py -3.12 -c "import sys; print(sys.base_prefix)"
       .\tap.exe python set-path "<Python 3.12 folder>"
       .\tap.exe python set-lib-path "<Python 3.12 folder>\python312.dll"

4. Install the official PythonVisa plugin. It was built from https://github.com/opentap/PythonVisa, commit 4501b527. In a separate working folder:

       git clone https://github.com/opentap/PythonVisa.git
       cd PythonVisa
       git checkout 4501b527
       dotnet build -c Release
       .\bin\tap.exe package create -v --project-directory . .\package.xml

   Use the main OpenTAP installation's tap.exe (not the temporary build directory) in an administrator PowerShell session to install the resulting local TapPackage. The Python dependencies were installed in step 2; verify the package has been installed:

       .\tap.exe package install "<absolute path to PythonVisa.TapPackage>"
       .\tap.exe package list --installed

5. Run Setup_GUI.cmd as administrator and then Open_GUI.cmd. The setup copies the project source and eight resource configurations into the OpenTAP installation, so no hard-coded candidate-specific file path is needed. Custom locations are supported by the -Tap parameter of the PowerShell scripts.

During development, the upstream PythonVisa sample `test_files/idn.TapPlan` was examined and executed successfully; it returned `SCPI,MOCK,VERSION_1.0` from the virtual instrument. The project also includes its own two-instrument smoke test.

For a direct simulator smoke check, run `py -3.12 scripts/verify_sim.py` from the project root. To exercise OpenTAP with the included normal bench, run the `InstrumentCheck.TapPlan` in the editor or from the OpenTAP installation directory using `tap.exe run --non-interactive "<absolute path to InstrumentCheck.TapPlan>"`. The complete Windows regression is described in Quick start.

## Evidence and reporting

Each CSV row contains a local timestamp with timezone, scenario, operation, value, unit, inclusive limits where applicable, step verdict, overall verdict, error details, a unique run identifier, DUT serial and acquisition settings. Measurement rows additionally include statistics, raw samples and signed deviation; each operation lists any query retries. Not-executed measurements are marked NOT_RUN. The GUI identifies the case from the selected DMM's IDN response; CLI runs use the selected configuration name. This label is only metadata, not a verdict.

- results/gui/ : a unique CSV and HTML pair per GUI run, named by scenario, DUT serial and run ID when launched via Open_GUI.cmd.
- results/normal.csv, fail_5v.csv, fail_3v3.csv, timeout.csv, fail_both.csv, unstable.csv (and matching HTML files): latest CLI regression evidence after execution.
- results/verification_summary.csv : independent checks against expected verdict, measurement statistics, shutdown, retries and paired reports.
- results/*.log : OpenTAP execution logs.

The [current results](results/README.md) contain the actual updated Windows runs of 22 December, including the InputGuardVerified regression column. The [archived baseline](results/baseline_20261221/README.md) preserves the actual 21 December pre-interlock reports separately. All six CLI checks succeeded in each revision. Across the two revisions, 28 unique CSV/HTML pairs and 420 acquired DUT voltage samples are retained. CSV and HTML contents are unchanged; only current CLI log encoding and machine-specific root paths were normalized/redacted for Git review. GUI launches outside Open_GUI.cmd use the configured report directory or the user's Documents/Antsis-TestResults folder.

## Repository structure

| Path | Purpose |
|---|---|
| test_plans/ | Main and instrument smoke-test TapPlans |
| simulation/ | Standalone YAML cases and combined GUI simulation |
| config/ | Portable OpenTAP bench settings and PythonVisa configuration |
| src/AntsisSteps/ | OpenTAP test logic, device drivers, statistics, CSV and graphical HTML reporting |
| scripts/ | Setup, launch, regression and simulator diagnostic |
| results/ | Genuine evidence and generated GUI reports |
| docs/ | Architecture, command reference, demonstration instructions |
| tests/ | Python unit tests with fake instruments and optional direct simulator check |

### Python unit checks (optional)

    py -3.12 -m unittest discover -s tests -v

The test logic checks use fake instruments. The optional direct PyVISA-sim check verifies custom YAML responses when dependencies are installed; neither replaces the actual OpenTAP regression.

## Limitations and safety

- No physical DUT, electrical load, ripple or cross-regulation model is implemented. The input guard is a software policy with assumed default limits, not proof of hardware voltage safety.
- DMM channel syntax represents a virtual two-channel device; actual SCPI dialects may differ. SIM:VOLT commands are simulation-only and are never issued to the other DMMs.
- Shutdown is attempted and verified after the test step begins. An OpenTAP resource-open failure can occur before Run; the project issues no output-enable command in that case. A disconnected real instrument cannot be proven safe by software alone.
- CLI regression requires the default saved plan; GUI trials with modified limits may deliberately produce different verdicts. Restore defaults before running the six-case suite. To run only the four required cases, use `scripts/RunScenarios.ps1 -Scenario required` from PowerShell.
- A transient delayed device response could be unsafe to retry on real hardware; validate synchronization with real instruments. The implementation only retries recognized query failures, with a bounded attempt count. Resource-open errors occur before the test step and are not retried here.
- The Python unit tests verify logic with fake instruments; actual Windows integration of the updated input guard is evidenced by six CLI runs and eleven GUI runs. The archive documents four 16 V rejection runs. Undervoltage, boundary and readback-mismatch guard paths were covered by unit tests rather than captured Windows reports. The shutdown-failure branch is unit-tested with an injected fake device; no shutdown failure occurred during the real simulator runs. Installation on a second clean Windows computer has not been independently repeated; the setup steps document the validated environment.

## Troubleshooting observed during setup

- If `tap` is not recognized, run `tap.exe` from the OpenTAP installation
  directory or supply its absolute path.
- PythonVisa was not found by package name in the initial repository search;
  the local upstream build and package installation described above resolved it.
- `list_resources()` can omit SOCKET resources because of its default search
  pattern. Use `rm.list_resources('?*')` to list all simulated resources.
- The editor showed an "Invalid VISA address format" marker for simulated
  TCPIP SOCKET addresses in Bench Settings, but the same addresses successfully
  opened and communicated in the actual Test Automation and CLI runs.
  The cause of the editor-side warning was not independently established.
  Check the PythonVisa backend, simulator file and a real test run before
  changing valid simulator addresses or installing another VISA provider.

## References

- OpenTAP documentation: https://doc.opentap.io/
- Python plugin: https://doc.opentap.io/OpenTap.Python/
- PythonVisa: https://github.com/opentap/PythonVisa
- PyVISA-sim definitions: https://pyvisa.readthedocs.io/projects/pyvisa-sim/en/latest/definitions.html
