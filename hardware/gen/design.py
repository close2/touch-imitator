"""The circuit: every part, its nets, its place on the board and on the sheet.

Both the schematic generator and the board generator read this file, so the
two always describe the same circuit.
"""

import uuid

import geometry as g

PROJECT = "touch-imitator"
NS = uuid.UUID("6f1d3c1e-7a51-4c0b-9d62-6b6f0a4c2e11")


def uid(*parts):
    return str(uuid.uuid5(NS, "/".join(str(p) for p in parts)))


# Footprints -----------------------------------------------------------------
FP_R0603 = "Resistor_SMD:R_0603_1608Metric_Pad0.98x0.95mm_HandSolder"
FP_R1206 = "Resistor_SMD:R_1206_3216Metric_Pad1.30x1.75mm_HandSolder"
FP_C0805 = "Capacitor_SMD:C_0805_2012Metric_Pad1.18x1.45mm_HandSolder"
FP_C1210 = "Capacitor_SMD:C_1210_3225Metric_Pad1.33x2.70mm_HandSolder"
FP_LED = "LED_SMD:LED_1206_3216Metric_Pad1.42x1.75mm_HandSolder"
FP_FUSE = "Fuse:Fuse_1812_4532Metric_Pad1.30x3.40mm_HandSolder"
FP_SOD123 = "Diode_SMD:D_SOD-123"
FP_SOIC8 = "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm"
FP_SOIC16 = "Package_SO:SOIC-16_3.9x9.9mm_P1.27mm"
FP_SOP4 = "Package_SO:SOP-4_3.8x4.1mm_P2.54mm"
FP_ESP = PROJECT + ":ESP32-WROOM-32_TightCourtyard"
FP_PAD = PROJECT + ":TouchPad_D11mm_SightHole"
FP_PT = PROJECT + ":PT26-21C_ReverseMount"
FP_RX = PROJECT + ":SolderPads_1x02_P2.54mm_Receiver"
FP_CELL = PROJECT + ":SolderPads_1x02_P2.54mm_Cell"
FP_XTAL = PROJECT + ":Crystal_Cylinder_2x6mm_Lying"
FP_C0603 = "Capacitor_SMD:C_0603_1608Metric_Pad1.08x0.95mm_HandSolder"
FP_SOT23 = "Package_TO_SOT_SMD:SOT-23"
FP_ESOP8 = PROJECT + ":SOIC-8-1EP_3.9x4.9mm_ThermalVias_Drill0.3"
FP_PROG = PROJECT + ":SolderPads_1x06_P2.54mm_Prog"

# Where each part comes from
INV = "inventory"
BUY = "buy"
COMMON = "common value"

RELAY_VALUE = "AQY221N2S"
RELAY_NOTE = ("Low-capacitance photo relay (about 1 pF open). CPC1017N from the "
              "inventory fits the same pads for a first trial, but has 5 pF or more.")


class Part:
    def __init__(self, ref, value, sym, fp, pins, pos, rot=0, sch=(0, 0), srot=0,
                 src=INV, mpn="", note="", dnp=False, group="", quiet=()):
        self.ref, self.value, self.sym, self.fp = ref, value, sym, fp
        self.pins = {str(k): v for k, v in pins.items()}
        self.pos, self.rot = pos, rot
        self.sch, self.srot = sch, srot
        self.src, self.mpn, self.note, self.dnp, self.group = src, mpn, note, dnp, group
        self.quiet = {str(q) for q in quiet}     # pins drawn without a net label
        self.uuid = uid("sym", ref)


PARTS = []
TEXTS = []        # (x, y, text, size) notes on the schematic sheet
LINKS = []        # (ref, pin, ref, pin) drawn as a wire instead of two labels
_count = {}


def ref(prefix):
    _count[prefix] = _count.get(prefix, 0) + 1
    return "%s%d" % (prefix, _count[prefix])


def add(*a, **k):
    p = Part(*a, **k)
    PARTS.append(p)
    return p


def R(value, a, b, pos, rot=0, sch=(0, 0), srot=0, big=False, **k):
    if "src" not in k:
        k["src"] = COMMON if big else INV
    return add(ref("R"), value, "Device:R", FP_R1206 if big else FP_R0603,
               {1: a, 2: b}, pos, rot, sch, srot, **k)


def C(value, a, b, pos, rot=0, sch=(0, 0), fp=FP_C0805, **k):
    return add(ref("C"), value, "Device:C", fp, {1: a, 2: b}, pos, rot, sch, 0, **k)


M = 2.54  # schematic grid

# ------------------------------------------------------------------ power ---
SX, SY = 40.64, 55.88
TEXTS.append((SX - 10.16, SY - 22.86,
              "POWER  3.3 V from VSYS (the cell, or 5 V while on the charger)", 2.5))
R("100k", "VSYS", "VSYS_SENSE", (156.0, 15.6), 0, (SX + 2 * M, SY + 2 * M), 0, big=True,
  note="Cell voltage for the firmware, upper leg. Above 4.3 V the board is on the charger.")
R("100k", "VSYS_SENSE", "GND", (158.5, 22.0), 0, (SX + 10 * M, SY + 2 * M), 0, big=True,
  note="Cell voltage for the firmware, lower leg")
C("100n", "VSYS_SENSE", "GND", (158.5, 19.0), 0, (SX + 18 * M, SY + 2 * M), mpn="KGM21KR51H104KU")
C("10u", "VSYS", "GND", (124.0, 9.7), 90, (SX + 26 * M, SY + 2 * M), mpn="CL21A106KOQNNNG")
add("U2", "AP2115M-3.3", PROJECT + ":AP2115M-3.3", FP_SOIC8,
    {1: "+3V3", 2: None, 3: None, 4: None, 5: "VSYS", 6: "GND", 7: "GND", 8: "VSYS"},
    (128.85, 9.7), 0, (SX + 36 * M, SY), mpn="AP2115M-3.3TRG1")
C("10u", "+3V3", "GND", (133.75, 9.7), 90, (SX + 46 * M, SY + 2 * M), mpn="CL21A106KOQNNNG")
C("100u", "+3V3", "GND", (150.5, 9.9), 0, (SX + 52 * M, SY + 2 * M), fp=FP_C1210,
  mpn="1210 100uF 16V", note="Holds the rail up during radio bursts")

# -------------------------------------------------------------------- MCU ---
UX, UY = 106.68, 177.8
TEXTS.append((UX - 66.04, UY - 55.88, "CONTROLLER  ESP32-WROOM-32", 2.5))
esp = {n: None for n in range(1, 40)}
esp.update({1: "GND", 15: "GND", 38: "GND", 39: "GND", 2: "+3V3", 3: "EN",
            4: "SENSE_LT", 5: "SENSE_LB", 6: "SENSE_RT", 7: "SENSE_RB",
            8: "XTAL_32K_P", 9: "XTAL_32K_N",
            10: "MUX_S0", 11: "MUX_S1", 12: "MUX_S2",
            25: "IO0", 26: "VSYS_SENSE", 27: "CHG_N", 28: "LED_ERR", 36: "LED_OK",
            30: "SR_CLK", 31: "SR_LATCH", 33: "SR_OE_N",
            34: "UART_RX", 35: "UART_TX", 37: "SR_DATA"})
add("U1", "ESP32-WROOM-32", "RF_Module:ESP32-WROOM-32", FP_ESP, esp,
    ((g.MODULE_X0 + g.MODULE_X1) / 2 + 2.995, (g.MODULE_Y0 + g.MODULE_Y1) / 2), 90, (UX, UY),
    note="-32, -32D or -32E. Antenna end points left; no copper below it.")
C("100n", "+3V3", "GND", (120.5, 14.95), 0, (UX - 22 * M, UY - 16 * M), mpn="KGM21KR51H104KU")
C("10u", "+3V3", "GND", (162.0, 27.0), 90, (UX - 28 * M, UY - 16 * M), mpn="CL21A106KOQNNNG")
R("1k", "+3V3", "EN", (154.5, 27.0), 90, (UX - 22 * M, UY - 6 * M), mpn="CRG0603F1K0",
  note="EN pull-up; with the 10u capacitor gives a 10 ms power-on delay")
C("10u", "EN", "GND", (158.3, 27.0), 90, (UX - 28 * M, UY - 6 * M), mpn="CL21A106KOQNNNG")
# 32.768 kHz crystal: lets the ESP32 keep a Bluetooth link while in light sleep
add("Y1", "32.768kHz", "Device:Crystal", FP_XTAL, {1: "XTAL_32K_P", 2: "XTAL_32K_N"},
    (131.5, 14.3), 270, (UX - 40 * M, UY + 6 * M), 0, mpn="CFS-20632768DZBB",
    note="Cylinder crystal laid flat, leads bent onto the pads. Needed for the 12 h target.")
C("10p", "XTAL_32K_P", "GND", (134.3, 15.0), 0, (UX - 46 * M, UY + 14 * M), fp=FP_C0603,
  mpn="CL10C100JB8NCNC")
C("10p", "XTAL_32K_N", "GND", (137.8, 15.0), 0, (UX - 34 * M, UY + 14 * M), fp=FP_C0603,
  mpn="CL10C100JB8NCNC")

# programming pads + status LEDs
PX, PY = 220.98, 55.88
TEXTS.append((PX - 10.16, PY - 22.86, "PROGRAMMING PADS  3.3 V serial adapter", 2.5))
add("J2", "Prog: GND 3V3 EN IO0 TX RX", "Connector_Generic:Conn_01x06", FP_PROG,
    {1: "GND", 2: "+3V3", 3: "EN", 4: "IO0", 5: "UART_TX", 6: "UART_RX"},
    (181.35, 32.4), 0, (PX, PY), 180, src="-",
    note="Bare pads: bottom of the board must stay flat. Hold IO0 low at reset to flash.")
LX, LY = 130 * M, 50.8
TEXTS.append((LX - 10.16, LY - 17.78, "STATUS LEDS  seen through the cover", 2.5))
for i, (dref, colour, net, x, note) in enumerate([
        ("D2", "red", "LED_ERR", 193.2, "Error / residual heat"),
        ("D3", "green", "LED_OK", 198.8, "Running / link ok")]):
    r = R("1k", net, net + "_A", (204.6 + 3.5 * i, 32.4), 180, (LX, LY + i * 6 * M), 90,
          mpn="CRG0603F1K0")
    add(dref, colour, "Device:LED", FP_LED, {1: "GND", 2: net + "_A"}, (x, 32.4), 180,
        (LX + 10 * M, LY + i * 6 * M), 180, mpn="1206 LED " + colour, note=note, quiet=(2,))
    LINKS.append((r.ref, 2, dref, 2))

# ---------------------------------------------------------------- battery ---
# In the strip behind the top key row, next to the cut-out for the cell.
BX, BY = 154 * M, 55.88
TEXTS.append((BX - 4 * M, BY - 22.86,
              "BATTERY  wireless receiver, charger with temperature cut-off, cell, power path", 2.5))
add("J1", "Receiver: 5V GND", "Connector_Generic:Conn_01x02", FP_RX,
    {1: "+5V", 2: "GND"}, (10.5, 15.6), 0, (BX, BY), 180, src="-",
    note="Solder pads for the 5 V output of a wireless power receiver (4.5 to 6 V)")
C("10u", "+5V", "GND", (22.3, 33.2), 90, (BX + 12 * M, BY + 2 * M), mpn="CL21A106KOQNNNG")
add("U3", "TP4056", "Battery_Management:TP4056-42-ESOP8", FP_ESOP8,
    {1: "NTC", 2: "CHG_PROG", 3: "GND", 4: "+5V", 5: "VBAT", 6: None, 7: "CHG_N", 8: "+5V",
     9: "GND"}, (15.5, 31.5), 0, (BX + 28 * M, BY), src=BUY, mpn="TP4056 (ESOP-8)",
    note="Li-ion charger, 4.2 V. Charges only while the NTC reads about 0 to 45 degC.")
R("33k", "CHG_PROG", "GND", (15.5, 27.4), 0, (BX + 44 * M, BY + 2 * M), 0, big=True,
  note="Charge current = 1200 V / R = 36 mA, half the capacity of a 70 mAh cell per hour")
R("5k6", "+5V", "NTC", (27.0, 34.3), 0, (BX + 52 * M, BY + 2 * M), 0, big=True,
  note="Temperature window, upper leg (for a 10k NTC with B = 3380 K)")
R("120k", "NTC", "GND", (27.0, 31.6), 0, (BX + 60 * M, BY + 2 * M), 0, big=True,
  note="Temperature window, lower leg. Without the NTC the charger stays off.")
add("TH1", "NTC 10k", "Device:Thermistor_NTC", FP_R0603, {1: "NTC", 2: "GND"},
    (7.6, 26.5), 90, (BX + 68 * M, BY + 2 * M), 0, src=BUY, mpn="NCP18XH103F03RB (10k, B 3380)",
    note="Sits at the edge of the cut-out, next to the cell")
C("10u", "VBAT", "GND", (22.3, 28.6), 90, (BX + 76 * M, BY + 2 * M), mpn="CL21A106KOQNNNG")
add("J3", "Cell: + -", "Connector_Generic:Conn_01x02", FP_CELL,
    {1: "VBAT", 2: "GND"}, (8.4, 31.0), 90, (BX + 84 * M, BY), 180, src="-",
    note="Solder pads for a protected single Li-polymer cell (LP401220 or smaller)")
# Power path: on the charger the board runs from 5 V and the cell is only
# charged (so the charger sees its own current fall and can finish); off the
# charger Q33 connects the cell.
PY2 = BY + 16 * M
add("D1", "1N5819", "Device:D_Schottky", FP_SOD123, {1: "VSYS", 2: "+5V"},
    (33.5, 34.2), 0, (BX + 4 * M, PY2), 0, mpn="1N5819 SOD-123",
    note="Feeds the board from the receiver while charging")
add("Q33", "AO3401A", "Transistor_FET:AO3401A", FP_SOT23, {1: "+5V", 2: "VSYS", 3: "VBAT"},
    (33.5, 30.0), 0, (BX + 18 * M, PY2), src=BUY, mpn="AO3401A (SOT-23 P-MOSFET)",
    note="Connects the cell to the board when no 5 V is present")
R("10k", "+5V", "GND", (27.0, 28.9), 0, (BX + 30 * M, PY2), 0, big=True,
  note="Pulls the gate of Q33 low as soon as the 5 V is gone")

# -------------------------------------------------------- shift registers ---
RX_, RY_ = 231.14, 177.8
TEXTS.append((RX_ - 25.4, RY_ - 55.88,
              "KEY DRIVERS  outputs stay off until the firmware pulls SR_OE_N low", 2.5))
SR_POS = [((50.3, 31.3), 90), ((146.5, 25.3), 0), ((215.8, 31.3), 90)]
SR_CAP = [((57.6, 31.3), 90), ((146.5, 18.2), 0), ((223.1, 31.3), 90)]
SR_OUT_PINS = [15, 1, 2, 3, 4, 5, 6, 7]          # QA..QH
SR_KEYS = [
    ["LOCK", "STOPGO", "PWR_LT", "PWR_LB", "DN_LT", "DN_LB", "UP_LT", "UP_LB"],
    ["ONOFF", "T_MINUS", "T_SEL", "T_PLUS", None, None, None, None],
    ["DN_RT", "DN_RB", "UP_RT", "UP_RB", "PWR_RT", "PWR_RB", None, None],
]
KEY_DRIVE = {}    # key name -> (shift register index, bit)
chain = ["SR_DATA", "SR_Q1", "SR_Q2", None]
for i in range(3):
    pins = {8: "GND", 16: "+3V3", 10: "+3V3", 11: "SR_CLK", 12: "SR_LATCH",
            13: "SR_OE_N", 14: chain[i], 9: chain[i + 1]}
    for bit, key in enumerate(SR_KEYS[i]):
        pins[SR_OUT_PINS[bit]] = ("DRV_" + key) if key else None
        if key:
            KEY_DRIVE[key] = (i, bit)
    add("U%d" % (4 + i), "74HC595", "74xx:74HC595", FP_SOIC16, pins, SR_POS[i][0], SR_POS[i][1],
        (RX_ + i * 30 * M, RY_), mpn="74HC595D")
    C("100n", "+3V3", "GND", SR_CAP[i][0], SR_CAP[i][1], (RX_ + i * 30 * M + 12 * M, RY_ - 14 * M),
      mpn="KGM21KR51H104KU")
R("1k", "+3V3", "SR_OE_N", (151.6, 20.3), 90, (RX_ - 12 * M, RY_ + 14 * M), 0,
  mpn="CRG0603F1K0", note="Keeps every relay off during reset and boot")

# ------------------------------------------------------ touch keys (x18) ---
KX, KY = 40.64, 281.94
TEXTS.append((KX - 10.16, KY - 15.24,
              "TOUCH KEYS  a closed relay grounds the copper pad, which the hob reads as a finger", 2.5))
RELAY_DX = 9.7
for i, (name, kx, row, side) in enumerate(g.KEYS):
    ky = g.ROW_Y[row]
    sx = KX + (i % 9) * 34 * M
    sy = KY + (i // 9) * 14 * M
    need = name in g.REQUIRED_KEYS
    if side == "left":
        kpos, krot = (kx - RELAY_DX, ky), 0
        rpos, rrot = (kpos[0] - 0.9, ky + 3.25), 0
        rpins = ("LED_" + name, "DRV_" + name)
    elif side == "right":
        kpos, krot = (kx + RELAY_DX, ky), 180
        rpos, rrot = (kpos[0] + 0.9, ky - 3.25), 180
        rpins = ("LED_" + name, "DRV_" + name)
    else:
        kpos, krot = (kx, ky + 9.6), 270
        rpos, rrot = (kx + 3.2, ky + 11.3), 90
        rpins = ("DRV_" + name, "LED_" + name)
    # On the sheet: resistor - relay - pad in a row, joined by wires that carry
    # one net label each.
    led_pin = 1 + rpins.index("LED_" + name)
    r = R("470R", rpins[0], rpins[1], rpos, rrot, (sx, sy - M), 270 if led_pin == 1 else 90,
          mpn="ERJ-3GEYJ471V", group=name)
    k = add("K%d" % (i + 1), RELAY_VALUE, "Relay_SolidState:CPC1017N", FP_SOP4,
            {1: "LED_" + name, 2: "GND", 3: "GND", 4: "PAD_" + name}, kpos, krot,
            (sx + 11 * M, sy), src=BUY, mpn="Panasonic AQY221N2S",
            note=RELAY_NOTE + ("" if need else " Optional key."), group=name, quiet=(1,))
    t = add("TP%d" % (i + 1), name, PROJECT + ":TouchPad", FP_PAD, {1: "PAD_" + name},
            (kx, ky), 0, (sx + 20.5 * M, sy - M), src="-", note="Copper pad on the glass side",
            group=name, quiet=(1,))
    LINKS.append((r.ref, led_pin, k.ref, 1))
    LINKS.append((k.ref, 4, t.ref, 1))

# ------------------------------------------------- display sensors (4x8) ---
DX, DY = 40.64, 365.76
TEXTS.append((DX - 10.16, DY - 20.32,
              "DISPLAY SENSORS  one phototransistor per segment, one multiplexer per digit, "
              "emitter follower into 100k", 2.5))
SEGS = ["A", "B", "C", "D", "E", "F", "G", "DP"]
MUX_CH_PIN = {0: 13, 1: 14, 2: 15, 3: 12, 4: 1, 5: 5, 6: 2, 7: 4}
# Segment -> multiplexer channel, chosen so tracks leave on the side facing the digit.
MUX_MAP = {
    "right": {"A": 4, "B": 6, "C": 7, "DP": 5, "F": 2, "G": 1, "E": 0, "D": 3},
    "left":  {"A": 2, "F": 1, "G": 0, "E": 3, "B": 4, "C": 6, "D": 7, "DP": 5},
}
SENSOR_MAP = {}   # digit -> {segment: channel}
qn = 0
for d, (dname, dx, row, side) in enumerate(g.DIGITS):
    dy = g.ROW_Y[row]
    bx = DX + d * 78 * M
    mux_x = dx + (12.55 if side == "right" else -10.75)
    chmap = MUX_MAP[side]
    SENSOR_MAP[dname] = chmap
    pins = {16: "+3V3", 8: "GND", 7: "GND", 6: "GND", 3: "SENSE_" + dname,
            11: "MUX_S0", 10: "MUX_S1", 9: "MUX_S2"}
    for seg in SEGS:
        qn += 1
        net = "SEG_%s_%s" % (dname, seg)
        pins[MUX_CH_PIN[chmap[seg]]] = net
        si = SEGS.index(seg)
        add("Q%d" % qn, "PT26-21C", PROJECT + ":PT26-21C", FP_PT, {1: net, 2: "+3V3"},
            g.sensor_xy(dname, seg), g.SENSOR_ROT[seg],
            (bx + (si % 4) * 10 * M, DY + (si // 4) * 14 * M), src=BUY,
            mpn="Everlight PT26-21C/TR8",
            note="Reverse-mount phototransistor, dome down through the board. "
                 "Check which end is the collector before soldering.", group="digit " + dname)
    add("U%d" % (7 + d), "74HC4051", "74xx:74HC4051", FP_SOIC16, pins, (mux_x, dy), 0,
        (bx + 50 * M, DY + 8 * M), mpn="74HC4051D", group="digit " + dname)
    # Top digits: passives in the strip behind the multiplexer.  Bottom
    # digits: at the edges of the passage between the key rows, which has to
    # stay open for the tracks that run along the board.
    if row == "T":
        pp = [(mux_x, 27.3), (mux_x, 29.7), (mux_x, 32.1)]
    else:
        pp = [(mux_x, 6.4), (mux_x - 2.0, 13.6), (mux_x + 2.45, 13.6)]
    C("100n", "+3V3", "GND", pp[0], 0, (bx + 62 * M, DY - 2 * M), mpn="KGM21KR51H104KU")
    R("100k", "SENSE_" + dname, "GND", pp[1], 0, (bx + 62 * M, DY + 12 * M), 0, big=True,
      note="Sensor load. Raise it if the lit/unlit difference is too small.")
    C("100n", "SENSE_" + dname, "GND", pp[2], 0, (bx + 68 * M, DY + 12 * M),
      mpn="KGM21KR51H104KU", note="10 ms low-pass against display flicker")

# PWR_FLAGs so that ERC knows the rails are driven
FLAGS = [("GND", (SX + 4 * M, SY + 12 * M), 0), ("+5V", (BX - 2 * M, BY + 12 * M), 180),
         ("VSYS", (SX + 62 * M, SY - 2 * M), 180)]

POWER_NETS = {"GND": "power:GND", "+3V3": "power:+3V3", "+5V": "power:+5V"}

GPIO = {
    "SENSE_LT": "GPIO36 (ADC1_CH0)", "SENSE_LB": "GPIO39 (ADC1_CH3)",
    "SENSE_RT": "GPIO34 (ADC1_CH6)", "SENSE_RB": "GPIO35 (ADC1_CH7)",
    "MUX_S0": "GPIO25", "MUX_S1": "GPIO26", "MUX_S2": "GPIO27",
    "SR_DATA": "GPIO23", "SR_CLK": "GPIO18", "SR_LATCH": "GPIO19", "SR_OE_N": "GPIO21",
    "LED_ERR": "GPIO17", "LED_OK": "GPIO22",
    "VSYS_SENSE": "GPIO4 (ADC2_CH0: Bluetooth only, no Wi-Fi), half of VSYS",
    "CHG_N": "GPIO16, low = charging (use the internal pull-up)",
    "XTAL_32K": "GPIO32 / GPIO33, 32.768 kHz crystal",
    "UART_TX": "GPIO1 (TXD0)", "UART_RX": "GPIO3 (RXD0)", "IO0": "GPIO0 (boot)",
}


def nets():
    out = {}
    for p in PARTS:
        for pin, net in p.pins.items():
            if net:
                out.setdefault(net, []).append((p.ref, pin))
    return out


if __name__ == "__main__":
    n = nets()
    print(len(PARTS), "parts,", len(n), "nets")
    for name, pins in sorted(n.items()):
        if len(pins) < 2:
            print("single-pin net:", name, pins)
