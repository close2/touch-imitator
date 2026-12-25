# Experiments and open questions

Run these before ordering a flex PCB. None have been done yet.

## Tests

### 1. Does a grounded pad register as a touch?

1. Lay a coin on a zone's up key. Nothing should happen.
2. Touch a wire from the coin to protective earth or the hob's metal frame. The key should trigger.
3. Remove the wire. The key should release.

If step 2 fails, the hob does not use plain capacitive sensing and this approach will not work.

### 2. Does a resting pad upset the hob?

1. Stick copper tape pads (about 10 mm) over several keys, each with a short floating wire.
2. Switch the hob on and use it normally through the remaining keys.
3. Leave the tape in place for a few minutes.

Pass: no beeps, no shutdown, no phantom presses. The hob switches off when a key reads as pressed for too long, so a shutdown here means a resting pad looks like a touch and the pads or traces need to be smaller.

### 3. Does the candidate switch work?

Repeat test 1 with the wire going through the intended switch part instead of being touched by hand. It must both trigger and release cleanly, many times in a row.

### 4. Does it work with the real ground?

Repeat test 3 with the pad grounded through the intended power supply instead of protective earth. This shows whether the supply needs an earth connection.

### 5. How readable are the displays?

1. In a dark room, hold a phone camera flat against the glass over a digit. Note how sharp the segments look.
2. Record slow-motion video of a digit to see whether and how fast it is multiplexed.
3. Hold a single phototransistor behind a 1 to 2 mm hole in black card over one segment and measure lit versus unlit.

### 6. How warm does the control strip get? (optional)

The strip has to stay touchable, so it cannot get very hot in normal use. A quick check after 30 minutes of cooking on the front-right zone still tells how much margin a printed cover has.

### 7. Does the tail fit under the rim?

Slide a strip of polyimide tape or thin plastic of the planned tail thickness between the hob rim and the countertop. Check whether the clamps need loosening and whether the seal still closes.

## Things to measure on the hob

- Position and size of every touch key, relative to the front-right corner of the glass
- Position, height and segment geometry of every display digit
- Glass thickness
- Distance from the touch strip to the front edge, and frame width and height
- Free height above the strip (clearance to anything that slides over it)
- The exact key list and what each display can show, from the hob's own manual

## Open questions

- **Knob link:** Bluetooth or cable? See [design.md](design.md#6-knob-box-link).
- **Cover:** silicone, coated 3D print, or TPU?
- **Tail protection:** wrap the cover around the front edge or not?
- **Attachment:** how is the pad held on the glass, and should it be removable for cleaning?
- **Knob type:** potentiometers with end stops (position equals level) or endless encoders?
- **Indicators:** how does the adapter show residual heat and errors once the displays are covered?
- **Scope:** zone levels only, or also timer, STOP+GO and the power function?
