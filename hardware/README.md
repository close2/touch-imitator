# Hardware

First design of the adapter board and its cover for the AEG HK634250XB.

**Nothing here has been built or tried on the hob.** The experiments in
[../doc/experiments.md](../doc/experiments.md) still come first. In particular,
every position on the board comes from the manual drawing and a product photo,
not from a ruler on the glass (see [Geometry](#geometry)).

| | |
|---|---|
| [touch-imitator-schematic.pdf](touch-imitator-schematic.pdf) | the circuit, with the pin tables for the firmware |
| [kicad/](kicad/) | KiCad 10 project: schematic, routed board, project symbols and footprints |
| [cover/](cover/) | FreeCAD model of the cover, plus STEP and a print-ready STL |
| [bom.csv](bom.csv) | parts, and whether each is in the inventory |
| [gen/](gen/) | the scripts that produce all of the above |

![Cover on the board](cover/preview-on-board.png)

## What differs from the concept documents

- **Rigid board instead of a flex.** A 260 × 43.5 mm, 1.6 mm, two-layer FR4 board
  lies on the glass. All parts are on top; the bottom carries only the touch
  pads and stays flat. Only the tail is thin: a flat cable or flex strip
  soldered to four pads (J1) at the front edge, in the gap
  between the timer keys.
- **Reverse-mount phototransistors.** They sit on top and look down through a
  cut-out in the board, so the board itself is the light baffle. This needs the
  1.6 mm thickness: the lens is 1.55 mm tall.
- **Wired link as an option.** The tail carries +5 V, GND and a CAN pair to the
  knob box. Leave out U3, C7, R4–R8 to use Bluetooth or Wi-Fi only.

## Circuit

- **Keys:** 18 copper pads (11 mm, 1.5 mm sight hole to line the board up with
  the printed symbols). Each pad goes to ground through a photo relay; three
  74HC595 drive the relay LEDs through 470 Ω. Their output-enable is pulled
  high, so no key can be "pressed" before the firmware is running. Nine keys
  are enough to operate the hob (on/off and up/down for each zone); the other
  nine relays can stay unpopulated at first.
- **Displays:** 4 digits × 8 phototransistors (7 segments and the decimal
  point), one 74HC4051 per digit, read as emitter followers into 100 kΩ on
  four ADC1 inputs.
- **Controller:** ESP32-WROOM-32, antenna end on the board with no copper
  below. Programming through six bare pads (J2: GND 3V3 EN IO0 TX RX); hold
  IO0 low at reset to flash. There are no auto-reset transistors.
- **Power:** 5 V in through the tail, 500 mA resettable fuse, Schottky clamp
  against reversed supply, AP2115 for 3.3 V.

Pin numbers, shift-register bits and multiplexer channels are tabulated on the
schematic sheet and defined in [gen/design.py](gen/design.py)
(`GPIO`, `KEY_DRIVE`, `SENSOR_MAP`).

Key names: `L`/`R` is the left or right key group on the panel, `T`/`B` the top
or bottom row. Which cooking zone each belongs to is for the firmware to say.

## Parts to buy

| Qty | Part | Why not from the inventory |
|---|---|---|
| 32 | Everlight PT26-21C/TR8 | no SMD phototransistors in stock |
| 18 (9 to start) | Panasonic AQY221N2S | about 1 pF when open. CPC1017N from the inventory fits the same pads and will do for a first trial, but its 5 pF or more may already look like a finger |
| 4 | 100 kΩ 1206 | assumed to be among the "common values" |
| 1 | 120 Ω 1206 | CAN termination; 100 Ω from the inventory also works |

Everything else is in the inventory. Resistors not listed there use 1206
hand-solder pads, the ones in the inventory 0603.

## Geometry

All positions are in [gen/geometry.py](gen/geometry.py), with the origin at the
centre of the on/off key.

- Relative positions of keys and digits: the "Control panel layout" drawing in
  the HK634200XB user manual, which shows the same panel.
- Scale: the manufacturer's top-view photo of the HK634250XB, using the 576 mm
  frame width. On/off to the right-hand power key comes out at 235.9 mm, give
  or take a millimetre. Drawing and photo agree on every key to within one
  photo pixel (0.9 mm).

Not known, and guessed:

- the exact segment positions inside a digit (taken as an upright 10 mm digit;
  real ones are often slanted, `SLANT_DEG` allows for that),
- the position of the decimal point,
- whether the 250 really has the same panel as the 200 in every detail.

**Measure the hob before ordering the board**, correct `geometry.py`, and run
`./build.sh`. The copper pads tolerate a millimetre or two; the segment sensors
do not.

## Before soldering

- **Phototransistor polarity.** The footprint is symmetric. Pad 2 is the
  collector (+3V3) and is the pad on the side of the digit's centre line for
  the outer segments. Check with a multimeter which end of the part is the
  collector; the data sheet marking is easy to misread on a reverse-mount part.
- **Bottom side.** Nothing may stick out: no wire ends, no solder through the
  vias, tail soldered from the top.
- **Relays.** With the board unpowered every pad must float. If the hob reacts
  to the board just lying there, the relay capacitance is too high.

## Cover

`cover/touch-imitator-cover.FCStd` is a parametric model: a spreadsheet of
named dimensions, one body, six fully constrained sketches. Open the *ReadMe*
object in the model tree for a guided tour.

- 263.8 × 47.3 × 6.2 mm shell; the rim stops 0.2 mm above the glass, leaving
  room for thin double-sided tape or a seal.
- A post above every touch pad presses the pad onto the glass.
- Two 2 mm holes above the status LEDs take pieces of clear 1.75 mm filament
  as light pipes (and close the holes against spills).
- A slot in the front wall lets the tail out.
- To reach the programming pads the cover comes off.

Print in black PETG or ASA, roof on the bed, no supports; the STL is already
turned over. At 264 mm it has to lie diagonally on a 250 mm bed.

![Underside of the cover](cover/preview-underside.png)

## Regenerating

```sh
./build.sh          # everything; the autorouter needs several minutes
./build.sh sch      # or one of: sch, pcb, bom, cover
```

Needs KiCad 10, Java (for [Freerouting](https://github.com/freerouting/freerouting),
fetched into `.cache/` on first use) and FreeCAD.

The KiCad files are generated: `design.py` describes every part, its nets and
its place on the board and on the sheet, and the build checks that the
schematic KiCad reads back matches it pin for pin. Routing is done by the
autorouter, except for the relay-to-pad links and the supply spines between
the sensor cut-outs, which are fixed. **`./build.sh pcb` discards manual
routing**; to finish the board by hand, stop using that step.
