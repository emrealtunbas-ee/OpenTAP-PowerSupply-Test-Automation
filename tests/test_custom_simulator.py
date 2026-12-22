"""Direct PyVISA-sim check of the stateful custom resource (no OpenTAP)."""
from pathlib import Path
import unittest

try:
    import pyvisa
    import pyvisa_sim
except ImportError:
    pyvisa = None


@unittest.skipIf(pyvisa is None, "PyVISA-sim not installed")
class TestCustomSimulator(unittest.TestCase):
    def test_configurable_responses(self):
        yaml = Path(__file__).resolve().parents[1] / "simulation" / "gui_scenarios.yaml"
        rm = pyvisa.ResourceManager(str(yaml) + "@sim")
        self.addCleanup(rm.close)
        self.assertIn("TCPIP0::localhost::20007::SOCKET", rm.list_resources("?*"))
        device = rm.open_resource("TCPIP0::localhost::20007::SOCKET")
        self.addCleanup(device.close)
        device.timeout = 2000
        device.read_termination = "\n"
        device.write_termination = "\n"
        self.assertEqual(device.query("*IDN?"), "ANTSim,DMM-CUSTOM,006,1.0")
        for v5, v33 in ((4.6, 3.55), (5.0, 3.3), (-0.5, 0.0)):
            device.write(f"SIM:VOLT:CH1 {v5:.3f}")
            device.write(f"SIM:VOLT:CH2 {v33:.3f}")
            self.assertEqual(float(device.query("MEAS:VOLT:DC? (@1)")), v5)
            self.assertEqual(float(device.query("MEAS:VOLT:DC? (@2)")), v33)
        normal = rm.open_resource("TCPIP0::localhost::20003::SOCKET")
        self.addCleanup(normal.close)
        normal.timeout = 2000
        normal.read_termination = "\n"
        normal.write_termination = "\n"
        self.assertEqual(float(normal.query("MEAS:VOLT:DC? (@1)")), 5.02)
        self.assertEqual(float(normal.query("MEAS:VOLT:DC? (@2)")), 3.31)
        for address, model in (("20008", "DMM-FAILBOTH"), ("20009", "DMM-UNSTABLE")):
            instrument = rm.open_resource(f"TCPIP0::localhost::{address}::SOCKET")
            self.addCleanup(instrument.close)
            instrument.timeout = 2000
            instrument.read_termination = "\n"
            instrument.write_termination = "\n"
            self.assertIn(model, instrument.query("*IDN?"))
            a = [float(instrument.query("MEAS:VOLT:DC? (@1)")) for _ in range(10)]
            b = [float(instrument.query("MEAS:VOLT:DC? (@2)")) for _ in range(10)]
            if address == "20008":
                self.assertEqual(a, [4.6] * 10)
                self.assertEqual(b, [3.55] * 10)
            else:
                self.assertTrue(all(4.4 <= v <= 4.7 for v in a))
                self.assertTrue(all(3.2 <= v <= 3.4 for v in b))
                self.assertGreater(len(set(a)), 1)



if __name__ == "__main__":
    unittest.main()
