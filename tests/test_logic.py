"""Unit tests of the Python layer (not an OpenTAP or VISA integration run)."""
import csv
import json
import os
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))


class FakeProperty:
    def __init__(self, _type, default):
        self.default = default

    def __set_name__(self, owner, name):
        self.name = name

    def __get__(self, obj, owner):
        return self if obj is None else obj.__dict__.get(self.name, self.default)

    def __set__(self, obj, value):
        obj.__dict__[self.name] = value

    def add_attribute(self, _attribute):
        return self


class FakeLog:
    def Info(self, _message):
        pass

    def Error(self, _message):
        pass


class FakeTestStep:
    def __init__(self):
        self.log = FakeLog()

    def UpgradeVerdict(self, value):
        self.verdict = value


def install_fake_opentap():
    tap = types.ModuleType("opentap")
    tap.TestStep = FakeTestStep
    tap.property = FakeProperty
    tap.attribute = lambda _attr: lambda cls: cls
    net = types.ModuleType("OpenTap")
    net.ScpiInstrument = object
    net.Display = lambda *args: None
    net.Unit = lambda *args: None
    net.Verdict = types.SimpleNamespace(Pass="PASS", Fail="FAIL", Error="ERROR")
    system = types.ModuleType("System")
    system.Double, system.String, system.Int32 = float, str, int
    sys.modules.update(opentap=tap, OpenTap=net, System=system)


install_fake_opentap()
from AntsisSteps.PowerSupplyTest import PowerSupplyTest  # noqa: E402
from AntsisSteps.reporting import scenario_from_dmm  # noqa: E402


class FakePSU:
    def __init__(self, shutdown_error=False):
        self.state = {"VOLT": "0", "CURR": "0", "OUTP": "0"}
        self.shutdown_error = shutdown_error
        self.commands = []

    def ScpiCommand(self, command):
        self.commands.append(command)
        key, value = command.split()
        if key == "OUTP" and value == "0" and self.shutdown_error:
            return  # simulate command ignored by device
        self.state[key] = value

    def ScpiQuery(self, command, _silent):
        if command == "*IDN?":
            return "ANTSim,PSU-01,001,1.0"
        return self.state[command[:-1]]


class FakeDMM:
    def __init__(self, model, v5, v33, timeout=False):
        self.model, self.v5, self.v33, self.timeout = model, v5, v33, timeout
        self.commands = []

    def ScpiCommand(self, command):
        self.commands.append(command)
        key, value = command.split()
        if self.model != "DMM-CUSTOM":
            raise ValueError("SIM command not supported by this model")
        if key == "SIM:VOLT:CH1":
            self.v5 = float(value)
        elif key == "SIM:VOLT:CH2":
            self.v33 = float(value)
        else:
            raise ValueError(command)

    def ScpiQuery(self, command, _silent):
        if command == "*IDN?":
            return f"ANTSim,{self.model},001,1.0"
        if command == "MEAS:VOLT:DC? (@1)":
            if self.timeout:
                raise TimeoutError("simulated timeout")
            return str(self.v5)
        if command == "MEAS:VOLT:DC? (@2)":
            return str(self.v33)
        raise ValueError(command)


class TestPowerSupply(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.env = patch.dict(os.environ, {"ANTSIM_RESULTS_DIR": self.temp.name}, clear=True)
        self.env.start()
        self.addCleanup(self.env.stop)
        sleep = patch("AntsisSteps.PowerSupplyTest.time.sleep")
        self.sleep = sleep.start()
        self.addCleanup(sleep.stop)

    def run_case(self, model, v5, v33, *, timeout=False, shutdown_error=False):
        step = PowerSupplyTest()
        step.PSU = FakePSU(shutdown_error)
        step.DMM = FakeDMM(model, v5, v33, timeout)
        step.Run()
        self.assertIn("OUTP 0", step.PSU.commands)
        files = list(Path(self.temp.name).glob("*.csv"))
        self.assertEqual(len(files), 1)
        with files[0].open(encoding="utf-8-sig", newline="") as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(len(rows), 12)
        self.assertEqual(len({r["run_id"] for r in rows}), 1)
        return step, {r["step"]: r for r in rows}, files[0]

    def test_normal(self):
        step, rows, path = self.run_case("DMM-01", 5.02, 3.31)
        self.assertEqual(step.verdict, "PASS")
        self.assertEqual(rows["Validate DUT input voltage"]["lower_limit"], "11.4")
        self.assertEqual(rows["Validate DUT input voltage"]["upper_limit"], "12.6")
        self.assertEqual(rows["Verify PSU off before configuration"]["measured_value"], "0")
        self.assertEqual(rows["Set input voltage"]["lower_limit"], "11.4")
        self.assertEqual(rows["Set input voltage"]["upper_limit"], "12.6")
        self.assertTrue(path.name.startswith("normal_SIM-DUT-001_"))
        self.assertEqual(rows["Disable PSU output"]["measured_value"], "0")
        self.assertEqual(rows["Measure 5 V"]["sample_count"], "10")
        self.assertEqual(rows["Measure 5 V"]["average"], "5.02")
        self.assertEqual(rows["Measure 5 V"]["deviation_pct"], "0.4")
        self.assertEqual(rows["Measure 5 V"]["serial_number"], "SIM-DUT-001")
        self.assertEqual(rows["Settling time"]["measured_value"], "0.5")
        self.sleep.assert_called_once_with(0.5)
        self.assertIn('Acceptance band', path.with_suffix(".html").read_text())
        self.assertIn(rows["Measure 5 V"]["run_id"], path.with_suffix(".html").read_text())

    def run_input_case(self, volts, lower=11.4, upper=12.6, *, psu=None):
        step = PowerSupplyTest()
        step.PSU = psu or FakePSU()
        step.DMM = FakeDMM("DMM-01", 5.02, 3.31)
        step.InputVoltage, step.MinInputVoltage, step.MaxInputVoltage = volts, lower, upper
        before = set(Path(self.temp.name).glob("*.csv"))
        with patch.object(step.DMM, "ScpiQuery", wraps=step.DMM.ScpiQuery) as queries:
            step.Run()
        files = set(Path(self.temp.name).glob("*.csv")) - before
        self.assertEqual(len(files), 1)
        path = files.pop()
        with path.open(encoding="utf-8-sig", newline="") as report:
            rows = {r["step"]: r for r in csv.DictReader(report)}
        self.assertTrue(path.with_suffix(".html").is_file())
        return step, rows, queries

    def assert_input_rejected(self, step, rows, queries):
        self.assertEqual(step.verdict, "ERROR")
        self.assertEqual(step.PSU.commands, ["OUTP 0"])
        self.assertEqual(rows["Validate DUT input voltage"]["step_result"], "ERROR")
        self.assertEqual(rows["Disable PSU output"]["step_result"], "PASS")
        self.assertEqual(rows["Disable PSU output"]["measured_value"], "0")
        self.assertEqual(rows["Measure 5 V"]["step_result"], "NOT_RUN")
        self.assertEqual(rows["Measure 3.3 V"]["step_result"], "NOT_RUN")
        queries.assert_not_called()

    def test_input_undervoltage_blocks_enable(self):
        step, rows, queries = self.run_input_case(8.0)
        self.assert_input_rejected(step, rows, queries)
        row = rows["Validate DUT input voltage"]
        self.assertEqual(float(row["measured_value"]), 8.0)
        self.assertIn("increase voltage", row["error_message"])

    def test_input_overvoltage_blocks_enable(self):
        step, rows, queries = self.run_input_case(20.0)
        self.assert_input_rejected(step, rows, queries)
        self.assertIn("decrease voltage", rows["Validate DUT input voltage"]["error_message"])

    def test_input_boundary_values_are_inclusive(self):
        for voltage in (11.4, 12.6):
            with self.subTest(voltage=voltage):
                step, rows, _ = self.run_input_case(voltage)
                self.assertEqual(step.verdict, "PASS")
                self.assertEqual(rows["Validate DUT input voltage"]["step_result"], "PASS")
                self.assertEqual(float(rows["Set input voltage"]["measured_value"]), voltage)
                self.assertIn("OUTP 1", step.PSU.commands)

    def test_input_limits_are_configurable(self):
        step, rows, _ = self.run_input_case(8.0, 7.5, 8.5)
        self.assertEqual(step.verdict, "PASS")
        self.assertEqual(float(rows["Set input voltage"]["measured_value"]), 8.0)

    def test_invalid_input_limits_rejected(self):
        for lower, upper in ((12.6, 11.4), (-1, 12.6), (11.4, 31),
                             (float("nan"), 12.6), (11.4, float("inf"))):
            with self.subTest(lower=lower, upper=upper):
                step, rows, queries = self.run_input_case(12.0, lower, upper)
                self.assert_input_rejected(step, rows, queries)

    def test_nonfinite_or_out_of_capacity_input_rejected(self):
        for voltage in (float("nan"), float("inf"), -1, 31):
            with self.subTest(voltage=voltage):
                step, rows, queries = self.run_input_case(voltage)
                self.assert_input_rejected(step, rows, queries)

    def test_input_rounding_cannot_cross_guard_boundary(self):
        step, rows, queries = self.run_input_case(11.4004, 11.4004, 12.6)
        self.assert_input_rejected(step, rows, queries)
        self.assertIn("Rounded PSU setpoint", rows["Validate DUT input voltage"]["error_message"])

    def test_input_readback_outside_guard_blocks_enable(self):
        psu = FakePSU()
        original = psu.ScpiQuery
        def query(command, silent):
            return "11.3998" if command == "VOLT?" else original(command, silent)
        with patch.object(psu, "ScpiQuery", side_effect=query):
            step, rows, _ = self.run_input_case(11.4, psu=psu)
        self.assertEqual(step.verdict, "ERROR")
        self.assertEqual(rows["Set input voltage"]["step_result"], "ERROR")
        self.assertEqual(float(rows["Set input voltage"]["measured_value"]), 11.3998)
        self.assertNotIn("OUTP 1", psu.commands)
        self.assertEqual(rows["Disable PSU output"]["step_result"], "PASS")

    def test_preexisting_output_is_disabled_before_voltage_write(self):
        psu = FakePSU()
        psu.state["OUTP"] = "1"
        step, rows, _ = self.run_input_case(12.0, psu=psu)
        self.assertEqual(step.verdict, "PASS")
        self.assertEqual(psu.commands[:4], ["OUTP 0", "VOLT 12.000", "CURR 0.500", "OUTP 1"])
        self.assertEqual(rows["Verify PSU off before configuration"]["step_result"], "PASS")

    def test_initial_shutdown_failure_blocks_programming(self):
        psu = FakePSU(shutdown_error=True)
        psu.state["OUTP"] = "1"
        step, rows, _ = self.run_input_case(12.0, psu=psu)
        self.assertEqual(step.verdict, "ERROR")
        self.assertEqual(psu.commands, ["OUTP 0", "OUTP 0"])
        self.assertEqual(rows["Verify PSU off before configuration"]["step_result"], "ERROR")
        self.assertEqual(rows["Disable PSU output"]["step_result"], "ERROR")
        self.assertEqual(rows["Measure 5 V"]["step_result"], "NOT_RUN")

    def test_fail_5v(self):
        step, rows, path = self.run_case("DMM-FAIL5V", 4.60, 3.31)
        self.assertEqual(step.verdict, "FAIL")
        self.assertEqual(rows["Measure 5 V"]["step_result"], "FAIL")
        self.assertEqual(rows["Measure 3.3 V"]["step_result"], "PASS")
        self.assertTrue(path.name.startswith("fail_5v_"))

    def test_fail_3v3(self):
        step, rows, path = self.run_case("DMM-FAIL3V3", 5.02, 3.55)
        self.assertEqual(step.verdict, "FAIL")
        self.assertEqual(rows["Measure 3.3 V"]["step_result"], "FAIL")
        self.assertTrue(path.name.startswith("fail_3v3_"))

    def test_timeout(self):
        step, rows, path = self.run_case("DMM-TIMEOUT", 5.02, 3.31, timeout=True)
        self.assertEqual(step.verdict, "ERROR")
        self.assertEqual(rows["Measure 5 V"]["step_result"], "ERROR")
        self.assertEqual(rows["Measure 3.3 V"]["step_result"], "NOT_RUN")
        self.assertEqual(rows["Disable PSU output"]["step_result"], "PASS")
        self.assertTrue(path.name.startswith("timeout_"))

    def test_shutdown_failure(self):
        step, rows, _ = self.run_case("DMM-01", 5.02, 3.31, shutdown_error=True)
        self.assertEqual(step.verdict, "ERROR")
        self.assertEqual(rows["Disable PSU output"]["step_result"], "ERROR")

    def test_boundary_and_independent_verdict(self):
        step, rows, _ = self.run_case("DMM-FAIL5V", 4.75, 3.465)
        self.assertEqual(step.verdict, "PASS")  # label must not force FAIL
        self.assertEqual(rows["Measure 5 V"]["scenario"], "fail_5v")

    def test_cli_report_stable_name(self):
        os.environ["ANTSIM_SCENARIO"] = "fail_5v"
        step, rows, path = self.run_case("DMM-01", 4.60, 3.31)
        self.assertEqual(step.verdict, "FAIL")
        self.assertEqual(path.name, "fail_5v.csv")
        self.assertEqual(rows["Measure 5 V"]["scenario"], "fail_5v")

    def test_manual_gui_reports_not_overwritten(self):
        step = PowerSupplyTest()
        step.PSU, step.DMM = FakePSU(), FakeDMM("DMM-01", 5.02, 3.31)
        step.Run()
        step.Run()
        self.assertEqual(len(list(Path(self.temp.name).glob("normal_*.csv"))), 2)

    def run_custom(self, v5, v33, model="DMM-CUSTOM", *, device_name="DMM - Custom Scenario"):
        step = PowerSupplyTest()
        step.PSU = FakePSU()
        step.DMM = FakeDMM(model, 5.0, 3.3)
        step.DMM.Name = device_name
        step.Custom5V, step.Custom3V3 = v5, v33
        step.Run()
        files = list(Path(self.temp.name).glob("*.csv"))
        self.assertEqual(len(files), 1)
        with files[0].open(encoding="utf-8-sig", newline="") as f:
            rows = list(csv.DictReader(f))
        self.assertIn("OUTP 0", step.PSU.commands)
        self.assertEqual(len({r["run_id"] for r in rows}), 1)
        return step, {r["step"]: r for r in rows}, files[0]

    def test_custom_5v_failure(self):
        step, rows, path = self.run_custom(4.6, 3.3)
        self.assertEqual(step.verdict, "FAIL")
        self.assertEqual(step.DMM.commands, ["SIM:VOLT:CH1 4.600", "SIM:VOLT:CH2 3.300"])
        self.assertEqual(rows["Measure 5 V"]["measured_value"], "4.6")
        self.assertEqual(rows["Measure 5 V"]["step_result"], "FAIL")
        self.assertEqual(rows["Measure 3.3 V"]["step_result"], "PASS")
        self.assertEqual(rows["Configure simulated 5 V"]["measured_value"], "4.6")
        self.assertEqual(len(rows), 14)
        self.assertTrue(path.name.startswith("custom_"))
        self.assertEqual(rows["Measure 5 V"]["scenario"], "custom")

    def test_custom_3v3_failure(self):
        step, rows, _ = self.run_custom(5.0, 3.55)
        self.assertEqual(step.verdict, "FAIL")
        self.assertEqual(rows["Measure 5 V"]["step_result"], "PASS")
        self.assertEqual(rows["Measure 3.3 V"]["step_result"], "FAIL")

    def test_custom_both_pass_at_limits(self):
        step, rows, _ = self.run_custom(4.75, 3.465)
        self.assertEqual(step.verdict, "PASS")
        self.assertEqual(rows["Measure 5 V"]["step_result"], "PASS")
        self.assertEqual(rows["Measure 3.3 V"]["step_result"], "PASS")

    def test_custom_both_fail(self):
        step, rows, _ = self.run_custom(4.6, 3.55)
        self.assertEqual(step.verdict, "FAIL")
        self.assertEqual(rows["Measure 5 V"]["step_result"], "FAIL")
        self.assertEqual(rows["Measure 3.3 V"]["step_result"], "FAIL")

    def test_custom_invalid_settings(self):
        step, rows, _ = self.run_custom(4.6, float("nan"))
        self.assertEqual(step.verdict, "ERROR")
        self.assertEqual(step.DMM.commands, [])
        self.assertNotIn("OUTP 1", step.PSU.commands)
        self.assertEqual(rows["Validate custom scenario"]["step_result"], "ERROR")

    def test_custom_parameters_ignored_in_normal_scenario(self):
        step, rows, path = self.run_custom(4.6, 3.55, model="DMM-01", device_name="DMM")
        self.assertEqual(step.verdict, "PASS")
        self.assertEqual(step.DMM.commands, [])
        self.assertEqual(len(rows), 12)
        self.assertTrue(path.name.startswith("normal_"))

    def test_wrong_custom_identity_not_programmed(self):
        step, rows, _ = self.run_custom(4.6, 3.55, model="DMM-01")
        self.assertEqual(step.verdict, "ERROR")
        self.assertEqual(step.DMM.commands, [])
        self.assertNotIn("OUTP 1", step.PSU.commands)
        self.assertEqual(rows["Validate custom scenario"]["scenario"], "custom")

    def test_custom_readback_failure(self):
        step = PowerSupplyTest()
        step.PSU = FakePSU()
        step.DMM = FakeDMM("DMM-CUSTOM", 5.0, 3.3)
        step.Custom5V, step.Custom3V3 = 4.6, 3.3
        with patch.object(step.DMM, "ScpiCommand", return_value=None):
            step.Run()
        self.assertEqual(step.verdict, "ERROR")
        self.assertNotIn("OUTP 1", step.PSU.commands)
        self.assertIn("OUTP 0", step.PSU.commands)

    def test_custom_values_reprogrammed_on_each_run(self):
        step = PowerSupplyTest()
        step.PSU = FakePSU()
        step.DMM = FakeDMM("DMM-CUSTOM", 5.0, 3.3)
        step.Custom5V = 4.6
        step.Run()
        self.assertEqual(step.verdict, "FAIL")
        step.Custom5V = 5.0
        step.Run()
        self.assertEqual(step.verdict, "PASS")
        self.assertEqual(len(list(Path(self.temp.name).glob("custom_*.csv"))), 2)

    def test_both_fail(self):
        step, rows, path = self.run_case("DMM-FAILBOTH", 4.6, 3.55)
        self.assertEqual(step.verdict, "FAIL")
        self.assertEqual(rows["Measure 5 V"]["out_of_limit_count"], "10")
        self.assertEqual(rows["Measure 3.3 V"]["out_of_limit_count"], "10")
        self.assertTrue(path.name.startswith("fail_both_"))

    def exercise_samples(self, samples, retry_count=1, count=3):
        step = PowerSupplyTest()
        step.PSU, step.DMM = FakePSU(), FakeDMM("DMM-UNSTABLE", 5.0, 3.3)
        original = step.DMM.ScpiQuery
        values = iter(samples)
        def query(command, silent):
            if command == "MEAS:VOLT:DC? (@1)":
                response = next(values)
                if isinstance(response, Exception):
                    raise response
                return str(response)
            return original(command, silent)
        step.SampleCount, step.RetryCount = count, retry_count
        step.SerialNumber = "DUT-TEST-007"
        with patch.object(step.DMM, "ScpiQuery", side_effect=query):
            step.Run()
        path = next(Path(self.temp.name).glob("*.csv"))
        with path.open(encoding="utf-8-sig", newline="") as f:
            rows = {r["step"]:r for r in csv.DictReader(f)}
        self.assertIn("DUT-TEST-007", path.name)
        self.assertEqual(rows["Measure 5 V"]["serial_number"], "DUT-TEST-007")
        self.assertEqual(rows["Disable PSU output"]["step_result"], "PASS")
        return step, rows, path

    def test_average_in_limit_but_single_sample_outside(self):
        step, rows, path = self.exercise_samples([4.6, 5.2, 5.2])
        row = rows["Measure 5 V"]
        self.assertEqual(step.verdict, "FAIL")
        self.assertEqual(float(row["average"]), 5.0)
        self.assertEqual(float(row["minimum"]), 4.6)
        self.assertEqual(float(row["maximum"]), 5.2)
        self.assertEqual(row["out_of_limit_count"], "1")
        self.assertEqual(json.loads(row["sample_values"]), [4.6, 5.2, 5.2])
        self.assertTrue(path.name.startswith("unstable_"))
        self.assertIn("Sample 1: 4.600 V", path.with_suffix(".html").read_text())

    def test_retry_recovers(self):
        step, rows, _ = self.exercise_samples([TimeoutError("timeout"), 5.0, 5.0, 5.0])
        self.assertEqual(step.verdict, "PASS")
        self.assertEqual(rows["Measure 5 V"]["retry_count"], "1")
        self.assertEqual(rows["Measure 5 V"]["sample_count"], "3")

    def test_partial_error_keeps_samples(self):
        step, rows, _ = self.exercise_samples([5.0, TimeoutError("timeout"), TimeoutError("timeout")])
        self.assertEqual(step.verdict, "ERROR")
        self.assertEqual(rows["Measure 5 V"]["sample_count"], "1")
        self.assertEqual(rows["Measure 5 V"]["requested_samples"], "3")
        self.assertEqual(rows["Measure 5 V"]["step_result"], "ERROR")
        self.assertEqual(rows["Measure 3.3 V"]["step_result"], "NOT_RUN")

    def test_invalid_measurement_is_not_retried(self):
        step, rows, _ = self.exercise_samples(["bad data"])
        self.assertEqual(step.verdict, "ERROR")
        self.assertEqual(rows["Measure 5 V"]["retry_count"], "0")

    def test_retry_disabled(self):
        step, rows, _ = self.exercise_samples([TimeoutError("timeout")], retry_count=0)
        self.assertEqual(step.verdict, "ERROR")
        self.assertEqual(rows["Measure 5 V"]["retry_count"], "0")

    def test_distinct_serial_reports(self):
        step = PowerSupplyTest()
        step.PSU, step.DMM = FakePSU(), FakeDMM("DMM-01", 5.0, 3.3)
        for serial in ("PCB-001", "PCB-002"):
            step.SerialNumber = serial
            step.Run()
        for serial in ("PCB-001", "PCB-002"):
            self.assertEqual(len(list(Path(self.temp.name).glob(f"normal_{serial}_*.csv"))), 1)
            self.assertEqual(len(list(Path(self.temp.name).glob(f"normal_{serial}_*.html"))), 1)

    def test_address_fallback(self):
        self.assertEqual(scenario_from_dmm(address="TCPIP0::localhost::20006::SOCKET"), "timeout")
        self.assertEqual(scenario_from_dmm("REAL,DMM-X,1,1"), "custom")
        self.assertEqual(scenario_from_dmm(address="TCPIP0::localhost::20007::SOCKET"), "custom")


if __name__ == "__main__":
    unittest.main()
