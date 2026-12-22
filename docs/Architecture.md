# Architecture and test execution

The system separates orchestration, acquisition policy, numerical evaluation, device communication and reporting.

| Layer | Component | Responsibility |
|---|---|---|
| Orchestration | OpenTAP, PowerSupplyTest.TapPlan | Resource lifecycle, properties, verdict |
| Test logic | PowerSupplyTest.py | Validate configuration, settling, repeated acquisition and cleanup |
| Evaluation | measurement.py | Statistics, signed deviation and individual-sample acceptance |
| Instrument interface | drivers.py, ScpiInstrument, PythonVisa | SCPI queries, bounded read-only retries, state checks and VISA communication |
| Simulation and evidence | YAML, reporting.py, graphical_report.py | Device responses, timestamped CSV and HTML, logs |

## Test flow

```mermaid
flowchart TD
    A[Start and open resources] --> V[Validate settings and DUT input limits]
    V --> B[Identify instruments]
    V -. Input guard rejected .-> H
    B --> Q{Custom simulated DMM?}
    Q -->|Yes| R[Program and verify simulated rail responses]
    Q -->|No| P[Request and verify output OFF]
    R --> P
    P --> C[Set voltage/current and verify voltage readback within input limits]
    P -. Output still on .-> H
    R -. Configuration error .-> H
    C --> D[Enable and verify PSU output]
    D --> W[Wait configurable settling time]
    W --> E[Acquire N samples on 5 V and evaluate each]
    E --> F[Acquire N samples on 3.3 V and evaluate each]
    F --> G[Calculate PASS or FAIL]
    B -. Communication/configuration error .-> H[ERROR]
    C -. Error .-> H
    D -. Error .-> H
    E -. Error .-> H
    F -. Error .-> H
    G --> I[Finally: request PSU OFF]
    H --> I
    I --> J{OUTP? returns 0}
    J -->|Yes| K[Write CSV and HTML]
    J -->|No or communication failure| L[Record shutdown ERROR]
    L --> K
    K --> M[Publish overall verdict]
```

The input guard uses configurable inclusive bounds (default 11.4–12.6 V, an assumption), checks the requested and rounded setpoint, and prevents output enable when invalid. The verified initial OFF and the voltage readback check run before the enable command. The final OFF attempt remains independent of success or failure.

In this sequence FAIL does not prevent measurement of the other rail. Every sample must be within limits; the mean is only descriptive. Recognized query communication failures are retried up to the configured count, without retrying writes. A communication exception aborts further measurements and runs cleanup; skipped measurements are marked NOT_RUN. ERROR takes precedence over FAIL. Partial samples and retries are preserved. Report writing is performed after shutdown so the final verdict includes shutdown verification.

## Scenario selection

CLI: select one of the six standalone YAML files at a stable VISA address.

GUI: the combined YAML defines one stateful PSU and seven independent DMM
resources at separate SOCKET addresses. The OpenTAP DMM dropdown selects the
resource. The DMM identity is metadata for report naming and explicitly authorizes
the optional simulation-only commands for the custom device. The verdict
still comes solely from measured values and exceptions.

The custom resource on port 20007 stores two programmable rail responses.
OpenTAP sends SIM:VOLT:CH1 and SIM:VOLT:CH2 to this resource only,
then reads both through the same measurement queries used by the standard
scenarios. User-defined simulation responses and acceptance limits are
independent. The four required configurations remain intact, alongside two new standalone configurations (both rails outside limits and variable readings). Custom remains an optional seventh GUI scenario.

## Traceability

| Assessment requirement | Implemented in |
|---|---|
| Tools and SCPI/VISA | PythonVisa, ScpiInstrument, simulator |
| Voltage and current settings | PowerSupplyTest properties; driver readback |
| Additional input-voltage guard | MinInputVoltage/MaxInputVoltage; setpoint and readback validation; initial OFF verification |
| 5 V and 3.3 V comparison | PowerSupplyTest measurement loop |
| Four required scenarios | simulation/*.yaml |
| Additional custom scenario | simulation/gui_scenarios.yaml; custom properties and simulator-only driver commands |
| Configurable VISA/timeout | OpenTAP bench, config/Instruments.xml |
| Safe shutdown | finally and OUTP? verification |
| Reporting | reporting.py, graphical_report.py, results/ |
| Repeated acquisition, statistics and deviation | SampleCount, measurement.py |
| Settling and retry | SettlingTime, RetryCount, QueryPolicy |
| DUT serial traceability | SerialNumber, paired CSV/HTML files |
| Both-rail failure and unstable response | fail_both.yaml, unstable.yaml and combined GUI configuration |
| Reuse with real devices | driver layer separated from test policy |
