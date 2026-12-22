"""SCPI instrument communication, separate from test decisions."""
import math


def is_retryable(error):
    """Only retry recognized communication/read failures, never invalid data."""
    text = str(error).upper()
    return isinstance(error, (TimeoutError, ConnectionError)) or any(
        marker in text for marker in ("VI_ERROR_TMO", "-1073807339",
                                     "VI_ERROR_IO", "VI_ERROR_CONN_LOST",
                                     "TIMEOUT EXPIRED"))


class QueryPolicy:
    def __init__(self, retry_limit=0, on_retry=None):
        self.retry_limit = retry_limit
        self.on_retry = on_retry or (lambda _command, _error, _attempt: None)

    def query(self, instrument, command):
        for attempt in range(self.retry_limit + 1):
            try:
                return instrument.ScpiQuery(command, False).strip()
            except Exception as error:
                if attempt == self.retry_limit or not is_retryable(error):
                    raise
                self.on_retry(command, str(error), attempt + 1)


class PowerSupply:
    def __init__(self, instrument, policy=None):
        self.instrument = instrument
        self.policy = policy or QueryPolicy()

    def identify(self):
        return self.policy.query(self.instrument, "*IDN?")

    def _set_and_readback(self, command, query, requested):
        requested = round(float(requested), 3)
        self.instrument.ScpiCommand(f"{command} {requested:.3f}")
        actual = float(self.policy.query(self.instrument, query))
        if not math.isclose(actual, requested, rel_tol=0, abs_tol=0.0005):
            raise RuntimeError(f"{command} readback mismatch: requested {requested}, got {actual}")
        return actual

    def set_voltage(self, volts):
        return self._set_and_readback("VOLT", "VOLT?", volts)

    def set_current(self, amps):
        return self._set_and_readback("CURR", "CURR?", amps)

    def set_output(self, enabled):
        expected = "1" if enabled else "0"
        self.instrument.ScpiCommand(f"OUTP {expected}")
        actual = self.policy.query(self.instrument, "OUTP?")
        if actual != expected:
            raise RuntimeError(f"OUTP verification failed: expected {expected}, got {actual}")
        return int(actual)


class Multimeter:
    def __init__(self, instrument, policy=None):
        self.instrument = instrument
        self.policy = policy or QueryPolicy()

    def identify(self):
        return self.policy.query(self.instrument, "*IDN?")

    @staticmethod
    def is_custom_simulator(identity):
        """Only the explicitly identified virtual DMM accepts SIM commands."""
        parts = str(identity).strip().upper().split(",")
        return parts[:2] == ["ANTSIM", "DMM-CUSTOM"]

    def set_simulated_voltage(self, channel, volts, identity):
        """Configure a simulator response, not a real DUT or a limit."""
        if not self.is_custom_simulator(identity):
            raise RuntimeError("SIM commands are restricted to ANTSim DMM-CUSTOM")
        if channel not in (1, 2):
            raise ValueError("Invalid simulator channel")
        requested = float(volts)
        if not math.isfinite(requested) or not -30 <= requested <= 30:
            raise ValueError("Custom voltage must be finite and within -30 to +30 V")
        requested = round(requested, 3)
        self.instrument.ScpiCommand(f"SIM:VOLT:CH{channel} {requested:.3f}")
        actual = self.measure_voltage(channel)
        if not math.isclose(actual, requested, rel_tol=0, abs_tol=0.0005):
            raise RuntimeError(
                f"Custom CH{channel} readback mismatch: requested {requested}, got {actual}")
        return actual

    def measure_voltage(self, channel):
        value = float(self.policy.query(self.instrument, f"MEAS:VOLT:DC? (@{channel})"))
        if not math.isfinite(value):
            raise ValueError("Invalid non-finite voltage measurement")
        return value
