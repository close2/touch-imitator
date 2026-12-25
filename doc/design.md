# Design

Nothing here has been tested on the hob yet. Figures marked "estimate" come from back-of-envelope calculation, not measurement.

## 1. Parts

| Part | Where | Job |
| --- | --- | --- |
| Flex PCB | On the glass, over the touch strip | Carries pads, sensors, switches and the ESP32 |
| Copper pads | One over each touch key | Imitate a finger |
| Low-capacitance switches | Right next to each pad | Connect a pad to ground for a "press" |
| Light sensors | Over each display segment | Read what the hob shows |
| ESP32 | On the flex | Runs the control loop, talks to the knob box |
| Cover pad | Over the flex | Protects against spills, heat and cleaning; blocks stray light |
| Flex tail | Over the front frame edge, under the hob rim | Brings power in, and data if the knobs are cabled |
| Power supply | Under the hob | 5 V or 3.3 V |
| Knob box | Anywhere | Four knobs, one per zone |

## 2. Imitating a touch

The hob senses a finger as a small extra capacitance to ground on an electrode under the glass. A copper pad on top of the glass does the same thing when it is connected to ground, and almost nothing when it is left floating.

**The signal is tiny.** A 10 mm pad through 4 mm of glass couples roughly 1 to 2 pF (estimate). The hob has to see a clear difference between "pad floating" and "pad grounded".

Design rules that follow from this:

- **Switch capacitance well below 1 pF when open.** A bare microcontroller pin (around 5 pF) would already look like a half-press. Use a low-capacitance photo-relay or analog/RF switch.
- **Switch right next to the pad.** Every millimetre of trace between pad and switch adds capacitance in the released state.
- **No ground pour near the pads**, and thin traces away from them.
- **Flex flat on the glass.** An air gap of a few tenths of a millimetre noticeably weakens the coupling.
- **A real ground reference.** A finger works because the body couples to earth. The adapter's ground should be tied to protective earth through the supply under the hob. A floating supply may give unreliable touches.

**Keys to cover.** From the photo, the strip has on/off, STOP+GO, an up and a down key for each of the four zones, and timer minus/plus. The exact key list and positions still need to be taken from the hob itself. The adapter probably only needs on/off and the eight zone keys.

**The hob's long-press cutoff.** The hob switches itself off when one of its capacitive keys is pressed for too long (confirmed by the owner; manuals for sibling models such as the [HK634200XB](https://www.manualslib.com/manual/929944/Aeg-Hk634200xb.html) give 10 seconds). The touch keys are the only sensors involved; nothing else detects an object on the panel.

- This is a useful backstop: a switch that sticks closed makes the hob shut down by itself.
- It also sets the requirement for the resting pad: with all switches open, no key may read as pressed. That is exactly what the low-capacitance rules above are for, and what test 2 in [experiments.md](experiments.md) checks.

## 3. Reading the displays

Each zone has a 7-segment digit showing its level. The adapter reads it with one light sensor per segment.

- **Phototransistors, not photoresistors.** A classic photoresistor is about 5 mm across, too big for one segment of a roughly 10 mm digit. 0603-size SMD phototransistors fit, soldered face-down on the flex.
- **Light baffles.** Light spreads sideways through the glass, so neighbouring segments bleed into each other. The cover needs to be opaque with a small hole over each segment. The cover also keeps room light out.
- **Multiplexing.** The hob almost certainly flickers its digits rapidly. The ESP32 must average each sensor over several milliseconds, not take single readings.
- **Sensor count.** Four zone digits need 28 sensors. That is more analog inputs than an ESP32 has, so analog multiplexers (for example 16:1) are needed. Reading the timer digits would add more.
- **Decoding.** The firmware must recognise 0 to 9 and the letters the hob uses, such as H for residual heat and P for the power function. Any pattern it does not recognise must count as "unknown", and the adapter must not tap while the reading is unknown.

**What you give up:** the sensors and the cover hide the hob's own displays. The knob position becomes the readout. Residual-heat and error indications are hidden unless the adapter shows them some other way, such as status LEDs on the pad or the knob box.

## 4. Control logic

The hob only has up and down keys per zone, so the adapter works in a closed loop:

1. Read the target level from the knob.
2. Read the current level from the display.
3. If they differ, tap up or down once.
4. Wait for the display to change, then repeat.

Points to settle in firmware:

- **Tap timing.** Press length and the gap between presses need to be found by experiment.
- **Switching on.** The hob must be switched on with the on/off key before zone keys do anything, and it switches itself off again when idle.
- **Start-up rule.** After power-up, a knob must pass through zero before the adapter will raise that zone. Otherwise a knob left at 7 would heat a zone the moment power returns.
- **Giving up.** If the display does not follow after a few taps, stop and signal an error instead of tapping forever.

## 5. Power and tail route

- A 5 V or 3.3 V supply sits under the hob.
- A flat flex tail leaves the pad at the front, goes over the steel frame edge, back between the hob rim and the countertop, and down into the cutout.
- With a cabled knob box, the same tail carries one or two extra conductors for data.

Things to watch:

- **Thickness.** The rim sits on a seal. The tail must be thin and flat there, and the hob clamps may need loosening to slide it under.
- **Bend radius.** The tail bends tightly around the frame edge twice. Use a single-layer tail section with no vias or components in the bends, and avoid sharp creases.
- **Ground.** See section 2: the supply ground should be earthed.

## 6. Knob box link

| | Bluetooth | Cable |
| --- | --- | --- |
| Conductors in the tail | 2 (power) | 3 to 4 (power plus data) |
| Knob box power | Needs its own battery or supply | Fed from the same supply |
| Placement | Anywhere in range | Wherever the cable reaches |
| Link loss | Possible; must be detected | Unlikely |
| Setup | Pairing | Plug in |

**Recommendation: cable.** The tail and the supply under the hob exist anyway, so a wired knob box needs no battery and no pairing, and a control link for a cooking appliance is better off not depending on radio. Since both ends are under the countertop, the knob box cable can join at the supply and never appears on top of the hob. Use a serial link (UART or RS-485) for a cable of a metre or more; I2C is not meant for that length.

Bluetooth remains possible because the ESP32 has it built in. It then needs a rule for link loss: stop tapping, and probably step the zones down to zero.

## 7. Cover: silicone or 3D print

A 3D-printed cover is realistic, with three caveats: heat, sealing, and surface.

| | Cast silicone | 3D print (rigid) |
| --- | --- | --- |
| Heat | Fine to about 200 °C | PLA softens near 60 °C and is unsuitable. PETG holds to about 80 °C, ABS/ASA to about 100 °C |
| Hot pan set down on it | Survives | Melts or deforms |
| Seal against the glass | Clings by itself | Needs a gasket or adhesive; liquid otherwise creeps underneath |
| Light baffles | Possible, needs a precise mould | Easy: print in black with holes |
| Cavity for the ESP32 | Moulded in | Easy |
| Cleaning | Smooth, wipeable | Layer lines trap grease unless sealed |
| Effort | Needs a mould | Print and coat |

Notes on the printed option:

- **Normal heat is not a problem.** The control strip has to stay cool enough to touch, so in normal use PETG or ASA has enough margin. PLA is still too close to its limit. The remaining heat risk is a hot pan set down on the cover by accident.
- **Liquid under the cover is a functional problem, not just a hygiene one.** Water over the touch keys can itself register as a touch.
- **Coating.** Ordinary spray paint tends to soften with heat and wear off under kitchen cleaners. A two-component clear coat or an epoxy coat gives a closed, wipeable surface and is the better choice.
- **The flex still goes directly on the glass.** The cover sits on top and should press the flex down, for example with a thin compliant layer.
- **Small holes.** Baffle holes for a 10 mm digit are near the limit of a 0.4 mm nozzle; a resin print resolves them better.

**Recommendation:** print the first versions (PETG or ASA, black), because the geometry will change several times. For the final version, either keep a coated ASA print with a thin gasket, or print a mould and cast black silicone in it. Flexible TPU is a middle option, though it cannot take a hot pan either.

## 8. Protecting the tail at the front edge

Open question: should the cover wrap around the front edge of the glass to protect the tail?

- The tail's own polyimide covering insulates it well enough electrically at 5 V.
- The front edge is where people lean, wipe and drag pans, so mechanical protection is reasonable.
- A wrap-around lip also hides the tail and stops it catching on cloths.
- The downside is a larger, less removable part and another place for dirt to collect.

A middle path is a short protective strip or lip only where the tail crosses the frame.

## 9. Safety

This device can switch a cooking appliance on. The design has to assume it will fail at some point.

- **Switches default to open.** With no power or a crashed ESP32, no key is pressed.
- **Watchdog.** If the firmware hangs, all pads are released.
- **Never tap blind.** No valid display reading means no taps.
- **Start-up rule** from section 4.
- **Link loss** handled as in section 6.
- **Child lock.** Knobs are easier for a child to turn than the touch panel is to operate, and the adapter bypasses nothing but also adds nothing. If this matters, the knob box needs its own lock or a safe location.
- **Hidden indicators.** The residual-heat warning is covered (section 3).
- **The hob stays unmodified**, so lifting the pad off restores normal operation.
