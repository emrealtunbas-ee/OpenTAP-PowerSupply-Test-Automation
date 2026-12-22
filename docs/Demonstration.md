# Live demonstration checklist

1. Open the repository in VS Code. Explain the source modules, the
   bench configuration and simulator YAML structure.
2. Start the editor with Open_GUI.cmd. Explain the test plan, DMM scenario
   selector and editable settings. Keep the log panel visible.
3. Select DMM, run the plan and inspect the 5 V / 3.3 V measurements.
   Confirm the output shutdown readback.
4. Select DMM - Fail 5V, DMM - Fail 3V3 and DMM - Timeout; demonstrate FAIL, FAIL and ERROR.
   In the timeout case, identify the missing response, the 2-second
   I/O timeout per attempt, bounded retry, NOT_RUN and confirmed shutdown.
5. Select DMM - Custom Scenario; enter 4.600 V and 3.300 V under Custom scenario and demonstrate FAIL. Change the 5 V response to 5.000 V and demonstrate PASS with unchanged limits. The captured custom runs used 4.600/3.550 V (both FAIL) and 5.000/3.300 V (PASS).
6. Select DMM - Fail Both and verify that both rails are FAIL. Select DMM -
   Unstable and inspect the varying samples and limits in the graphical report.
7. Enter a second DUT serial number and run a normal test; inspect the distinct
   CSV and HTML filename. Open results/gui/ and compare averages, min/max,
   deviation and sample counts. Open the HTML in a local browser.
8. Change the 5 V lower limit to 5.10 V with the normal DMM. Explain why the
   verdict changes to FAIL without changing Python or YAML. Restore 4.75 V.
9. Explain the difference between SCPI (commands), VISA (communication
   interface) and PyVISA-sim (virtual device backend).
10. With the normal DMM and default DUT input bounds 11.4–12.6 V, set
    PSU output voltage to 8 V; run and expect ERROR, an increase-voltage
    message, both rails NOT_RUN and output OFF confirmed. Repeat for 20 V
    and the decrease-voltage message. Test the inclusive 11.4 and 12.6 V
    boundaries, which can proceed to measurement. Restore 12 V. These
    bounds are an assumed test policy, not verified physical DUT ratings.
11. Restore normal DMM, default input and output limits and acquisition settings, serial SIM-DUT-001 and custom outputs 5.000/3.300 V; save the plan. Show regression
   evidence and acknowledge the independent DMM responses and the
   limits of software-only shutdown verification.

## Talking points

- The input guard is independent of simulated rail responses; the output must be verified OFF before setting the PSU, and the readback must be in range before enabling.
- An output is not assumed valid merely because a SCPI write succeeds:
  voltage/current and output state are queried back.
- All samples must pass; an average within limits does not hide a failing sample.
- The measurement status comes from inclusive numerical bounds, not from
  the scenario label.
- Driver and test policy are independent; actual instruments may use
  model-specific SCPI syntax.
- The error handler preserves the original measurement error and records
  any additional cleanup failure as its own row.
