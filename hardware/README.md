# Hardware

First design of the adapter board and its cover for the AEG HK634250XB.

**This is the battery variant** (branch `battery`): no tail, a small cell in a
cut-out of the board, wireless charging, Bluetooth only. It fits under the same
cover as the wired board on `main`. Read [Battery](#battery) first: whether it
works at all depends on two things that only an experiment can show.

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
  pads and stays flat. The rear left corner (14.7 × 22.7 mm) is cut away for
  the cell.
- **Reverse-mount phototransistors.** They sit on top and look down through a
  cut-out in the board, so the board itself is the light baffle. This needs the
  1.6 mm thickness: the lens is 1.55 mm tall.
- **No tail.** Power comes from the cell and the knob box is reached by
  Bluetooth. The CAN transceiver of the wired board is gone.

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
- **Power:** a TP4056 charges the cell from the 5 V of a wireless receiver
  (pads J1) at 36 mA, and only while the NTC next to the cell reads about 0 to
  45 °C. While 5 V is present the board runs from it through D1 and Q33 keeps
  the cell out of the load, so the charger can finish properly; otherwise Q33
  connects the cell. AP2115 for 3.3 V. The firmware reads half the supply
  voltage on GPIO4 and "charging" on GPIO16.
- **Low-power clock:** a 32.768 kHz crystal (Y1, from the inventory) on
  GPIO32/33, so the ESP32 can sleep between Bluetooth events.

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
| 6 | 100 kΩ 1206 | assumed to be among the "common values" |
| 1 | Li-polymer cell LP401220 with protection board | about 70 mAh, 4 × 12 × 20 mm; anything up to 4.2 × 12 × 22.5 mm fits |
| 1 | TP4056 in ESOP-8 | no charger IC in stock |
| 1 | AO3401A or similar SOT-23 P-MOSFET | no small P-channel FET in stock |
| 1 | 10 kΩ NTC 0603, B about 3380 K (NCP18XH103F03RB) | the inventory has only leaded ones |
| 1 | wireless power receiver with 5 V output | coil up to 20 mm across and 1.2 mm thick, see [Battery](#battery) |
| 1 each | 33 kΩ, 5.6 kΩ, 10 kΩ, 120 kΩ in 1206 | assumed to be among the "common values" |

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

## Battery

**Where things go.** The cell lies on the glass in the cut-out, held by the
board on two sides and the cover walls on the other two; its leads go to J3
(B+ is the pad nearer the front). The receiver coil lies flat on the three
relays K1 to K3 around x = 10, y = 10 mm, the only place without a hold-down
post; its 5 V output goes to J1. To charge, put the transmitter on the cover
above the coil, with the hob off.

**Running time.** These are estimates from data-sheet figures, not
measurements:

| Firmware | Average current | 70 mAh cell lasts |
|---|---|---|
| Bluetooth link, processor always on | about 30 mA | about 2 hours |
| Bluetooth link with light sleep between events (needs Y1) | 2 to 5 mA | 12 to 30 hours |
| Deep sleep while the hob is off | under 0.2 mA | weeks |

So the 12 hours are reachable only with the light-sleep firmware. Everything
else on the board takes well under 0.5 mA together.

**What may stop this variant from working**

1. **No ground reference.** A key reacts because the pad is tied to something
   with a lot of capacitance to the hob's electronics. On `main` that is the
   supply under the hob. Here the board floats, and its own copper plus the
   cell may be too little. To enlarge the path, the glass side carries ground
   copper in the two strips between the key groups (about 960 mm² in all,
   with as much again on the top side and some 80 vias joining the two; it
   still keeps 7.5 mm from every key centre).
   Whether that is enough is unknown. Try this before building anything: run the wired
   board (or just one pad with a relay) from a battery and see whether the hob
   still takes the touch.
2. **Heat.** A lithium cell must not be charged above 45 °C or used above
   60 °C. The charger stops outside its window, but nothing protects the cell
   from a hot pan put down on the cover. Measure how warm the glass gets in
   that corner while cooking.
3. **The receiver is not designed.** The board only has two pads for 5 V. I
   did not find and check a specific receiver that fits the 20 × 1.2 mm space;
   ready-made Qi receivers are mostly larger. An induction hob also makes a
   field of its own near the coil's frequency, and what that does to the
   receiver is unknown.

## Before soldering

- **Phototransistor polarity.** The footprint is symmetric. Pad 2 is the
  collector (+3V3) and is the pad on the side of the digit's centre line for
  the outer segments. Check with a multimeter which end of the part is the
  collector; the data sheet marking is easy to misread on a reverse-mount part.
- **Bottom side.** Nothing may stick out: no wire ends, no solder through the
  vias, cell and receiver leads soldered from the top.
- **Relays.** With the board unpowered every pad must float. If the hob reacts
  to the board just lying there, the relay capacitance is too high.

## Cover

`cover/touch-imitator-cover.FCStd` is a parametric model: a spreadsheet of
named dimensions, one body, five fully constrained sketches. Open the *ReadMe*
object in the model tree for a guided tour.

- 263.8 × 47.3 × 6.2 mm shell; the rim stops 0.2 mm above the glass, leaving
  room for thin double-sided tape or a seal.
- A post above every touch pad presses the pad onto the glass.
- Two 2 mm holes above the status LEDs take pieces of clear 1.75 mm filament
  as light pipes (and close the holes against spills).
- The walls are closed all round; there is no tail.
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
the sensor cut-outs, which are fixed. The autorouter does not give the same
result on every run and sometimes leaves a few connections open; the build
then stops, and running it again usually helps. **`./build.sh pcb` discards manual
routing**; to finish the board by hand, stop using that step.
