# Verification and assessment traceability

## Current revision — validated Windows simulation (22 December 2026)

- 35 Python-layer fake-instrument tests passed; 1 optional direct PyVISA-sim
  check skipped because PyVISA-sim is not installed in this environment.
- Ten new test methods cover 8 V and 20 V rejection, inclusive 11.4/12.6 V
  boundaries, configurable limits, invalid limits, nonfinite/out-of-capacity
  input, 1 mV rounding at a boundary, out-of-window voltage readback,
  initial OFF before programming, and failure to confirm initial OFF.
- Rejected configurations never issue OUTP 1 and record both measurements
  NOT_RUN. Cleanup remains attempted, with its own verdict. Regression now
  verifies the input-guard, initial-OFF and voltage-readback rows.
- Default 11.4–12.6 V is an assumed configurable test interval, not a
  DUT rating specified by Antsis or verified on physical hardware.
- **Updated Windows CLI regression verified:** 6/6 scenarios, actual codes
  0/30/30/50/30/30 in regression order, 12 operation rows per run; every
  verification flag is True, including InputGuardVerified.
- **Updated GUI:** 11 captured runs, including four 16 V requests rejected
  at the validation step (two normal and two custom resources), both rails
  NOT_RUN, no output-enable operation logged, and final OFF verified.
  The other runs include normal, individual-rail failures, timeout,
  unstable and custom PASS at 12 V.
- **Evidence audit:** 17 current pairs, 220 acquired samples, 17 confirmed
  final simulated OFF readbacks. All CSV-derived HTML content reproduced
  exactly (ignoring platform line endings). Combined with 11 historical
  pairs, all 28 run IDs are unique, all 420 sample values were checked, and
  all 28 final OFF readbacks passed. See [current results](../results/README.md).
- Current source, config, YAML, scripts and unit tests match the distributed
  input-guard revision; the saved plan was verified at all defaults. No
  runtime source changes were made during final review. The archived 16 V
  results prove simulator overvoltage rejection; no separate Windows report
  was provided for the 8 V, boundary or readback-mismatch cases. Those are
  covered by the fake-instrument tests.

## Historical verification snapshot (before input guard)

The previous implementation was exercised on the candidate's Windows computer on
21 December 2026 (UTC+03:00), using OpenTAP 9.35.3 and the documented
PythonVisa/PyVISA-sim environment.

- **Required file-based scenarios:** 4/4 matched expected outcomes.
- **Extended file-based regression:** 6/6 matched expected outcomes. The four
  mandatory cases are retained alongside the dual-fault and unstable cases.
- **Custom GUI scenario:** demonstrated FAIL with 4.600 V and 3.550 V,
  then PASS with 5.000 V and 3.300 V. Distinct serials SIM-DUT-001 and
  SIM-DUT-002 produced distinct reports.
- **Evidence:** 11 unique report pairs (6 CLI and 5 GUI), 200 acquired DUT
  voltage samples in completed measurements, and 11 successful simulated
  shutdown readbacks. See the [complete evidence index](../results/baseline_20261221/README.md).
- **Offline review:** raw samples, statistics, signed deviations, limits,
  per-step and overall verdicts, run IDs, timestamps, paired HTML contents
  and CSV/HTML report consistency were checked. The HTML content reproduced
  exactly from the captured CSV data and the tested report generator.
- **Unit checks:** 25 fake-instrument Python tests passed, including
  shutdown verification failure, timeout retry and recovery, individual
  limit failures, partially acquired measurements and custom response
  programming. The separate PyVISA-sim unit check was skipped in the
  review environment because the dependency was unavailable there;
  the actual Windows OpenTAP simulator runs above are separate evidence.

The simulator definitions are unchanged from the previous tested version. The updated runtime source and saved TapPlan now include the input guard and were exercised in the current Windows run. The plan is set to the default DMM,
voltage, current, acceptance limits, sample count, retry configuration,
settling time, serial and custom responses. The prior captured reports and logs are archived in results/baseline_20261221; their file contents are unchanged. The chart derives from genuine pre-interlock unstable measurements.

## Assessment requirements (current and baseline evidence)

| Requirement | Implementation | Evidence / status |
|---|---|---|
| 2–4: simulated 12 V input, 5 V / 3.3 V rails; OpenTAP, PythonVisa and PyVISA-sim | simulation/*.yaml, config/, documented tool versions | Current and baseline CLI logs and GUI results; implemented and exercised |
| 4: examine PythonVisa sample | Upstream test_files/idn.TapPlan, local InstrumentCheck.TapPlan | Upstream IDN result SCPI,MOCK,VERSION_1.0 during development; two-instrument identification smoke test during development |
| 4: configurable VISA and documented SCPI | config/Instruments.xml, config/PythonVisa.xml, [SCPI command reference](SCPI_Commands.md) | Bench resource addresses and 2 s timeout visible in editor; actual communication successful |
| 5.1: connect, identify, configure, enable, measure, evaluate, record, disable | PowerSupplyTest.py, drivers.py | Current valid-input runs record configuration and measurements or timeout; four invalid-input runs reject before enable; all 17 confirm final OFF |
| 5.2: specified inclusive voltage limits | 4.750–5.250 V and 3.135–3.465 V | Required normal/fault CSVs; boundary and single-outlier unit checks |
| Optional DUT input guard | PowerSupplyTest.py; PowerSupplyTest.TapPlan | Python guard tests passed; 6/6 CLI guard checks and four GUI 16 V rejections |
| 5.3: parameters configurable from OpenTAP without editing source | Test step properties and Bench Settings | GUI fields and saved PowerSupplyTest.TapPlan; custom GUI inputs and distinct DUT serials exercised |
| 5.4: separation of test policy from device communication | PowerSupplyTest.py, drivers.py, measurement.py, reporting modules | Separate modules; [architecture](Architecture.md) |
| 6: four required cases through simulation configuration | normal.yaml, fail_5v.yaml, fail_3v3.yaml, timeout.yaml at the same two VISA addresses | [current verification summary](../results/verification_summary.csv); one saved plan and unchanged Python sources per regression |
| 6: verdict derived from device responses | Query results, statistics, individual-sample numeric comparison; ERROR on exceptions | All report pairs; independent data check |
| 6.1: safe shutdown with separate shutdown-error reporting | finally, OUTP 0, OUTP?, separate ERROR row if verification fails | All 17 current simulator runs and 11 baseline runs confirm OFF; failure branch exercised in fake-instrument unit test |
| 7: complete test records | CSV fields include timestamp/timezone, scenario, operation, value/unit, limits, step and overall verdict, error details | All 28 current and historical CSVs verified; HTML mirrors recorded values; extra statistics and run metadata included |
| 8: deliverable files and README | TapPlans, Python modules, YAML, command list, results, [README](../README.md) | Prepared for Git repository submission; repository publication is a separate delivery step |
| 8: install on another computer | Pinned dependencies, upstream PythonVisa revision, documented setup and launch scripts | Validated on the candidate's Windows setup; independent fresh-machine setup not repeated |
| 11: live demonstration | [Demonstration checklist](Demonstration.md) | GUI normal, faults, timeout, unstable, custom and overvoltage demonstrations captured; interview demonstration pending |

## Known scope and limitations

- The DUT is a logical simulation; DMM replies are independent of PSU state,
  as allowed by the assessment. Random synthetic values are not measured
  real-circuit ripple, response time or load regulation.
- No physical instrument, independent machine installation or hardware-safe
  disconnect recovery was verified. Software cannot prove a disconnected
  physical supply is off.
- The failure-of-shutdown error path was checked with fake instruments, not
  observed in the captured successful shutdowns. Timeout recovery was
  checked in unit tests; the actual permanent timeout exhausted one retry
  and correctly returned ERROR.
- The GUI showed an address-format marker for the simulated VISA sockets;
  actual resource opens and SCPI communication succeeded. This was treated
  as a non-blocking editor validation warning, not presented as a proven
  underlying defect or as repaired.
- Result files capture the specific test conditions and time of execution.
  Repeated unstable cases produce different samples within the configured
  intervals. GUI test settings can intentionally change the verdict.
- Git repository delivery and reviewer access still need to be arranged.
