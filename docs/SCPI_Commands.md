# SCPI Command Reference

These commands are the virtual instrument command set, not a guarantee of
compatibility with every physical power supply or DMM.

| Instrument | Command | Purpose |
|---|---|---|
| PSU and DMM | `*IDN?` | Query identity |
| PSU and DMM | `*CLS` | Clear status during connection |
| PSU | `VOLT <value>` | Set voltage in V |
| PSU | `VOLT?` | Read back configured voltage |
| PSU | `CURR <value>` | Set current limit in A |
| PSU | `CURR?` | Read back configured current limit |
| PSU | `OUTP 1` | Enable output |
| PSU | `OUTP 0` | Disable output |
| PSU | `OUTP?` | Verify output state, 0 or 1 |
| DMM | `MEAS:VOLT:DC? (@1)` | Read simulated 5 V rail |
| DMM | `MEAS:VOLT:DC? (@2)` | Read simulated 3.3 V rail |
| Custom simulated DMM only | `SIM:VOLT:CH1 <value>` | Set simulated 5 V rail response |
| Custom simulated DMM only | `SIM:VOLT:CH2 <value>` | Set simulated 3.3 V rail response |

The power-supply set commands are followed by the corresponding query to verify readback. The output is enabled only during the measurement sequence and verified off in cleanup. `*CLS` is a connection-time status clear.

The SIM commands are virtual instrument extensions, not standard physical DMM commands. Values range from -30 to +30 V and are sent with three decimal places. The existing MEAS queries verify their responses.
