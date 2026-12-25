# Touch imitator: knobs for an AEG HK634250XB hob

An adapter that lets physical knobs control a touch-only induction hob, without opening or modifying the hob.

**Status: concept only.** Nothing has been built or tested. Every number in these docs is an estimate until the tests in [experiments.md](experiments.md) are done.

## The idea

A thin cover pad lies over the hob's touch strip. Inside it is a flex PCB (ordered from JLCPCB or similar) carrying:

- a **copper pad over each touch key**, which the adapter switches to ground to imitate a finger;
- **light sensors over each 7-segment display**, so the adapter can read the power level the hob is actually showing;
- an **ESP32** that taps the up/down keys until the display matches the knob.

The knobs sit in a separate box somewhere else and talk to the ESP32 by Bluetooth or by cable. Power comes from a 5 V (or 3.3 V) supply under the hob, through a flex tail that wraps around the front edge.

## Diagrams

### Top view

![Top view of the hob with the cover pad over the touch strip](img/top-view.svg)

### Side view

![Cut through the pad, the glass and the hob's own electronics](img/side-view.svg)

### Control loop

![Knob box, ESP32, copper pads, stove, display and light sensors in a closed loop](img/control-loop.svg)

## Documents

| File | Contents |
| --- | --- |
| [design.md](design.md) | How each part works, the design rules, and the choices still open |
| [experiments.md](experiments.md) | Tests to run before ordering anything, and things to measure on the hob |

## Decisions so far

| Topic | Decision |
| --- | --- |
| Hob | AEG HK634250XB, left unmodified |
| Touch imitation | Copper pads on a flex PCB, switched to ground |
| Feedback | Light sensors reading the 7-segment displays |
| Controller | ESP32 on the flex, under the cover |
| Knobs | In a separate box, not on the pad |
| Power | Supply under the hob, flex tail over the front frame edge and between hob rim and countertop |
| Knob link | Open: Bluetooth or cable (see [design.md](design.md#6-knob-box-link)) |
| Cover material | Open: silicone or 3D print (see [design.md](design.md#7-cover-silicone-or-3d-print)) |
| Edge protection for the tail | Open (see [design.md](design.md#8-protecting-the-tail-at-the-front-edge)) |

## Next step

Run the coin-and-wire test and the display test in [experiments.md](experiments.md). They cost nothing and decide whether the approach works on this hob at all.
