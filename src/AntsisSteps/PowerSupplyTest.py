"""OpenTAP test step with configurable limits, shutdown and CSV reporting."""
from opentap import *
from System import Double, String, Int32
import OpenTap
import math
import os
import time

from AntsisSteps.drivers import PowerSupply, Multimeter, QueryPolicy
from AntsisSteps.measurement import summarize
from AntsisSteps.reporting import now, scenario_from_dmm, write_report


@attribute(OpenTap.Display("Power Supply Test", "Automated DC power supply test", "Antsis"))
class PowerSupplyTest(TestStep):
    PSU = property(OpenTap.ScpiInstrument, None).add_attribute(
        OpenTap.Display("Power supply (PSU)", "DC source controlled through SCPI/VISA", "Instruments"))
    DMM = property(OpenTap.ScpiInstrument, None).add_attribute(
        OpenTap.Display("Measurement scenario (DMM)", "Select normal, fault, timeout or custom simulated DMM", "Instruments"))

    InputVoltage = property(Double, 12.0).add_attribute(
        OpenTap.Display("PSU output voltage", "Requested supply voltage at DUT input", "Power supply")).add_attribute(OpenTap.Unit("V"))
    MinInputVoltage = property(Double, 11.4).add_attribute(
        OpenTap.Display("DUT input lower limit", "Inclusive software guard; assessment assumption, not a hardware rating", "Power supply")).add_attribute(OpenTap.Unit("V"))
    MaxInputVoltage = property(Double, 12.6).add_attribute(
        OpenTap.Display("DUT input upper limit", "Inclusive software guard; assessment assumption, not a hardware rating", "Power supply")).add_attribute(OpenTap.Unit("V"))
    CurrentLimit = property(Double, 0.5).add_attribute(
        OpenTap.Display("Current limit", "PSU current limit", "Power supply")).add_attribute(OpenTap.Unit("A"))
    Min5V = property(Double, 4.75).add_attribute(
        OpenTap.Display("5 V lower limit", "Inclusive lower acceptance limit", "Output 5 V")).add_attribute(OpenTap.Unit("V"))
    Max5V = property(Double, 5.25).add_attribute(
        OpenTap.Display("5 V upper limit", "Inclusive upper acceptance limit", "Output 5 V")).add_attribute(OpenTap.Unit("V"))
    Min3V3 = property(Double, 3.135).add_attribute(
        OpenTap.Display("3.3 V lower limit", "Inclusive lower acceptance limit", "Output 3.3 V")).add_attribute(OpenTap.Unit("V"))
    Max3V3 = property(Double, 3.465).add_attribute(
        OpenTap.Display("3.3 V upper limit", "Inclusive upper acceptance limit", "Output 3.3 V")).add_attribute(OpenTap.Unit("V"))
    Custom5V = property(Double, 5.0).add_attribute(
        OpenTap.Display("Simulated 5 V output", "Applied only to DMM - Custom Scenario; -30 to +30 V, 1 mV resolution", "Custom scenario")).add_attribute(OpenTap.Unit("V"))
    Custom3V3 = property(Double, 3.3).add_attribute(
        OpenTap.Display("Simulated 3.3 V output", "Applied only to DMM - Custom Scenario; -30 to +30 V, 1 mV resolution", "Custom scenario")).add_attribute(OpenTap.Unit("V"))
    SampleCount = property(Int32, 10).add_attribute(
        OpenTap.Display("Samples per output", "Number of measurements per rail (1-100); every sample must meet its limits", "Measurement"))
    SettlingTime = property(Double, 0.5).add_attribute(
        OpenTap.Display("Settling time", "Wait after confirmed PSU output enable (0-10 seconds)", "Measurement")).add_attribute(OpenTap.Unit("s"))
    RetryCount = property(Int32, 1).add_attribute(
        OpenTap.Display("Query retries", "Additional attempts for recognized communication errors (0-3); writes are never retried", "Measurement"))
    SerialNumber = property(String, "SIM-DUT-001").add_attribute(
        OpenTap.Display("Serial number", "DUT identifier stored in each report and GUI filename", "Reporting"))
    ReportDirectory = property(String, "").add_attribute(
        OpenTap.Display("Report directory", "Optional; launcher or Documents folder is the default", "Reporting"))

    def __init__(self):
        super().__init__()

    def Run(self):
        rows = []
        explicit_scenario = os.environ.get("ANTSIM_SCENARIO")
        named_custom = str(getattr(self.DMM, "Name", "")) == "DMM - Custom Scenario"
        scenario = explicit_scenario or ("custom" if named_custom else scenario_from_dmm(
            address=getattr(self.DMM, "VisaAddress", "")))
        report_dir = str(self.ReportDirectory or "").strip()
        serial = str(self.SerialNumber or "").strip()
        retries = []
        retry_cursor = 0
        requested_samples, settling, retry_limit = "", "", ""
        current_samples = None
        current_nominal = None
        active_value = ""

        def on_retry(command, error, attempt):
            message = f"Retry {attempt}: {command} | {error}"
            retries.append(message)
            self.log.Info(message)

        policy = QueryPolicy(on_retry=on_retry)
        psu = PowerSupply(self.PSU, policy)
        dmm = Multimeter(self.DMM, policy)
        overall = "PASS"
        active = ("Validate settings", "", "", "")

        def record(step, value="", unit="", lower="", upper="", result="PASS", error="", stats=None):
            nonlocal retry_cursor
            retry_details = retries[retry_cursor:]
            retry_cursor = len(retries)
            row = {
                "timestamp": now(),
                "step": step,
                "measured_value": value,
                "unit": unit,
                "lower_limit": lower,
                "upper_limit": upper,
                "step_result": result,
                "error_message": error,
                "retry_count": len(retry_details),
                "retry_details": " | ".join(retry_details),
            }
            if stats is not None:
                row.update(stats)
            rows.append(row)
            if result == "ERROR":
                self.log.Error(f"{step}: {error}")
            else:
                message = f"{step}: {value} {unit} | {result}"
                if lower != "" and upper != "":
                    message += f" | Limits: {lower} - {upper}"
                if stats and stats["sample_count"]:
                    message += (f" | n={stats['sample_count']} | min={stats['minimum']:.3f}"
                                f" | max={stats['maximum']:.3f} | deviation={stats['deviation_pct']:+.3f}%"
                                f" | outside={stats['out_of_limit_count']}")
                self.log.Info(message)

        try:
            voltage = float(self.InputVoltage)
            current = float(self.CurrentLimit)
            limits5 = (float(self.Min5V), float(self.Max5V))
            limits33 = (float(self.Min3V3), float(self.Max3V3))

            if not all(math.isfinite(x) for x in (current, *limits5, *limits33)):
                raise ValueError("Settings must be finite")
            if not 0 <= current <= 5:
                raise ValueError("PSU current limit outside simulator range (0-5 A)")
            if limits5[0] > limits5[1] or limits33[0] > limits33[1]:
                raise ValueError("Lower limit exceeds upper limit")
            requested_samples = int(self.SampleCount)
            settling = float(self.SettlingTime)
            retry_limit = int(self.RetryCount)
            if not 1 <= requested_samples <= 100:
                raise ValueError("Samples per output must be between 1 and 100")
            if not math.isfinite(settling) or not 0 <= settling <= 10:
                raise ValueError("Settling time must be between 0 and 10 seconds")
            if not 0 <= retry_limit <= 3:
                raise ValueError("Query retries must be between 0 and 3")
            if not serial or len(serial) > 80 or any(ord(c) < 32 for c in serial):
                raise ValueError("Serial number must contain 1-80 printable characters")
            policy.retry_limit = retry_limit
            record("Validate settings", f"DUT {serial}; {requested_samples} samples; {retry_limit} retries")

            # Input guard is a configurable test policy, not the PSU's rating
            # and not a physical DUT model. Reject before configuring/energizing.
            input_low, input_high = float(self.MinInputVoltage), float(self.MaxInputVoltage)
            active = ("Validate DUT input voltage", "V", input_low, input_high)
            active_value = voltage
            if not all(math.isfinite(x) for x in (voltage, input_low, input_high)):
                raise ValueError("PSU voltage and DUT input limits must be finite")
            if not 0 <= input_low <= input_high <= 30:
                raise ValueError("DUT input limits must satisfy 0 <= lower <= upper <= 30 V")
            if not 0 <= voltage <= 30:
                raise ValueError("PSU output voltage outside simulator range (0-30 V)")
            if voltage < input_low:
                raise ValueError(f"PSU output voltage {voltage:g} V below DUT input lower limit "
                                 f"{input_low:g} V; increase voltage before running. Output enable blocked.")
            if voltage > input_high:
                raise ValueError(f"PSU output voltage {voltage:g} V above DUT input upper limit "
                                 f"{input_high:g} V; decrease voltage before running. Output enable blocked.")
            # SCPI setter has 1 mV resolution; also check the transmitted value.
            programmed = round(voltage, 3)
            if not input_low <= programmed <= input_high:
                raise ValueError(f"Rounded PSU setpoint {programmed:.3f} V outside DUT input limits "
                                 f"[{input_low:g}, {input_high:g}] V; adjust setpoint. Output enable blocked.")
            record(active[0], voltage, "V", input_low, input_high)
            active_value = ""

            active = ("Identify PSU", "", "", "")
            idn = psu.identify()
            if not idn:
                raise RuntimeError("Empty PSU identity")
            record("Identify PSU", idn)

            active = ("Identify DMM", "", "", "")
            idn = dmm.identify()
            if not idn:
                raise RuntimeError("Empty DMM identity")
            if not explicit_scenario and not named_custom:
                scenario = scenario_from_dmm(idn, getattr(self.DMM, "VisaAddress", ""))
            self.log.Info(f"Scenario: {scenario}")
            record("Identify DMM", idn)

            # Program only the dedicated stateful virtual DMM. All other
            # scenarios (including the canonical CLI regression) stay unchanged.
            if named_custom and not dmm.is_custom_simulator(idn):
                active = ("Validate custom scenario", "", "", "")
                raise RuntimeError("Custom resource did not identify as ANTSim DMM-CUSTOM")
            if dmm.is_custom_simulator(idn):
                active = ("Validate custom scenario", "", "", "")
                if explicit_scenario:
                    raise RuntimeError("Custom DMM cannot be used for canonical CLI regression")
                custom5, custom33 = float(self.Custom5V), float(self.Custom3V3)
                if not all(math.isfinite(x) and -30 <= x <= 30 for x in (custom5, custom33)):
                    raise ValueError("Custom voltages must be finite and within -30 to +30 V")
                active = ("Configure simulated 5 V", "V", "", "")
                record(active[0], dmm.set_simulated_voltage(1, custom5, idn), "V")
                active = ("Configure simulated 3.3 V", "V", "", "")
                record(active[0], dmm.set_simulated_voltage(2, custom33, idn), "V")

            active = ("Verify PSU off before configuration", "state", 0, 0)
            record(active[0], psu.set_output(False), "state", 0, 0)

            active = ("Set input voltage", "V", input_low, input_high)
            actual_voltage = psu.set_voltage(voltage)
            active_value = actual_voltage
            if not input_low <= actual_voltage <= input_high:
                raise RuntimeError(f"PSU voltage readback {actual_voltage:g} V outside DUT input limits "
                                   f"[{input_low:g}, {input_high:g}] V; output enable blocked.")
            record(active[0], actual_voltage, "V", input_low, input_high)
            active_value = ""

            active = ("Set current limit", "A", "", "")
            record("Set current limit", psu.set_current(current), "A")

            active = ("Enable PSU output", "state", 1, 1)
            record("Enable PSU output", psu.set_output(True), "state", 1, 1)

            active = ("Settling time", "s", "", "")
            if settling:
                time.sleep(settling)
            record(active[0], settling, "s")

            for channel, label, nominal, limits in (
                (1, "Measure 5 V", 5.0, limits5), (2, "Measure 3.3 V", 3.3, limits33)
            ):
                low, high = limits
                active = (label, "V", low, high)
                current_samples, current_nominal = [], nominal
                for _ in range(requested_samples):
                    current_samples.append(dmm.measure_voltage(channel))
                stats = summarize(current_samples, nominal, low, high)
                status = "FAIL" if stats["out_of_limit_count"] else "PASS"
                record(label, stats["average"], "V", low, high, status, stats=stats)
                current_samples = None
                if status == "FAIL":
                    overall = "FAIL"

        except Exception as error:
            overall = "ERROR"
            stats = None
            if current_samples is not None:
                stats = summarize(current_samples, current_nominal, active[2], active[3])
            record(active[0], stats["average"] if stats else active_value, active[1],
                   active[2], active[3], "ERROR", str(error), stats=stats)

        finally:
            # Always attempt shutdown after Run starts, even after failure/timeout.
            try:
                record("Disable PSU output", psu.set_output(False), "state", 0, 0)
                self.log.Info("Power supply safely switched off")
            except Exception as error:
                overall = "ERROR"
                record("Disable PSU output", "", "state", 0, 0, "ERROR", str(error))

        # Preserve not-executed measurement steps, particularly after a timeout.
        for label, nominal, lower, upper in (
            ("Measure 5 V", 5.0, self.Min5V, self.Max5V),
            ("Measure 3.3 V", 3.3, self.Min3V3, self.Max3V3)
        ):
            if not any(row["step"] == label for row in rows):
                try:
                    low, high = float(lower), float(upper)
                    if not math.isfinite(low) or not math.isfinite(high):
                        low = high = ""
                except Exception:
                    low = high = ""
                record(label, "", "V", low, high, "NOT_RUN", "Earlier step did not complete",
                       stats=summarize([], nominal, low, high))

        try:
            report_path = write_report(rows, scenario, overall, report_dir,
                                       automated=bool(explicit_scenario), serial=serial,
                                       requested_samples=requested_samples,
                                       settling=settling, retry_limit=retry_limit)
            self.log.Info(f"CSV report: {report_path}")
            self.log.Info(f"Graphical report: {report_path.with_suffix('.html')}")
        except Exception as error:
            overall = "ERROR"
            self.log.Error(f"Report write failed: {error}")

        self.UpgradeVerdict({
            "PASS": OpenTap.Verdict.Pass,
            "FAIL": OpenTap.Verdict.Fail,
            "ERROR": OpenTap.Verdict.Error,
        }[overall])
