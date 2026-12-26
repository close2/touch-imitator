#!/usr/bin/env python3
"""Build the board from design.py with KiCad's pcbnew module.

    gen_pcb.py place            footprints, outline, keep-outs, fixed tracks
    gen_pcb.py dsn  <file.dsn>  export for the autorouter
    gen_pcb.py ses  <file.ses>  read the routed tracks back, pour ground, save
    gen_pcb.py finish           redo ground vias and areas on the routed board

Run with the system Python that can `import pcbnew`.
"""

import json
import math
import os
import sys

import pcbnew

import design as d
import geometry as g

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.normpath(os.path.join(HERE, "..", "kicad"))
PCB = os.path.join(OUT, d.PROJECT + ".kicad_pcb")
PRO = os.path.join(OUT, d.PROJECT + ".kicad_pro")
OX, OY = 40.0, 90.0          # where the board origin sits on the KiCad page
FP_DIRS = {d.PROJECT: os.path.join(OUT, d.PROJECT + ".pretty")}

mm = pcbnew.FromMM


def P(x, y):
    """Board coordinates (y up) -> KiCad position."""
    return pcbnew.VECTOR2I(mm(OX + x), mm(OY - y))


def to_board(pos):
    return pcbnew.ToMM(pos.x) - OX, OY - pcbnew.ToMM(pos.y)


NETCLASSES = [
    # name, clearance, track, via diameter, via drill, patterns
    ("Power", 0.2, 0.4, 0.8, 0.4, ["GND", "+3V3", "+5V", "VSYS", "VBAT"]),
    ("TouchPad", 1.0, 0.25, 0.6, 0.3, ["PAD_*"]),
]


def patch_project():
    j = json.load(open(PRO))
    rules = j["board"]["design_settings"]["rules"]
    rules.update({"min_copper_edge_clearance": 0.2, "min_clearance": 0.15,
                  "min_track_width": 0.15, "min_hole_clearance": 0.2,
                  "min_text_height": 0.5, "min_text_thickness": 0.06})
    sev = j["board"]["design_settings"].setdefault("rule_severities", {})
    sev.update({"lib_footprint_mismatch": "ignore", "lib_footprint_issues": "ignore"})
    base = dict(j["net_settings"]["classes"][0])
    classes = [base]
    patterns = []
    for name, clr, track, vd, vdrill, pats in NETCLASSES:
        c = dict(base)
        c.update({"name": name, "clearance": clr, "track_width": track,
                  "via_diameter": vd, "via_drill": vdrill, "priority": len(classes) - 1})
        classes.append(c)
        patterns += [{"netclass": name, "pattern": p} for p in pats]
    j["net_settings"]["classes"] = classes
    j["net_settings"]["netclass_patterns"] = patterns
    j["board"]["design_settings"]["defaults"] = j["board"]["design_settings"].get("defaults", {})
    json.dump(j, open(PRO, "w"), indent=2)


# ------------------------------------------------------------------ helpers ---

class Builder:
    def __init__(self, board):
        self.b = board
        self.nets = {}

    def net(self, name):
        if name not in self.nets:
            ni = self.b.FindNet(name)
            if ni is None:
                ni = pcbnew.NETINFO_ITEM(self.b, name)
                self.b.Add(ni)
            self.nets[name] = ni
        return self.nets[name]

    def footprint(self, part):
        lib, name = part.fp.split(":")
        path = FP_DIRS.get(lib, "/usr/share/kicad/footprints/%s.pretty" % lib)
        fp = pcbnew.FootprintLoad(path, name)
        if fp is None:
            raise RuntimeError("footprint not found: " + part.fp)
        fp.SetFPID(pcbnew.LIB_ID(lib, name))
        fp.SetReference(part.ref)
        fp.SetValue(part.value)
        fp.SetPosition(P(*part.pos))
        fp.SetOrientationDegrees(part.rot)
        fp.SetPath(pcbnew.KIID_PATH("/" + part.uuid))
        fp.SetSheetname("/")
        fp.SetSheetfile(d.PROJECT + ".kicad_sch")
        for key, val in (("MPN", part.mpn), ("Source", part.src), ("Description", part.note)):
            if val:
                fp.SetField(key, val)
                f = fp.GetField(key)
                if f is not None:
                    f.SetVisible(False)
        if part.ref[0] not in "UJD":
            # dense board: these designators go on the assembly (Fab) layer only
            r = fp.Reference()
            r.SetLayer(pcbnew.F_Fab)
            r.SetPosition(fp.GetPosition())
            r.SetTextSize(pcbnew.VECTOR2I(mm(0.6), mm(0.6)))
            r.SetTextThickness(mm(0.09))
        for pad in fp.Pads():
            netname = part.pins.get(pad.GetNumber())
            if netname:
                pad.SetNet(self.net(netname))
        self.b.Add(fp)
        return fp

    def track(self, pts, net, width=0.25, layer=pcbnew.F_Cu, lock=True):
        for a, b_ in zip(pts, pts[1:]):
            t = pcbnew.PCB_TRACK(self.b)
            t.SetStart(P(*a))
            t.SetEnd(P(*b_))
            t.SetWidth(mm(width))
            t.SetLayer(layer)
            t.SetNet(self.net(net))
            t.SetLocked(lock)
            self.b.Add(t)

    def via(self, pos, net, dia=0.6, drill=0.3, lock=True):
        v = pcbnew.PCB_VIA(self.b)
        v.SetPosition(P(*pos))
        v.SetViaType(pcbnew.VIATYPE_THROUGH)
        v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
        v.SetDrill(mm(drill))
        v.SetWidth(pcbnew.F_Cu, mm(dia))
        v.SetNet(self.net(net))
        v.SetLocked(lock)
        self.b.Add(v)

    def shape_line(self, a, b_, layer, width=0.1):
        s = pcbnew.PCB_SHAPE(self.b)
        s.SetShape(pcbnew.SHAPE_T_SEGMENT)
        s.SetStart(P(*a))
        s.SetEnd(P(*b_))
        s.SetLayer(layer)
        s.SetWidth(mm(width))
        self.b.Add(s)

    def shape_arc(self, a, mid, b_, layer, width=0.1):
        s = pcbnew.PCB_SHAPE(self.b)
        s.SetShape(pcbnew.SHAPE_T_ARC)
        s.SetArcGeometry(P(*a), P(*mid), P(*b_))
        s.SetLayer(layer)
        s.SetWidth(mm(width))
        self.b.Add(s)

    def text(self, txt, pos, layer=pcbnew.F_SilkS, size=1.0, bold=False):
        t = pcbnew.PCB_TEXT(self.b)
        t.SetText(txt)
        t.SetPosition(P(*pos))
        t.SetLayer(layer)
        t.SetTextSize(pcbnew.VECTOR2I(mm(size), mm(size)))
        t.SetTextThickness(mm(size * (0.2 if bold else 0.15)))
        t.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_CENTER)
        self.b.Add(t)

    def zone(self, pts, layers, net=None, keepout=None, name=""):
        z = pcbnew.ZONE(self.b)
        ls = pcbnew.LSET()
        for layer in layers:
            ls.AddLayer(layer)
        z.SetLayerSet(ls)
        z.SetZoneName(name)
        outline = z.Outline()
        outline.NewOutline()
        for x, y in pts:
            outline.Append(mm(OX + x), mm(OY - y))
        if keepout:
            z.SetIsRuleArea(True)
            z.SetDoNotAllowTracks("tracks" in keepout)
            z.SetDoNotAllowVias("vias" in keepout)
            z.SetDoNotAllowZoneFills("pour" in keepout)
            z.SetDoNotAllowPads(False)
            z.SetDoNotAllowFootprints(False)
        else:
            z.SetNet(self.net(net))
            z.SetMinThickness(mm(0.25))
            z.SetLocalClearance(mm(0.3))
            z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
            z.SetThermalReliefGap(mm(0.3))
            z.SetThermalReliefSpokeWidth(mm(0.4))
            z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
        self.b.Add(z)
        return z


def pad_pos(fp, number):
    for pad in fp.Pads():
        if pad.GetNumber() == number:
            return to_board(pad.GetPosition())
    raise KeyError(number)


def circle_pts(cx, cy, r, n=32):
    return [(cx + r * math.cos(2 * math.pi * i / n), cy + r * math.sin(2 * math.pi * i / n))
            for i in range(n)]


def ring_pts(cx, cy, r_in, r_out, a0, a1, step=10):
    """Half-ring as a simple polygon (keep-out areas with holes do not export well)."""
    n = int((a1 - a0) / step)
    angles = [math.radians(a0 + i * step) for i in range(n + 1)]
    outer = [(cx + r_out * math.cos(a), cy + r_out * math.sin(a)) for a in angles]
    inner = [(cx + r_in * math.cos(a), cy + r_in * math.sin(a)) for a in reversed(angles)]
    return outer + inner


# -------------------------------------------------------------------- place ---

def place():
    if os.path.exists(PCB):
        os.replace(PCB, PCB + ".prev")
    board = pcbnew.NewBoard(PCB)
    pcbnew.SaveBoard(PCB, board)
    patch_project()
    board = pcbnew.LoadBoard(PCB)
    board.GetDesignSettings().m_CopperEdgeClearance = mm(0.2)
    B = Builder(board)
    fps = {p.ref: B.footprint(p) for p in d.PARTS}

    # outline: a rectangle with the rear left corner left away for the cell.
    # Every corner is a right angle, rounded with its own radius.
    x0, x1, y0, y1, r = g.BOARD_X0, g.BOARD_X1, g.BOARD_Y0, g.BOARD_Y1, g.BOARD_R
    nx, ny, nr = g.NOTCH_X1, g.NOTCH_Y0, g.NOTCH_R
    corners = [((x0, y0), r), ((x1, y0), r), ((x1, y1), r), ((nx, y1), nr), ((nx, ny), nr),
               ((x0, ny), nr)]
    E = pcbnew.Edge_Cuts
    n = len(corners)
    ends = []
    for i, (v, cr) in enumerate(corners):
        p, q = corners[i - 1][0], corners[(i + 1) % n][0]
        din = [(v[j] - p[j]) / math.dist(v, p) for j in (0, 1)]
        dout = [(q[j] - v[j]) / math.dist(q, v) for j in (0, 1)]
        k = cr * (1 - math.sqrt(0.5))
        a = (v[0] - cr * din[0], v[1] - cr * din[1])
        b_ = (v[0] + cr * dout[0], v[1] + cr * dout[1])
        mid = (v[0] + k * (dout[0] - din[0]), v[1] + k * (dout[1] - din[1]))
        B.shape_arc(a, mid, b_, E)
        ends.append((a, b_))
    for i in range(n):
        B.shape_line(ends[i][1], ends[(i + 1) % n][0], E)

    # touch pads: fixed link relay -> via -> pad, and a keep-out above each pad
    for i, (name, kx, row, side) in enumerate(g.KEYS):
        ky = g.ROW_Y[row]
        relay = fps["K%d" % (i + 1)]
        p4 = pad_pos(relay, "4")
        if side == "left":
            via = (kx - 4.9, p4[1])
        elif side == "right":
            via = (kx + 4.9, p4[1])
        else:
            via = (p4[0], ky + 4.9)
        net = "PAD_" + name
        B.track([p4, via], net)
        B.via(via, net)
        B.zone(circle_pts(kx, ky, 4.3), [pcbnew.F_Cu], keepout=("tracks", "vias", "pour"),
               name="clear above " + name)
        # ... widened to 0.5 mm beyond the pad edge, except where the link comes in
        a = math.degrees(math.atan2(via[1] - ky, via[0] - kx))
        B.zone(ring_pts(kx, ky, 4.0, g.PAD_D / 2 + 0.5, a + 14, a + 346, step=8),
               [pcbnew.F_Cu], keepout=("tracks", "vias", "pour"), name="clear above " + name)
        # and a 2 mm ring around it on the glass side, so no track runs beside the pad
        for a0 in (0, 180):
            B.zone(ring_pts(kx, ky, g.PAD_D / 2 + 0.25, g.PAD_D / 2 + 2.0, a0, a0 + 180),
                   [pcbnew.B_Cu], keepout=("tracks", "vias", "pour"), name="ring " + name)

    # sensors: fixed +3V3 spine through the gaps between the cut-outs
    for dname, dx, row, _side in g.DIGITS:
        dy = g.ROW_Y[row]
        spine = [(1.7, 4.2), (1.35, 3.4), (1.0, 2.6), (1.0, 1.9), (1.35, 1.125), (1.7, 0.5),
                 (1.7, -0.5), (1.35, -1.125), (1.0, -1.9), (1.0, -2.6), (1.35, -3.4), (1.7, -4.2)]
        B.track([(dx + x, dy + y) for x, y in spine], "+3V3")
        for y in (g.SEG_BF_Y, -g.SEG_BF_Y):
            B.track([(dx - 0.5, dy + y), (dx + 0.5, dy + y)], "+3V3", width=0.6)

    # nothing but glass-fibre under the antenna
    ax0, ax1 = g.MODULE_X0 - 0.6, g.MODULE_X0 + g.ANTENNA_LEN
    B.zone([(ax0, g.MODULE_Y0 - 0.6), (ax1, g.MODULE_Y0 - 0.6), (ax1, g.BOARD_Y1), (ax0, g.BOARD_Y1)],
           [pcbnew.F_Cu, pcbnew.B_Cu], keepout=("tracks", "vias", "pour"), name="antenna")

    # silkscreen
    B.text("touch-imitator rev A, battery", (76, 33.3), size=1.5, bold=True)
    B.text("AEG HK634250XB - copper pads face the glass", (80, 30.8), size=1.0)
    B.text("BACK OF HOB", (98, 34.6), size=0.8)
    B.text("3V3 / collector side of each sensor: towards the digit centre line, see README",
           (62, 28.2), size=0.8)
    for dname, dx, row, _side in g.DIGITS:
        B.text(dname, (dx - 4.2, g.ROW_Y[row] + 4.6), size=0.8)

    pcbnew.SaveBoard(PCB, board)
    print("placed %d footprints, %d nets" % (len(fps), board.GetNetCount() - 1))


# -------------------------------------------------------------------- route ---

def export_dsn(path):
    board = pcbnew.LoadBoard(PCB)
    ok = pcbnew.ExportSpecctraDSN(board, path)
    print("DSN export:", ok)
    return 0 if ok else 1


def stitch(board, B, dia=0.8, drill=0.4, pitch=4.0):
    """Ground vias for the areas on the glass side, set after routing.

    A via goes onto an existing top-side ground track inside a ground strip,
    wherever it keeps its distance from everything else on both layers.  The
    design rule check afterwards is the judge; this only finds candidates.
    """
    r = dia / 2
    tracks, vias = [], []
    for t in board.Tracks():
        if t.Type() == pcbnew.PCB_VIA_T:
            vias.append((to_board(t.GetPosition()), t.GetWidth(pcbnew.F_Cu) / 1e6, t.GetNetname()))
        else:
            tracks.append((to_board(t.GetStart()), to_board(t.GetEnd()), t.GetWidth() / 1e6,
                           t.GetNetname(), t.GetLayer()))
    boxes = []                                   # pads, and holes cut into the board
    for fp in board.GetFootprints():
        for pad in fp.Pads():
            bb = pad.GetBoundingBox()
            boxes.append((to_board(bb.GetOrigin()), to_board(bb.GetEnd()), 0.3))
        for item in fp.GraphicalItems():
            if item.GetLayer() == pcbnew.Edge_Cuts:
                bb = item.GetBoundingBox()
                boxes.append((to_board(bb.GetOrigin()), to_board(bb.GetEnd()), 0.5))

    def seg_dist(p, a, b_):
        dx, dy = b_[0] - a[0], b_[1] - a[1]
        n = dx * dx + dy * dy
        u = 0 if n == 0 else max(0, min(1, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / n))
        return math.dist(p, (a[0] + u * dx, a[1] + u * dy))

    def free(p):
        for a, b_, w, net, _layer in tracks:
            if net != "GND" and seg_dist(p, a, b_) < r + w / 2 + (1.0 if net.startswith("PAD_") else 0.25):
                return False
        for q, d_, net in vias:
            if math.dist(p, q) < r + d_ / 2 + (0.6 if net == "GND" else 0.3):
                return False
        for (ax, ay), (bx, by), margin in boxes:
            x0, x1, y0, y1 = min(ax, bx), max(ax, bx), min(ay, by), max(ay, by)
            if math.hypot(max(x0 - p[0], 0, p[0] - x1), max(y0 - p[1], 0, p[1] - y1)) < r + margin:
                return False
        return True

    placed = []
    for a, b_, w, net, layer in tracks:
        if net != "GND" or layer != pcbnew.F_Cu:
            continue
        steps = max(1, int(math.dist(a, b_) / 0.5))
        for i in range(steps + 1):
            p = (a[0] + (b_[0] - a[0]) * i / steps, a[1] + (b_[1] - a[1]) * i / steps)
            inside = any(x0 + 1.0 < p[0] < x1 - 1.0 for x0, x1 in g.GROUND_STRIPS) \
                and g.BOARD_Y0 + 1.2 < p[1] < g.BOARD_Y1 - 1.2
            if inside and all(math.dist(p, q) >= pitch for q in placed) and free(p):
                B.via(p, "GND", dia=dia, drill=drill, lock=True)   # locked = ours
                vias.append((p, dia, "GND"))
                placed.append(p)
    print("ground vias on tracks: %d" % len(placed))
    return free, placed, vias


def import_ses(path):
    board = pcbnew.LoadBoard(PCB)
    ok = pcbnew.ImportSpecctraSES(board, path)
    print("SES import:", ok)
    finish(board)
    return 0 if ok else 1


def finish(board):
    """Ground vias and ground areas on a routed board.  Can be run again."""
    B = Builder(board)
    have = {z.GetZoneName() for z in board.Zones()}
    stitched = any(t.Type() == pcbnew.PCB_VIA_T and t.IsLocked() and t.GetNetname() == "GND"
                   for t in board.Tracks())
    add = lambda pts, layers, name: name in have or B.zone(pts, layers, net="GND", name=name)
    # ground pours around the controller only - none near the touch pads
    gx0, gx1 = g.MODULE_X0 + g.ANTENNA_LEN + 0.5, 164.2
    gy0, gy1 = 13.6, g.BOARD_Y1 - 0.6
    pts = [(gx0, gy0), (gx1, gy0), (gx1, gy1), (gx0, gy1)]
    add(pts, [pcbnew.F_Cu], "GND top")
    add(pts, [pcbnew.B_Cu], "GND bottom")
    # Ground strips: copper on both sides.  The top side reaches the ground
    # pins of the parts by itself; vias then tie the glass side to it.
    for i, (sx0, sx1) in enumerate(g.GROUND_STRIPS):
        pts = [(sx0, g.BOARD_Y0 + 0.5), (sx1, g.BOARD_Y0 + 0.5),
               (sx1, g.BOARD_Y1 - 0.5), (sx0, g.BOARD_Y1 - 0.5)]
        add(pts, [pcbnew.B_Cu], "GND strip %d" % (i + 1))
        add(pts, [pcbnew.F_Cu], "GND strip %d top" % (i + 1))
    if not stitched:
        free, placed, vias = stitch(board, B)
        zone = {z.GetZoneName(): z for z in board.Zones()}
        glass = [zone["GND strip %d" % (i + 1)] for i in range(len(g.GROUND_STRIPS))]
        top = [zone["GND strip %d top" % (i + 1)] for i in range(len(g.GROUND_STRIPS))]
        # First fill keeps every piece of copper on the glass side, also those
        # without a connection, so that we can see where a via would rescue one.
        for z in glass:
            z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_NEVER)
        pcbnew.ZONE_FILLER(board).Fill(board.Zones())
        rim = 0.4 + 0.2                          # via radius and a little copper around it
        n = 0
        for (sx0, sx1), zt, zg in zip(g.GROUND_STRIPS, top, glass):
            y = g.BOARD_Y0 + 1.5
            while y < g.BOARD_Y1 - 1.5:
                x = sx0 + 1.2
                while x < sx1 - 1.2:
                    probe = [(x, y), (x + rim, y), (x - rim, y), (x, y + rim), (x, y - rim)]
                    if all(zt.HitTestFilledArea(pcbnew.F_Cu, P(*q)) and
                           zg.HitTestFilledArea(pcbnew.B_Cu, P(*q)) for q in probe) \
                            and all(math.dist((x, y), q) >= 2.5 for q in placed) and free((x, y)):
                        B.via((x, y), "GND", dia=0.8, drill=0.4, lock=True)
                        placed.append((x, y))
                        vias.append(((x, y), 0.8, "GND"))
                        n += 1
                    x += 0.5
                y += 0.5
        print("ground vias between the two sides: %d" % n)
        for z in glass:
            z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    for z in board.Zones():
        if z.GetZoneName().startswith("GND strip"):
            z.CalculateFilledArea()
            print("%s: %.0f mm2 of copper" % (z.GetZoneName(), z.GetFilledArea() / 1e12))
    pcbnew.SaveBoard(PCB, board)
    tracks = [t for t in board.Tracks()]
    vias = sum(1 for t in tracks if t.Type() == pcbnew.PCB_VIA_T)
    print("board saved: %d track segments, %d vias" % (len(tracks) - vias, vias))


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "place"
    if cmd == "place":
        place()
    elif cmd == "dsn":
        sys.exit(export_dsn(sys.argv[2]))
    elif cmd == "ses":
        sys.exit(import_ses(sys.argv[2]))
    elif cmd == "finish":
        finish(pcbnew.LoadBoard(PCB))
    else:
        sys.exit(__doc__)
