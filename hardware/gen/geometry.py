"""Geometry of the AEG HK634250XB control panel and of the adapter board.

All dimensions in millimetres.  Board coordinates: origin at the centre of the
on/off key, x to the right, y towards the back of the hob (away from the cook).

WHERE THE NUMBERS COME FROM (nothing here was measured on a real hob):

* Relative key and digit positions: the vector drawing "Control panel layout"
  in the AEG HK634200XB user manual (same panel as the HK634250XB), page 23.
* Absolute scale: the manufacturer's top-view product photo of the
  HK634250XB, scaled by the outer frame width of 576 mm.  On/off key to the
  right-hand POWER key measures 235.9 mm (+-1 mm).  The manual drawing and the
  photo agree on every key position to within one photo pixel (0.9 mm).

Change the values here after measuring the real hob, then run build.sh again.
"""

# ---------------------------------------------------------------- the hob ---

HOB_W = 576.0            # outer frame width
HOB_D = 516.0            # outer frame depth
ROW_PITCH = 20.11        # bottom row (y=0) to top row
ROW_Y = {"B": 0.0, "T": ROW_PITCH}

# Distances from the on/off key centre to the edges of the visible glass,
# taken from the product photo (perspective makes the front one uncertain).
GLASS_FRONT_Y = -21.0    # inner edge of the front frame
GLASS_RIGHT_X = 235.9 + 28.1

# Touch keys: name -> (x, row, side on which the relay sits)
KEYS = [
    ("ONOFF",   0.00,  "B", "up"),
    ("LOCK",    20.07, "T", "left"),
    ("STOPGO",  20.07, "B", "left"),
    ("PWR_LT",  39.94, "T", "left"),
    ("PWR_LB",  39.94, "B", "left"),
    ("DN_LT",   60.20, "T", "left"),
    ("DN_LB",   60.20, "B", "left"),
    ("UP_LT",   80.27, "T", "left"),
    ("UP_LB",   80.27, "B", "left"),
    ("T_MINUS", 118.93, "B", "up"),
    ("T_SEL",   137.24, "B", "up"),
    ("T_PLUS",  157.07, "B", "up"),
    ("DN_RT",   195.74, "T", "right"),
    ("DN_RB",   195.74, "B", "right"),
    ("UP_RT",   215.76, "T", "right"),
    ("UP_RB",   215.76, "B", "right"),
    ("PWR_RT",  235.90, "T", "right"),
    ("PWR_RB",  235.90, "B", "right"),
]
# Keys the adapter cannot work without; the rest may stay unpopulated.
REQUIRED_KEYS = {"ONOFF", "DN_LT", "DN_LB", "UP_LT", "UP_LB",
                 "DN_RT", "DN_RB", "UP_RT", "UP_RB"}

# Heat-setting digits: name -> (x of digit centre, row, side of the mux)
DIGITS = [
    ("LT", 95.95,  "T", "right"),
    ("LB", 95.95,  "B", "right"),
    ("RT", 179.25, "T", "left"),
    ("RB", 179.25, "B", "left"),
]

# 7-segment geometry (10 mm digit, upright as drawn in the manual; real LED
# digits are often slanted by about 10 degrees - set SLANT_DEG if yours are).
SEG_A_Y = 4.50           # centre of segments a / d above / below the middle
SEG_BF_Y = 2.25          # centre of the vertical segments
SEG_BF_X = 2.40          # true x of the vertical segments
SLANT_DEG = 0.0
# Sensor positions relative to the digit centre.  The side sensors sit 0.3 mm
# outside the segment centre line so that a track fits between the cut-outs.
SENSOR_SIDE_X = 2.70
SENSORS = {
    "A":  (0.0,             SEG_A_Y),
    "B":  (SENSOR_SIDE_X,   SEG_BF_Y),
    "C":  (SENSOR_SIDE_X,  -SEG_BF_Y),
    "D":  (0.0,            -SEG_A_Y),
    "E":  (-SENSOR_SIDE_X, -SEG_BF_Y),
    "F":  (-SENSOR_SIDE_X,  SEG_BF_Y),
    "G":  (0.0,             0.0),
    "DP": (4.2,            -5.0),
}
# Which pad of the sensor footprint (pad 2 = collector) faces +x.
SENSOR_ROT = {"A": 0, "B": 180, "C": 180, "D": 0, "E": 0, "F": 0, "G": 0, "DP": 180}

# ------------------------------------------------------------- the board ---

PAD_D = 11.0             # copper touch pad diameter
SIGHT_HOLE_D = 1.5       # hole in the middle of each pad to see the key symbol
PCB_T = 1.6              # board thickness (the sensor dome needs 1.6 mm)

BOARD_X0, BOARD_X1 = -8.5, 251.5
BOARD_Y0, BOARD_Y1 = -7.0, 36.5
BOARD_R = 3.0            # corner radius

# Sensor cut-out (Everlight PT26-21C/TR8 reverse mount, data sheet hole 2.1 x 2.3)
SENSOR_CUT_W, SENSOR_CUT_H, SENSOR_CUT_R = 2.2, 2.2, 0.5

# ESP32-WROOM-32 body on the board (antenna end to the left)
MODULE_X0, MODULE_X1 = 114.5, 140.0
MODULE_Y0, MODULE_Y1 = 17.0, 35.0
ANTENNA_LEN = 6.3        # no copper under this part of the module

# Cut-out for the cell: the rear left corner of the board is left away, and
# the cell lies there directly on the glass, under the same roof as the board.
NOTCH_X1 = 6.2           # the cut-out runs from the left edge to here ...
NOTCH_Y0 = 13.8          # ... and from here to the rear edge
NOTCH_R = 1.0            # inside corner (milled)
CELL_L, CELL_W, CELL_T = 22.5, 12.0, 4.2    # LP401220 with protection board, thickest case
# Ground areas on the glass side, in the two strips between the key groups
# (where the digits are).  The board has no earth connection, so its ground
# has to couple to the hob through the glass; these areas enlarge that path.
# Each strip keeps 7.5 mm from the nearest key centre, like the rings do.
GROUND_STRIPS = [(88.0, 111.2), (164.8, 188.0)]      # x from, to

# Receiver coil: lies on the three relays around this point, under the roof
COIL_XY = (10.2, 10.0)
COIL_D, COIL_T = 20.0, 1.2

# Status LEDs (D2 red, D3 green): the cover puts a light shield around them
LED_XY = [(193.2, 32.4), (198.8, 32.4)]

# Tallest parts, for the cover
H_MODULE = 3.2           # ESP32-WROOM-32 incl. shield can
H_RELAY = 2.2            # SOP-4 photo relay
H_SENSOR = 0.5           # reverse-mounted sensor sits 0.3 mm above the board
H_SMALL = 1.9            # SOIC, 1210 capacitor


def key_xy(name):
    for n, x, row, _side in KEYS:
        if n == name:
            return x, ROW_Y[row]
    raise KeyError(name)


def sensor_xy(digit, seg):
    import math
    for n, x, row, _side in DIGITS:
        if n == digit:
            sx, sy = SENSORS[seg]
            return x + sx + sy * math.tan(math.radians(SLANT_DEG)), ROW_Y[row] + sy
    raise KeyError(digit)
