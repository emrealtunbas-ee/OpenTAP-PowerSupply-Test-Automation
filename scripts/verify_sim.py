import pyvisa

rm = pyvisa.ResourceManager("simulation/normal.yaml@sim")

psu = rm.open_resource("TCPIP0::localhost::20002::SOCKET")
dmm = rm.open_resource("TCPIP0::localhost::20003::SOCKET")

for device in (psu, dmm):
    device.timeout = 2000
    device.read_termination = "\n"
    device.write_termination = "\n"

try:
    print("PSU:", psu.query("*IDN?"))
    print("DMM:", dmm.query("*IDN?"))

    psu.write("VOLT 12.000")
    psu.write("CURR 0.500")
    psu.write("OUTP 1")

    print("Input voltage:", psu.query("VOLT?"), "V")
    print("Current limit:", psu.query("CURR?"), "A")
    print("PSU output:", psu.query("OUTP?"))

    print("Channel 1:", dmm.query("MEAS:VOLT:DC? (@1)"), "V")
    print("Channel 2:", dmm.query("MEAS:VOLT:DC? (@2)"), "V")

finally:
    psu.write("OUTP 0")
    print("PSU output after shutdown:", psu.query("OUTP?"))

    psu.close()
    dmm.close()
    rm.close()
