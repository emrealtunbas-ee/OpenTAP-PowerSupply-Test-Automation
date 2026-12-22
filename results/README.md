# Captured test evidence — current input-guard revision

**Date:** 22 December 2026 (UTC+03:00)  
**Runtime:** OpenTAP 9.35.3, PythonVisa and PyVISA-sim on Windows  
**Default acquisition:** 12 V PSU output, 11.4–12.6 V assumed DUT input
guard, 500 mA limit, 10 samples per rail, 0.5 s settling time, one additional
query attempt, 2 s I/O timeout.

The 17 CSV/HTML pairs below are actual captured results from the updated
implementation: six CLI regression runs and 11 GUI runs. All 17 record a
successful final simulated OFF readback. The 220 acquired DUT voltage samples
were independently checked against their reported statistics and tolerances;
all HTML reports reproduced from the captured CSV data. All run IDs are
unique (including the 11 archived baseline pairs).

## Automated regression — 6/6 verified

The [verification summary](verification_summary.csv) records actual and
expected exit codes, 12 CSV operation rows, the new InputGuardVerified flag,
shutdown, measured verdicts, raw samples, retries, paired reports and final
verification. Every verification flag is True for every scenario.
Expected FAIL and ERROR are successful scenario checks.

| Scenario | Mean 5 V (V) | Mean 3.3 V (V) | Overall | CLI exit code | Evidence |
|---|---:|---:|---|---:|---|
| normal | 5.02 | 3.31 | PASS | 0 | [CSV](normal.csv) · [HTML](normal.html) · [log](normal.log) |
| fail_5v | 4.6 | 3.31 | FAIL | 30 | [CSV](fail_5v.csv) · [HTML](fail_5v.html) · [log](fail_5v.log) |
| fail_3v3 | 5.02 | 3.55 | FAIL | 30 | [CSV](fail_3v3.csv) · [HTML](fail_3v3.html) · [log](fail_3v3.log) |
| timeout | ERROR | NOT_RUN | ERROR | 50 | [CSV](timeout.csv) · [HTML](timeout.html) · [log](timeout.log) |
| fail_both | 4.6 | 3.55 | FAIL | 30 | [CSV](fail_both.csv) · [HTML](fail_both.html) · [log](fail_both.log) |
| unstable | 4.5416 | 3.3316 | FAIL | 30 | [CSV](unstable.csv) · [HTML](unstable.html) · [log](unstable.log) |

The normal run verifies the input and initial output-off state before voltage
configuration and enable. Timeout records one retry, ERROR for the first
rail, NOT_RUN for the second rail and confirmed OFF. Unstable values are
synthetic variations, not physical ripple measurements.

## Graphical editor — 11 captured runs

All GUI runs use serial SIM-DUT-001 and the default input guard bounds.
Four runs deliberately requested 16 V, including two normal-resource and
two custom-resource runs. All four record the requested 16 V, upper-limit
rejection, ERROR, both rails NOT_RUN, no output-enable operation and confirmed
OFF. The 12 V custom run then passed.

| Time (local) | Scenario | Requested PSU (V) | Input guard | Mean 5 V (V) | Mean 3.3 V (V) | Overall | Evidence |
|---|---|---:|---|---:|---:|---|---|
| 10:16:30 | normal | 16.0 | ERROR | NOT_RUN | NOT_RUN | ERROR | [CSV](gui/normal_SIM-DUT-001_20261222_101630_723641_5cb9afe5.csv) · [HTML](gui/normal_SIM-DUT-001_20261222_101630_723641_5cb9afe5.html) |
| 10:16:39 | normal | 12.0 | PASS | 5.02 | 3.31 | PASS | [CSV](gui/normal_SIM-DUT-001_20261222_101639_539204_96b96fad.csv) · [HTML](gui/normal_SIM-DUT-001_20261222_101639_539204_96b96fad.html) |
| 10:16:48 | fail_5v | 12.0 | PASS | 4.6 | 3.31 | FAIL | [CSV](gui/fail_5v_SIM-DUT-001_20261222_101648_918232_988fa958.csv) · [HTML](gui/fail_5v_SIM-DUT-001_20261222_101648_918232_988fa958.html) |
| 10:16:53 | fail_3v3 | 12.0 | PASS | 5.02 | 3.55 | FAIL | [CSV](gui/fail_3v3_SIM-DUT-001_20261222_101653_574389_f858931c.csv) · [HTML](gui/fail_3v3_SIM-DUT-001_20261222_101653_574389_f858931c.html) |
| 10:16:57 | timeout | 12.0 | PASS | ERROR | NOT_RUN | ERROR | [CSV](gui/timeout_SIM-DUT-001_20261222_101701_904123_49c0f06c.csv) · [HTML](gui/timeout_SIM-DUT-001_20261222_101701_904123_49c0f06c.html) |
| 10:17:25 | unstable | 12.0 | PASS | 4.5482 | 3.3261 | FAIL | [CSV](gui/unstable_SIM-DUT-001_20261222_101726_281364_69bf3194.csv) · [HTML](gui/unstable_SIM-DUT-001_20261222_101726_281364_69bf3194.html) |
| 10:17:30 | normal | 12.0 | PASS | 5.02 | 3.31 | PASS | [CSV](gui/normal_SIM-DUT-001_20261222_101731_097868_c90909f5.csv) · [HTML](gui/normal_SIM-DUT-001_20261222_101731_097868_c90909f5.html) |
| 10:18:05 | normal | 16.0 | ERROR | NOT_RUN | NOT_RUN | ERROR | [CSV](gui/normal_SIM-DUT-001_20261222_101805_773491_79c0e1d0.csv) · [HTML](gui/normal_SIM-DUT-001_20261222_101805_773491_79c0e1d0.html) |
| 10:19:08 | custom | 16.0 | ERROR | NOT_RUN | NOT_RUN | ERROR | [CSV](gui/custom_SIM-DUT-001_20261222_101908_435127_2a406d26.csv) · [HTML](gui/custom_SIM-DUT-001_20261222_101908_435127_2a406d26.html) |
| 10:19:14 | custom | 16.0 | ERROR | NOT_RUN | NOT_RUN | ERROR | [CSV](gui/custom_SIM-DUT-001_20261222_101914_042735_9836654a.csv) · [HTML](gui/custom_SIM-DUT-001_20261222_101914_042735_9836654a.html) |
| 10:19:26 | custom | 12.0 | PASS | 5.0 | 3.3 | PASS | [CSV](gui/custom_SIM-DUT-001_20261222_101927_021818_7ff466cc.csv) · [HTML](gui/custom_SIM-DUT-001_20261222_101927_021818_7ff466cc.html) |

The lower-bound, upper-bound, undervoltage, rounding and readback mismatch
cases were covered in Python tests with fake instruments; separate Windows
reports of these cases were not included in this archive. The captured GUI
overvoltage evidence is 16 V (not an invented 20 V case).

Open the standalone HTML files from a local clone/download. GitHub may
display HTML source rather than the rendered page. CSV and HTML contents are
preserved exactly from the supplied archive. CLI logs are normalized from
UTF-16 to UTF-8 and the machine-specific project root is redacted for review.

## Historical evidence — 21 December

The [baseline index](baseline_20261221/README.md) contains 11 additional
report pairs, 200 voltage samples, six logs and the prior regression summary.
These records precede the input guard and are not evidence of its operation.
Across both revisions, 28 unique report pairs, 420 acquired DUT voltage
samples and 28 successful simulated final OFF readbacks are retained.

See [verification and traceability](../docs/Verification.md) for scope and
current verification status.
