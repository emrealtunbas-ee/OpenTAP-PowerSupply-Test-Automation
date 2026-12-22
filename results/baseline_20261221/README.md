# Captured baseline test evidence (before input guard)

**Date:** 21 December 2026 (local time UTC+03:00)  
**Runtime:** OpenTAP 9.35.3, PythonVisa and PyVISA-sim on Windows  
**Default acquisition:** 12 V input, 500 mA limit, 10 samples per output, 0.5 s settling time, one additional query attempt, 2 s I/O timeout.

These runs precede the 22 December software input-guard revision. They are historical evidence, not validation of that revision.

The 11 CSV/HTML report pairs below are **actual captured test results**, not
manufactured examples. Six CLI runs and five GUI runs were completed on the
pre-interlock implementation. All 11 report pairs contain distinct run IDs and confirm
simulated PSU output disabled (readback 0). The 200 acquired DUT voltage
samples in completed measurements were independently checked against the
reported statistics and inclusive limits. No CSV or HTML content was altered
during submission preparation. CLI logs were converted from UTF-16 to UTF-8
for Git display; only the machine-specific root path was redacted.

## Automated regression: 6/6 verified

[Machine-readable verification summary](verification_summary.csv) records the
actual exit codes, measured statuses, sampling, retry, shutdown and report
checks. All verification flags are true. Expected FAIL and ERROR test
verdicts are **successful scenario checks**, not failed regression checks.

| Scenario | Mean 5 V (V) | Mean 3.3 V (V) | Overall | CLI exit code | Evidence |
|---|---:|---:|---|---:|---|
| normal | 5.02 | 3.31 | PASS | 0 | [CSV](normal.csv) · [HTML](normal.html) · [log](normal.log) |
| fail_5v | 4.6 | 3.31 | FAIL | 30 | [CSV](fail_5v.csv) · [HTML](fail_5v.html) · [log](fail_5v.log) |
| fail_3v3 | 5.02 | 3.55 | FAIL | 30 | [CSV](fail_3v3.csv) · [HTML](fail_3v3.html) · [log](fail_3v3.log) |
| timeout | No response | NOT_RUN | ERROR | 50 | [CSV](timeout.csv) · [HTML](timeout.html) · [log](timeout.log) |
| fail_both | 4.6 | 3.55 | FAIL | 30 | [CSV](fail_both.csv) · [HTML](fail_both.html) · [log](fail_both.log) |
| unstable | 4.5069 | 3.2691 | FAIL | 30 | [CSV](unstable.csv) · [HTML](unstable.html) · [log](unstable.log) |


The timeout report records one retry, error `VI_ERROR_TMO` for 5 V,
the 3.3 V measurement as NOT_RUN, and successful shutdown.
The unstable report records 5 V minimum 4.452 V / maximum 4.603 V (10 of 10
outside limits), and 3.3 V minimum 3.201 V / maximum 3.364 V (0 of 10 outside).
The varying readings are simulated data, not physical ripple measurements.

## Graphical editor demonstrations: 5 captured runs

| Time (local) | Scenario | DUT serial | Mean 5 V (V) | Mean 3.3 V (V) | Overall | Evidence |
|---|---|---|---:|---:|---|---|
| 17:00:25 | normal | SIM-DUT-001 | 5.02 | 3.31 | PASS | [CSV](gui/normal_SIM-DUT-001_20261221_170025_666627_6c5eae49.csv) · [HTML](gui/normal_SIM-DUT-001_20261221_170025_666627_6c5eae49.html) |
| 17:05:14 | normal | SIM-DUT-001 | 5.02 | 3.31 | PASS | [CSV](gui/normal_SIM-DUT-001_20261221_170515_416782_6dfda62a.csv) · [HTML](gui/normal_SIM-DUT-001_20261221_170515_416782_6dfda62a.html) |
| 17:05:47 | normal | SIM-DUT-001 | 5.02 | 3.31 | PASS | [CSV](gui/normal_SIM-DUT-001_20261221_170547_913714_439ac508.csv) · [HTML](gui/normal_SIM-DUT-001_20261221_170547_913714_439ac508.html) |
| 17:06:43 | custom | SIM-DUT-001 | 4.6 | 3.55 | FAIL | [CSV](gui/custom_SIM-DUT-001_20261221_170643_704796_7fb528f6.csv) · [HTML](gui/custom_SIM-DUT-001_20261221_170643_704796_7fb528f6.html) |
| 17:07:24 | custom | SIM-DUT-002 | 5.0 | 3.3 | PASS | [CSV](gui/custom_SIM-DUT-002_20261221_170724_675214_970f5158.csv) · [HTML](gui/custom_SIM-DUT-002_20261221_170724_675214_970f5158.html) |


The custom runs demonstrate opposite outcomes from the same test step
using only the configured simulator values: both FAIL at 4.600/3.550 V and
both PASS at 5.000/3.300 V. The two DUT serials and different run IDs
demonstrate distinct filenames. Three normal GUI passes are retained as
actual repeat runs rather than deleted to consolidate results.

Open any HTML report from a local clone/download; GitHub may show the source
rather than render HTML. The README preview is plotted from the original
unstable CSV. See [verification notes](../../docs/Verification.md) for scope
and remaining limitations.
