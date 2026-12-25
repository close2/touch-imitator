"""Build the 3D-printable cover as a parametric FreeCAD model.

    freecadcmd gen_cover.py            (or: build.sh)

Writes  ../cover/touch-imitator-cover.FCStd   the model, meant to be opened and read
        ../cover/touch-imitator-cover.step    for other CAD programs
        ../cover/touch-imitator-cover.stl     turned roof-down, ready for the slicer

The script only *sets up* the model.  Every dimension afterwards lives in the
spreadsheet "Params" inside the FreeCAD file, and every sketch and feature
refers to it by expression, so the model can be changed in FreeCAD without
this script.  (Running the script again overwrites such changes: for a lasting
change edit geometry.py or the COVER table below.)

Modelling rules followed here - they are the ones worth copying:

1. One table of named parameters; no magic numbers in sketches.
2. Sketches are attached to the Body's origin planes with an offset, never to
   a face of the solid.  Faces get renumbered when the model changes; origin
   planes do not.
3. Every sketch is fully constrained (0 degrees of freedom), with geometric
   constraints (coincident, tangent, equal, symmetric) expressing the intent
   and as few dimensions as possible.
4. Features are named after what they are for and ordered coarse to fine:
   block, cavity, added details, openings, pattern, edge treatment last.
5. Repeated details are modelled once and patterned.
6. The part is drawn the way it is used (z = 0 is the glass) and designed for
   how it is made (printed roof-down: no overhangs, chamfer instead of fillet
   on the bed side).
"""
import os
import sys

HERE = os.environ.get("GEN_DIR") or os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import FreeCAD as App          # noqa: E402
import Part                    # noqa: E402
import Sketcher                # noqa: E402
import geometry as G           # noqa: E402

OUT_DIR = os.path.join(HERE, "..", "cover")
NAME = "touch-imitator-cover"
PCB_STEP = os.environ.get("PCB_STEP", "")       # optional: board model for reference
V = App.Vector


def say(*a):
    print(*a)
    sys.stdout.flush()          # freecadcmd does not flush on exit

# ------------------------------------------------------------ parameters ---
# (alias, value or "=formula", description).  None starts a new section.
bottom_keys = [(n, x) for n, x, row, _s in G.KEYS if row == "B"]
top_keys = [(n, x) for n, x, row, _s in G.KEYS if row == "T"]

PARAMS = [
    (None, "Board and hob - copied from gen/geometry.py", None),
    ("board_x0", G.BOARD_X0, "left board edge (x = 0 is the on/off key)"),
    ("board_x1", G.BOARD_X1, "right board edge"),
    ("board_y0", G.BOARD_Y0, "front board edge (y = 0 is the bottom key row)"),
    ("board_y1", G.BOARD_Y1, "rear board edge"),
    ("board_r", G.BOARD_R, "board corner radius"),
    ("pcb_t", G.PCB_T, "board thickness"),
    ("part_h", G.H_MODULE, "tallest part on the board (ESP32 module)"),
    ("row_pitch", G.ROW_PITCH, "bottom key row to top key row"),
    ("tail_x", G.TAIL_X, "centre of the tail solder pads"),
    ("led_x", G.LED_XY[0][0], "first status LED"),
    ("led_y", G.LED_XY[0][1], "status LED row"),
    ("led_pitch", G.LED_XY[1][0] - G.LED_XY[0][0], "first to second status LED"),

    (None, "Cover - design choices", None),
    ("fit_gap", 0.3, "gap between board edge and wall, all round"),
    ("wall_t", 1.6, "wall thickness (4 perimeters with a 0.4 mm nozzle)"),
    ("roof_t", 1.2, "roof thickness (6 layers of 0.2 mm)"),
    ("headroom", 0.4, "air between the tallest part and the roof"),
    ("seal_t", 0.2, "the rim stops this far above the glass: room for tape or a seal"),
    ("post_d", 5.0, "hold-down post over each touch pad"),
    ("led_hole_d", 2.0, "light pipe hole: a piece of clear 1.75 mm filament"),
    ("led_tube_wall", 0.8, "wall of the tube around the light pipe"),
    ("led_tube_gap", 2.0, "the tube ends this far above the board"),
    ("tail_slot_w", 13.0, "width of the slot for the tail"),
    ("tail_slot_gap", 1.0, "slot height above the board surface"),
    ("bed_chamfer", 0.6, "chamfer on the roof edge (lies on the print bed)"),

    (None, "Derived - do not edit, change the inputs above", None),
    ("cavity_top", "=pcb_t + part_h + headroom", "underside of the roof, from the glass"),
    ("cover_h", "=cavity_top + roof_t", "total height above the glass"),
    ("inner_x0", "=board_x0 - fit_gap", "cavity, left"),
    ("inner_x1", "=board_x1 + fit_gap", "cavity, right"),
    ("inner_y0", "=board_y0 - fit_gap", "cavity, front"),
    ("inner_y1", "=board_y1 + fit_gap", "cavity, rear"),
    ("inner_r", "=board_r + fit_gap", "cavity corner radius"),
    ("outer_x0", "=inner_x0 - wall_t", "outside, left"),
    ("outer_x1", "=inner_x1 + wall_t", "outside, right"),
    ("outer_y0", "=inner_y0 - wall_t", "outside, front"),
    ("outer_y1", "=inner_y1 + wall_t", "outside, rear"),
    ("outer_r", "=inner_r + wall_t", "outside corner radius (same centre as the cavity's)"),
    ("led_tube_d", "=led_hole_d + 2 * led_tube_wall", "outside of the light pipe tube"),

    (None, "Touch key positions (x) - copied from gen/geometry.py", None),
] + [("key_x_" + n, x, "key " + n) for n, x in bottom_keys if x != 0.0]


def make_params(doc):
    sh = doc.addObject("Spreadsheet::Sheet", "Params")
    sh.Label = "Params"
    sh.set("A1", "Name (alias of column B)")
    sh.set("B1", "Value")
    sh.set("C1", "Meaning")
    sh.setStyle("A1:C1", "bold")
    row = 2
    for alias, value, text in PARAMS:
        if alias is None:
            row += 1
            sh.set("A%d" % row, value)
            sh.setStyle("A%d:C%d" % (row, row), "bold")
            sh.setBackground("A%d:C%d" % (row, row), (0.85, 0.90, 1.0))
        else:
            sh.set("A%d" % row, alias)
            sh.set("B%d" % row, value if isinstance(value, str) else "=%g mm" % value)
            sh.setAlias("B%d" % row, alias)
            sh.set("C%d" % row, text)
        row += 1
    sh.setColumnWidth("A", 190)
    sh.setColumnWidth("B", 90)
    sh.setColumnWidth("C", 520)
    doc.recompute()
    return sh


def val(sh, alias):
    """Numeric value (mm) of a parameter, for drawing the first guess."""
    v = sh.get(alias)
    return float(getattr(v, "Value", v))


# --------------------------------------------------------- sketch helpers ---
ORIGIN = (-1, 1)        # the sketch origin as (geometry index, point index)


def new_sketch(body, name, z_expr):
    """A sketch on the Body's XY plane, lifted to height `z_expr`."""
    sk = body.newObject("Sketcher::SketchObject", name)
    xy = [f for f in body.Origin.OriginFeatures if f.Role == "XY_Plane"][0]
    sk.AttachmentSupport = [(xy, "")]
    sk.MapMode = "FlatFace"
    sk.setExpression("AttachmentOffset.Base.z", z_expr)
    return sk


def dim(sk, constraint, name, expr):
    """Add a dimension, give it a name and drive it from the spreadsheet."""
    i = sk.addConstraint(constraint)
    sk.renameConstraint(i, name)
    sk.setExpression("Constraints." + name, expr)
    return i


def rounded_rect(sk, sh, prefix):
    """Rounded rectangle between <prefix>_x0/x1/y0/y1 with radius <prefix>_r."""
    x0, x1 = val(sh, prefix + "_x0"), val(sh, prefix + "_x1")
    y0, y1 = val(sh, prefix + "_y0"), val(sh, prefix + "_y1")
    r = val(sh, prefix + "_r")
    lines = [((x0 + r, y0), (x1 - r, y0)),      # 0 front
             ((x1, y0 + r), (x1, y1 - r)),      # 1 right
             ((x1 - r, y1), (x0 + r, y1)),      # 2 rear
             ((x0, y1 - r), (x0, y0 + r))]      # 3 left
    for a, b in lines:
        sk.addGeometry(Part.LineSegment(V(*a, 0), V(*b, 0)))
    import math
    corners = [((x1 - r, y0 + r), -90), ((x1 - r, y1 - r), 0),
               ((x0 + r, y1 - r), 90), ((x0 + r, y0 + r), 180)]
    for (cx, cy), start in corners:             # arcs 4..7, counter-clockwise
        sk.addGeometry(Part.ArcOfCircle(Part.Circle(V(cx, cy, 0), V(0, 0, 1), r),
                                        math.radians(start), math.radians(start + 90)))
    C = Sketcher.Constraint
    for i in range(4):
        arc, nxt = 4 + i, (i + 1) % 4
        sk.addConstraint(C("Tangent", i, 2, arc, 1))      # line end   -> arc start
        sk.addConstraint(C("Tangent", arc, 2, nxt, 1))    # arc end    -> next line
    sk.addConstraint(C("Horizontal", 0))
    sk.addConstraint(C("Vertical", 1))
    sk.addConstraint(C("Horizontal", 2))
    for arc in (5, 6, 7):
        sk.addConstraint(C("Equal", 4, arc))
    dim(sk, C("Radius", 4, r), "corner_r", "Params.%s_r" % prefix)
    # Edge positions.  The spreadsheet holds signed coordinates, a distance
    # constraint wants a positive length, hence the minus signs on x0 / y0.
    dim(sk, C("DistanceX", 3, 1, -1, 1, -x0), "left", "-Params.%s_x0" % prefix)
    dim(sk, C("DistanceX", -1, 1, 1, 1, x1), "right", "Params.%s_x1" % prefix)
    dim(sk, C("DistanceY", 0, 1, -1, 1, -y0), "front", "-Params.%s_y0" % prefix)
    dim(sk, C("DistanceY", -1, 1, 2, 1, y1), "rear", "Params.%s_y1" % prefix)


def build(doc):
    sh = make_params(doc)
    C = Sketcher.Constraint

    body = doc.addObject("PartDesign::Body", "Cover")
    body.Label = "Cover"

    # 1 -- the solid block ----------------------------------------------------
    sk = new_sketch(body, "OutlineSketch", "Params.seal_t")
    rounded_rect(sk, sh, "outer")
    block = body.newObject("PartDesign::Pad", "Block")
    block.Profile = sk
    block.setExpression("Length", "Params.cover_h - Params.seal_t")

    # 2 -- hollow it out from below --------------------------------------------
    sk = new_sketch(body, "CavitySketch", "Params.seal_t")
    rounded_rect(sk, sh, "inner")
    cavity = body.newObject("PartDesign::Pocket", "Cavity")
    cavity.Profile = sk
    cavity.Reversed = True                       # cut upwards, into the block
    cavity.setExpression("Length", "Params.cavity_top - Params.seal_t")

    # 3 -- posts that press each touch pad onto the glass ----------------------
    # Drawn on the board surface.  Bottom-row posts sit on the sketch x axis,
    # top-row posts on a construction line one row pitch above; a top post is
    # tied to the one below it (Vertical) rather than dimensioned again.
    sk = new_sketch(body, "PostSketch", "Params.pcb_t")
    pitch = val(sh, "row_pitch")
    r = val(sh, "post_d") / 2
    row = sk.addGeometry(Part.LineSegment(V(0, pitch, 0), V(240, pitch, 0)), True)
    sk.addConstraint(C("Horizontal", row))
    sk.addConstraint(C("PointOnObject", row, 1, -2))          # starts on the y axis
    dim(sk, C("DistanceY", -1, 1, row, 1, pitch), "row_pitch", "Params.row_pitch")
    below = {}
    first = None
    for name, x in bottom_keys:
        c = sk.addGeometry(Part.Circle(V(x, 0, 0), V(0, 0, 1), r))
        below[x] = c
        if x == 0.0:
            sk.addConstraint(C("Coincident", c, 3, -1, 1))    # on/off key = origin
        else:
            sk.addConstraint(C("PointOnObject", c, 3, -1))
            dim(sk, C("DistanceX", -1, 1, c, 3, x), "x_" + name, "Params.key_x_" + name)
        if first is None:
            first = c
            dim(sk, C("Diameter", c, 2 * r), "post_d", "Params.post_d")
        else:
            sk.addConstraint(C("Equal", first, c))
    for name, x in top_keys:
        c = sk.addGeometry(Part.Circle(V(x, pitch, 0), V(0, 0, 1), r))
        if (name, x) == top_keys[-1]:
            sk.addConstraint(C("Coincident", row, 2, c, 3))   # the line ends at the last post
        else:
            sk.addConstraint(C("PointOnObject", c, 3, row))
        sk.addConstraint(C("Vertical", below[x], 3, c, 3))
        sk.addConstraint(C("Equal", first, c))
    posts = body.newObject("PartDesign::Pad", "HoldDownPosts")
    posts.Profile = sk
    posts.setExpression("Length", "Params.cavity_top - Params.pcb_t")

    # 4 -- status LED: a tube that carries a light pipe -------------------------
    sk = new_sketch(body, "LedTubeSketch", "Params.pcb_t + Params.led_tube_gap")
    lx, ly = val(sh, "led_x"), val(sh, "led_y")
    c = sk.addGeometry(Part.Circle(V(lx, ly, 0), V(0, 0, 1), val(sh, "led_tube_d") / 2))
    dim(sk, C("Diameter", c, val(sh, "led_tube_d")), "tube_d", "Params.led_tube_d")
    dim(sk, C("DistanceX", -1, 1, c, 3, lx), "led_x", "Params.led_x")
    dim(sk, C("DistanceY", -1, 1, c, 3, ly), "led_y", "Params.led_y")
    tube = body.newObject("PartDesign::Pad", "LedTube")
    tube.Profile = sk
    tube.setExpression("Length", "Params.cavity_top - Params.pcb_t - Params.led_tube_gap")

    sk = new_sketch(body, "LedHoleSketch", "Params.pcb_t + Params.led_tube_gap")
    c = sk.addGeometry(Part.Circle(V(lx, ly, 0), V(0, 0, 1), val(sh, "led_hole_d") / 2))
    dim(sk, C("Diameter", c, val(sh, "led_hole_d")), "hole_d", "Params.led_hole_d")
    dim(sk, C("DistanceX", -1, 1, c, 3, lx), "led_x", "Params.led_x")
    dim(sk, C("DistanceY", -1, 1, c, 3, ly), "led_y", "Params.led_y")
    hole = body.newObject("PartDesign::Pocket", "LedHole")
    hole.Profile = sk
    hole.Reversed = True
    hole.Type = "ThroughAll"

    # 5 -- the second LED is the first one, repeated ---------------------------
    x_axis = [f for f in body.Origin.OriginFeatures if f.Role == "X_Axis"][0]
    leds = body.newObject("PartDesign::LinearPattern", "SecondLed")
    leds.Originals = [tube, hole]
    leds.Direction = (x_axis, [""])
    leds.Occurrences = 2
    leds.setExpression("Length", "Params.led_pitch")
    body.Tip = leds

    # 6 -- slot in the front wall for the tail ---------------------------------
    # Symmetric about a construction line at tail_x, so only the width and the
    # centre are dimensioned.
    sk = new_sketch(body, "TailSlotSketch", "Params.seal_t")
    tx, w = val(sh, "tail_x"), val(sh, "tail_slot_w")
    ya, yb = val(sh, "outer_y0") - 1.0, val(sh, "board_y0")
    pts = [(tx - w / 2, ya), (tx + w / 2, ya), (tx + w / 2, yb), (tx - w / 2, yb)]
    for i in range(4):                                         # 0 front, 1 right, 2 rear, 3 left
        sk.addGeometry(Part.LineSegment(V(*pts[i], 0), V(*pts[(i + 1) % 4], 0)))
    for i in range(4):
        sk.addConstraint(C("Coincident", i, 2, (i + 1) % 4, 1))
    sk.addConstraint(C("Horizontal", 2))         # three of the four sides: the
    sk.addConstraint(C("Vertical", 1))           # fourth follows, a constraint
    sk.addConstraint(C("Vertical", 3))           # on it would be redundant
    axis = sk.addGeometry(Part.LineSegment(V(tx, ya, 0), V(tx, yb, 0)), True)
    sk.addConstraint(C("Vertical", axis))
    sk.addConstraint(C("PointOnObject", axis, 1, 0))
    sk.addConstraint(C("PointOnObject", axis, 2, 2))
    sk.addConstraint(C("Symmetric", 0, 1, 0, 2, axis))
    dim(sk, C("DistanceX", -1, 1, axis, 1, tx), "tail_x", "Params.tail_x")
    dim(sk, C("DistanceX", 0, 1, 0, 2, w), "slot_w", "Params.tail_slot_w")
    dim(sk, C("DistanceY", 0, 1, -1, 1, -ya), "outside", "1 mm - Params.outer_y0")
    dim(sk, C("DistanceY", 2, 1, -1, 1, -yb), "inside", "-Params.board_y0")
    slot = body.newObject("PartDesign::Pocket", "TailSlot")
    slot.Profile = sk
    slot.Reversed = True
    slot.setExpression("Length", "Params.pcb_t + Params.tail_slot_gap - Params.seal_t")
    doc.recompute()

    # 7 -- edge treatment, last ------------------------------------------------
    # A chamfer has to name edges of the solid, the one thing that cannot be
    # tied to the origin.  Keeping it last means nothing else depends on it.
    top = val(sh, "cover_h")
    edges = []
    for i, e in enumerate(slot.Shape.Edges, 1):
        on_top = all(abs(v.Z - top) < 1e-6 for v in e.Vertexes)
        led_hole = e.isClosed() and e.Length < 20
        if on_top and not led_hole and abs(e.BoundBox.ZLength) < 1e-6:
            edges.append("Edge%d" % i)
    chamfer = body.newObject("PartDesign::Chamfer", "BedChamfer")
    chamfer.Base = (slot, edges)
    chamfer.setExpression("Size", "Params.bed_chamfer")
    body.Tip = chamfer
    doc.recompute()

    for o in doc.Objects:                       # show only the finished part
        if o.isDerivedFrom("Sketcher::SketchObject") or o.isDerivedFrom("PartDesign::Feature"):
            o.Visibility = o is chamfer
    return sh, body


NOTES = """Touch imitator - cover

z = 0 is the hob glass, x = 0 / y = 0 the centre of the on/off key,
x to the right, y to the back of the hob.

How to read this model
  Params      every dimension.  Change a value in column B and the model follows.
              The blue "Derived" block is calculated from the rows above it.
  Cover       the part.  Step through its features top to bottom (select one,
              press space to show it) to see how it is built up:
    Block           the outline, padded to full height
    Cavity          hollowed out from below
    HoldDownPosts   one post over every touch pad, pressing it onto the glass
    LedTube/LedHole tube and hole for a light pipe above the first status LED
    SecondLed       the same two features repeated for the second LED
    TailSlot        opening in the front wall for the tail
    BedChamfer      edge of the roof, which lies on the print bed
  PCB         the board exported from KiCad, for reference only.

Things to try
  - Double-click a sketch: it is fully constrained (all green).  Dimensions
    shown in orange are driven by an expression; hover to see which.
  - Params: set part_h to 5 mm and watch walls, posts and tube grow.
  - Check > Check geometry, and Part > Create a section between Cover and PCB.

Printing
  Black PETG or ASA, 0.2 mm layers, roof on the bed (the .stl is already
  turned over), no supports.  The part is 264 mm long: place it diagonally
  on a 250 mm bed.

This file is generated by hardware/gen/gen_cover.py.
"""


def check(doc, sh, body, pcb_shape):
    ok = True
    say("--- checks")
    for o in doc.Objects:
        if "Invalid" in o.State:
            say("  %s: state %s" % (o.Name, o.State))
            ok = False
        if o.isDerivedFrom("Sketcher::SketchObject"):
            dof = o.solve()
            flag = "ok" if dof == 0 else "NOT FULLY CONSTRAINED"
            for attr in ("ConflictingConstraints", "RedundantConstraints", "MalformedConstraints"):
                if getattr(o, attr, None):
                    flag += " %s=%s" % (attr, list(getattr(o, attr)))
            ok &= dof == 0
            say("  %-16s degrees of freedom %d  %s" % (o.Name, dof, flag))
    doc.recompute()                              # solve() marks the sketches as touched
    s = body.Shape
    bb = s.BoundBox
    say("  solid valid: %s, solids: %d, volume %.1f cm3" % (s.isValid(), len(s.Solids), s.Volume / 1000))
    say("  size %.1f x %.1f x %.1f mm, z %.2f .. %.2f" % (bb.XLength, bb.YLength, bb.ZLength, bb.ZMin, bb.ZMax))
    ok &= s.isValid() and len(s.Solids) == 1
    # Probe points: is there plastic where there should be, and none where not?
    g = lambda alias: val(sh, alias)
    probes = [("cavity is empty", (100, 30, 3), False),
              ("roof", (100, 30, g("cover_h") - 0.3), True),
              ("wall", (g("outer_x0") + 0.5, 10, 3), True),
              ("bed chamfer", (g("outer_x0") + 0.1, 10, g("cover_h") - 0.1), False),
              ("tail slot", (g("tail_x"), g("outer_y0") + 0.5, 1.0), False),
              ("wall above tail slot", (g("tail_x"), g("outer_y0") + 0.5, 4.0), True)]
    for name, x, row, _s in G.KEYS:
        probes.append(("post " + name, (x, G.ROW_Y[row], g("pcb_t") + 0.2), True))
        probes.append(("no post below board top " + name, (x, G.ROW_Y[row], g("pcb_t") - 0.2), False))
    for i, (x, y) in enumerate(G.LED_XY, 1):
        probes.append(("LED %d hole" % i, (x, y, g("cover_h") - 0.3), False))
        probes.append(("LED %d tube" % i, (x + g("led_hole_d") / 2 + 0.3, y, g("pcb_t") + g("led_tube_gap") + 0.3), True))
        probes.append(("LED %d free" % i, (x, y, g("pcb_t") + g("led_tube_gap") - 0.3), False))
    bad = [n for n, p, want in probes if s.isInside(V(*p), 1e-4, False) != want]
    say("  %d probe points, wrong: %s" % (len(probes), bad or "none"))
    ok &= not bad
    if pcb_shape is not None:
        pb = pcb_shape.BoundBox
        say("  board model: x %.2f .. %.2f, y %.2f .. %.2f, z %.2f .. %.2f, %d solids"
            % (pb.XMin, pb.XMax, pb.YMin, pb.YMax, pb.ZMin, pb.ZMax, len(pcb_shape.Solids)))
        fits = (pb.XMin >= g("inner_x0") and pb.XMax <= g("inner_x1")
                and pb.YMin >= g("inner_y0") and pb.YMax <= g("inner_y1")
                and pb.ZMin > -0.1 and pb.ZMax <= g("cavity_top"))
        say("  board model lies inside the cavity: %s (headroom %.2f mm)"
            % (fits, g("cavity_top") - pb.ZMax))
        common = s.common(pcb_shape)
        say("  overlap with the board model: %.3f mm3" % common.Volume)
        ok &= fits and common.Volume < 0.05
    say("--- %s" % ("all checks passed" if ok else "CHECKS FAILED"))
    return ok


def dress(doc, body):
    """Colours and a preview picture - only when run inside the FreeCAD GUI."""
    import FreeCADGui as Gui
    body.ViewObject.ShapeColor = (0.12, 0.12, 0.13)
    pcb = doc.getObject("PCB")
    if pcb:
        pcb.ViewObject.ShapeColor = (0.10, 0.45, 0.25)
    view = Gui.ActiveDocument.ActiveView
    prefix = os.environ.get("COVER_PNG")        # e.g. ../cover/preview -> preview-top.png ...
    if prefix:
        if pcb:
            pcb.ViewObject.Visibility = False
        view.setViewDirection((-0.35, 0.55, 0.75))          # looking up into the cavity
        view.fitAll()
        view.saveImage(prefix + "-underside.png", 2400, 900, "White")
        if pcb:
            pcb.ViewObject.Visibility = True
            body.ViewObject.Transparency = 70
            view.setViewDirection((0.35, 0.55, -0.75))
            view.fitAll()
            view.saveImage(prefix + "-on-board.png", 2400, 900, "White")
            body.ViewObject.Transparency = 0
    view.viewIsometric()
    view.fitAll()


def main():
    doc = App.newDocument("TouchImitatorCover")
    doc.License = "Apache-2.0"
    doc.LicenseURL = "https://www.apache.org/licenses/LICENSE-2.0"
    sh, body = build(doc)

    notes = doc.addObject("App::TextDocument", "ReadMe")
    notes.Label = "ReadMe"
    notes.Text = NOTES

    pcb_shape = None
    if PCB_STEP and os.path.exists(PCB_STEP):
        pcb_shape = Part.read(PCB_STEP)
        pcb = doc.addObject("Part::Feature", "PCB")
        pcb.Label = "PCB (reference)"
        pcb.Shape = pcb_shape
    doc.recompute()

    ok = check(doc, sh, body, pcb_shape)
    if App.GuiUp:
        dress(doc, body)

    os.makedirs(OUT_DIR, exist_ok=True)
    base = os.path.join(OUT_DIR, NAME)
    if os.path.exists(base + ".FCStd"):         # otherwise FreeCAD leaves a .FCBak behind
        os.remove(base + ".FCStd")
    doc.saveAs(base + ".FCStd")
    body.Shape.exportStep(base + ".step")
    flipped = body.Shape.copy()
    flipped.rotate(V(0, 0, 0), V(1, 0, 0), 180)                 # roof down
    flipped.translate(V(0, 0, -flipped.BoundBox.ZMin))
    import MeshPart
    mesh = MeshPart.meshFromShape(Shape=flipped, LinearDeflection=0.02, AngularDeflection=0.2)
    mesh.write(base + ".stl")
    say("wrote", os.path.normpath(base) + ".FCStd / .step / .stl")
    return ok


result = main()
if App.GuiUp:                   # run as "freecad gen_cover.py": leave the GUI again
    os._exit(0 if result else 1)
if not result:
    os._exit(1)
