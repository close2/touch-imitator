#!/usr/bin/env python3
"""Write the KiCad schematic and the project symbol library from design.py.

Every pin gets a short wire and a net label (or a power symbol), so the sheet
reads like an annotated netlist grouped by function.
"""

import copy
import math
import os
import sys

import design as d
from sexp import S, Sym, dump, find, first, parse

KICAD_SYMBOLS = "/usr/share/kicad/symbols/"
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "kicad")
ROOT_UUID = d.uid("sheet", "root")
STUB = 2.54
_libs = {}


def font(size=1.27, hide=False, justify=None):
    e = S("effects", S("font", S("size", size, size)))
    if justify:
        e.append(S("justify", *[Sym(j) for j in justify.split()]))
    if hide:
        e.append(S("hide", Sym("yes")))
    return e


def prop(name, value, x, y, angle=0, hide=False, justify=None, size=1.27):
    return S("property", name, value, S("at", x, y, angle), S("show_name", Sym("no")),
             S("do_not_autoplace", Sym("no")), font(size, hide, justify))


# ----------------------------------------------------------------- symbols ---

def load_lib(name):
    if name not in _libs:
        _libs[name] = parse(open(KICAD_SYMBOLS + name + ".kicad_sym").read())
    return _libs[name]


def lib_symbol(lib, name):
    """Return a self-contained copy of a library symbol ('extends' resolved)."""
    for s in find(load_lib(lib), "symbol"):
        if s[1] == name:
            ext = first(s, "extends")
            if not ext:
                return copy.deepcopy(s)
            base = lib_symbol(lib, ext[1])
            base[1] = name
            for sub in find(base, "symbol"):
                sub[1] = name + sub[1][len(ext[1]):]
            mine = {p[1]: p for p in find(s, "property")}
            out = []
            for item in base:
                if isinstance(item, list) and item[0] == "property" and item[1] in mine:
                    out.append(copy.deepcopy(mine.pop(item[1])))
                else:
                    out.append(item)
            return out
    raise KeyError(lib + ":" + name)


def pin_node(number, name, kind, x, y, angle, length=2.54):
    return S("pin", Sym(kind), Sym("line"), S("at", x, y, angle), S("length", length),
             S("name", name, font()), S("number", number, font()))


def sym_header(name, refdes, descr, hide_numbers=False):
    s = S("symbol", name)
    if hide_numbers:
        s.append(S("pin_numbers", S("hide", Sym("yes"))))
    s += [S("pin_names", S("offset", 1.016)), S("exclude_from_sim", Sym("no")),
          S("in_bom", Sym("yes")), S("on_board", Sym("yes")), S("in_pos_files", Sym("yes")),
          S("duplicate_pin_numbers_are_jumpers", Sym("no")),
          prop("Reference", refdes, 0, 0), prop("Value", name, 0, 0),
          prop("Footprint", "", 0, 0, hide=True), prop("Datasheet", "", 0, 0, hide=True),
          prop("Description", descr, 0, 0, hide=True)]
    return s


def box_symbol(name, descr, left=(), right=(), top=(), bottom=(), width=20.32, tb_x=0.0,
               tb_pitch=2.54):
    """A plain rectangle with pins: each pin is (number, name, electrical type)."""
    rows = max(len(left), len(right), 1)
    h = (rows + 1) * 2.54
    w = width
    s = sym_header(name, "U", descr)
    body = S("symbol", name + "_0_1",
             S("rectangle", S("start", -w / 2, h / 2), S("end", w / 2, -h / 2),
               S("stroke", S("width", 0.254), S("type", Sym("default"))),
               S("fill", S("type", Sym("background")))))
    pins = S("symbol", name + "_1_1")
    for i, (num, pname, kind) in enumerate(left):
        pins.append(pin_node(num, pname, kind, -w / 2 - 2.54, h / 2 - 2.54 * (i + 1), 0))
    for i, (num, pname, kind) in enumerate(right):
        pins.append(pin_node(num, pname, kind, w / 2 + 2.54, h / 2 - 2.54 * (i + 1), 180))
    for i, (num, pname, kind) in enumerate(top):
        pins.append(pin_node(num, pname, kind, tb_x + (i - (len(top) - 1) / 2) * tb_pitch, h / 2 + 2.54, 270))
    for i, (num, pname, kind) in enumerate(bottom):
        pins.append(pin_node(num, pname, kind, tb_x + (i - (len(bottom) - 1) / 2) * tb_pitch, -h / 2 - 2.54, 90))
    s += [body, pins, S("embedded_fonts", Sym("no"))]
    return s


def custom_symbols():
    out = {}
    out["AP2115M-3.3"] = box_symbol(
        "AP2115M-3.3", "1 A low-dropout regulator, 3.3 V, SOIC-8",
        left=[("8", "VIN", "power_in"), ("5", "EN", "input")],
        right=[("1", "VOUT", "power_out"), ("2", "NC", "no_connect"),
               ("3", "NC", "no_connect"), ("4", "NC", "no_connect")],
        bottom=[("6", "GND", "power_in"), ("7", "GND", "power_in")], width=15.24, tb_x=-1.27, tb_pitch=5.08)
    out["TJA1050T"] = box_symbol(
        "TJA1050T", "High-speed CAN transceiver, 5 V, SOIC-8",
        left=[("1", "TXD", "input"), ("4", "RXD", "output"), ("8", "S", "input")],
        right=[("7", "CANH", "bidirectional"), ("6", "CANL", "bidirectional"),
               ("5", "Vref", "passive")],
        top=[("3", "VCC", "power_in")], bottom=[("2", "GND", "power_in")], width=20.32, tb_x=2.54)

    pt = lib_symbol("Device", "Q_Photo_NPN")
    pt[1] = "PT26-21C"
    for sub in find(pt, "symbol"):
        sub[1] = "PT26-21C" + sub[1][len("Q_Photo_NPN"):]
        for p in find(sub, "pin"):
            num = first(p, "number")
            num[1] = {"1": "2", "2": "1"}[num[1]]      # data sheet: 1 = emitter, 2 = collector
    for p in find(pt, "property"):
        if p[1] == "Value":
            p[2] = "PT26-21C"
        if p[1] == "Description":
            p[2] = "Reverse-mount NPN phototransistor, pin 1 emitter, pin 2 collector"
    out["PT26-21C"] = pt

    tp = sym_header("TouchPad", "TP", "Copper pad that imitates a finger when grounded",
                    hide_numbers=True)
    tp += [S("symbol", "TouchPad_0_1",
             S("circle", S("center", 5.08, 0), S("radius", 2.54),
               S("stroke", S("width", 0.254), S("type", Sym("default"))),
               S("fill", S("type", Sym("background"))))),
           S("symbol", "TouchPad_1_1", pin_node("1", "pad", "passive", 0, 0, 0)),
           S("embedded_fonts", Sym("no"))]
    for p in find(tp, "symbol")[1][2:]:
        first(p, "name")[2] = font(hide=True)
    out["TouchPad"] = tp
    return out


CUSTOM = custom_symbols()


def get_symbol(lib_id):
    lib, name = lib_id.split(":")
    return copy.deepcopy(CUSTOM[name]) if lib == d.PROJECT else lib_symbol(lib, name)


def symbol_pins(sym):
    pins = []
    for sub in find(sym, "symbol"):
        for p in find(sub, "pin"):
            at = first(p, "at")
            pins.append((first(p, "number")[1], float(at[1]), float(at[2]), float(at[3])))
    return pins


def rot(x, y, deg):
    c, s = round(math.cos(math.radians(deg))), round(math.sin(math.radians(deg)))
    return x * c - y * s, x * s + y * c


def r2(v):
    return round(v, 3)


# --------------------------------------------------------------- schematic ---

class Sheet:
    def __init__(self):
        self.items = []
        self.lib = {}
        self.npwr = 0
        self.pwr = []
        self.done = set()
        self.ends = {}          # (ref, pin) -> outer end of its stub

    def use(self, lib_id):
        if lib_id not in self.lib:
            s = get_symbol(lib_id)
            s[1] = lib_id
            self.lib[lib_id] = s
        return self.lib[lib_id]

    def wire(self, x1, y1, x2, y2):
        self.items.append(S("wire", S("pts", S("xy", r2(x1), r2(y1)), S("xy", r2(x2), r2(y2))),
                            S("stroke", S("width", 0), S("type", Sym("default"))),
                            S("uuid", d.uid("wire", x1, y1, x2, y2))))

    def label(self, net, x, y, out):
        just = {0: "left bottom", 90: "left bottom", 180: "right bottom", 270: "right bottom"}[out]
        self.items.append(S("label", net, S("at", r2(x), r2(y), out), font(justify=just),
                            S("uuid", d.uid("label", net, x, y))))

    def no_connect(self, x, y):
        self.items.append(S("no_connect", S("at", r2(x), r2(y)), S("uuid", d.uid("nc", x, y))))

    def text(self, x, y, txt, size):
        self.items.append(S("text", txt, S("exclude_from_sim", Sym("no")), S("at", r2(x), r2(y), 0),
                            font(size, justify="left bottom"), S("uuid", d.uid("text", txt))))

    def power(self, net, x, y, out):
        lib_id = d.POWER_NETS[net]
        self.use(lib_id)
        if net == "GND":
            angle = {270: 0, 0: 90, 90: 180, 180: 270}[out]
        else:
            angle = {90: 0, 180: 90, 270: 180, 0: 270}[out]
        self.npwr += 1
        # Two ground pins side by side: one "GND" caption is enough.
        crowded = any(n == net and abs(px - x) < 4 and abs(py - y) < 0.1 for n, px, py in self.pwr)
        self.pwr.append((net, x, y))
        ref = "#PWR%03d" % self.npwr
        dx, dy = rot(1, 0, out)
        dist = 6.0 if out in (0, 180) else 4.6
        fa = 90 if angle in (90, 270) else 0
        self.items.append(S(
            "symbol", S("lib_id", lib_id), S("at", r2(x), r2(y), angle), S("unit", 1),
            S("body_style", 1), S("exclude_from_sim", Sym("no")), S("in_bom", Sym("yes")),
            S("on_board", Sym("yes")), S("in_pos_files", Sym("yes")), S("dnp", Sym("no")),
            S("uuid", d.uid("pwr", ref)),
            prop("Reference", ref, r2(x), r2(y), 0, hide=True),
            prop("Value", net, r2(x + dx * dist), r2(y - dy * dist), fa, size=1.0, hide=crowded),
            prop("Footprint", "", r2(x), r2(y), 0, hide=True),
            prop("Datasheet", "", r2(x), r2(y), 0, hide=True),
            prop("Description", "", r2(x), r2(y), 0, hide=True),
            S("pin", "1", S("uuid", d.uid("pwrpin", ref))),
            S("instances", S("project", d.PROJECT,
                             S("path", "/" + ROOT_UUID, S("reference", ref), S("unit", 1))))))

    def connect(self, net, ex, ey, out, stub=STUB, quiet=False):
        """Hang a stub with a label or power symbol on a pin end; return its far end."""
        key = (r2(ex), r2(ey))
        if key in self.done:
            return None
        self.done.add(key)
        if net is None:
            self.no_connect(ex, ey)
            return None
        dx, dy = rot(stub, 0, out)
        x2, y2 = ex + dx, ey - dy
        self.wire(ex, ey, x2, y2)
        if quiet:
            return x2, y2
        if net in d.POWER_NETS:
            self.power(net, x2, y2, out)
        else:
            self.label(net, x2, y2, out)
        return x2, y2

    def place(self, ref, value, lib_id, sx, sy, srot, pins, fields, on_board=True, uu=None,
              quiet=()):
        sym = self.use(lib_id)
        spins = symbol_pins(sym)
        horiz = [p for p in spins if p[3] in (0, 180)]
        vertical_two_pin = len(spins) == 2 and not horiz
        fa = 90 if srot in (90, 270) else 0
        if len(spins) <= 2:
            if vertical_two_pin == (srot in (0, 180)):   # drawn upright
                rp, vp, just = (sx + 2.3, sy - 1.3), (sx + 2.3, sy + 1.3), "left"
            else:
                rp, vp, just = (sx, sy - 3.2), (sx, sy + 3.4), None
            if lib_id.endswith("PT26-21C"):
                rp, vp, just = (sx + 4.6, sy - 1.3), (sx + 4.6, sy + 1.3), "left"
            if lib_id.endswith("TouchPad"):
                rp, vp, just = (sx + 5.08, sy - 4.2), (sx + 5.08, sy + 4.4), None
        else:
            xs = [p[1] for p in spins]
            ys = [p[2] for p in horiz] or [p[2] for p in spins]
            rp = (sx + min(xs) + 2.54, sy - max(ys) - 4.2)
            vp = (sx + min(xs) + 2.54, sy - min(ys) + 4.6)
            just = "left"
            has_top = any(p[3] == 270 for p in spins)
            has_bottom = any(p[3] == 90 for p in spins)
            # Value next to the reference, above the body: below it would sit
            # on the ground pin.
            if has_top:
                vp = (sx + max(p[1] for p in spins if p[3] == 270) + 2.2, rp[1])
            elif has_bottom:
                vp = (rp[0] + 6.35, rp[1])
            if lib_id.startswith("Connector_Generic"):   # turned round: pins leave to the right
                py = [sy - rot(p[1], p[2], srot)[1] for p in spins]
                rp = (sx - 2.54, min(py) - 3.4)
                vp = (sx - 2.54, max(py) + 3.8)
        if srot == 180 and just:                         # KiCad mirrors the justification too
            just = {"left": "right", "right": "left"}[just]
        node = S("symbol", S("lib_id", lib_id), S("at", r2(sx), r2(sy), srot), S("unit", 1),
                 S("body_style", 1), S("exclude_from_sim", Sym("no")),
                 S("in_bom", Sym("yes" if on_board else "no")),
                 S("on_board", Sym("yes" if on_board else "no")),
                 S("in_pos_files", Sym("yes")), S("dnp", Sym("no")),
                 S("uuid", uu or d.uid("sym", ref)),
                 prop("Reference", ref, r2(rp[0]), r2(rp[1]), fa, justify=just,
                      hide=ref.startswith("#")),
                 prop("Value", value, r2(vp[0]), r2(vp[1]), fa, justify=just,
                      hide=ref.startswith("#")))
        for name, val in fields:
            node.append(prop(name, val, r2(sx), r2(sy), 0, hide=True))
        seen = set()
        for num, px, py, pa in spins:
            if num in seen:
                continue
            seen.add(num)
            node.append(S("pin", num, S("uuid", d.uid("pin", ref, num))))
        node.append(S("instances", S("project", d.PROJECT,
                                     S("path", "/" + ROOT_UUID, S("reference", ref), S("unit", 1)))))
        self.items.append(node)
        for num, px, py, pa in spins:
            if num not in pins:
                raise KeyError("%s: no net given for pin %s" % (ref, num))
            x, y = rot(px, py, srot)
            out = int((pa + srot + 180) % 360)
            end = self.connect(pins[num], sx + x, sy - y, out, quiet=num in quiet)
            if end:
                self.ends[(ref, num)] = end

    def build(self):
        lib = S("lib_symbols", *[self.lib[k] for k in sorted(self.lib)])
        doc = S("kicad_sch", S("version", 20260306), S("generator", "touch_imitator_gen"),
                S("generator_version", "10.0"), S("uuid", ROOT_UUID), S("paper", "A1"),
                S("title_block", S("title", "Touch imitator for AEG HK634250XB"),
                  S("date", "2026-12-25"), S("rev", "A"),
                  S("comment", 1, "Generated from hardware/gen/design.py - edit that file, not this one"),
                  S("comment", 2, "Concept stage: nothing here has been tested on the hob")),
                lib)
        doc += self.items
        doc += [S("sheet_instances", S("path", "/", S("page", "1"))), S("embedded_fonts", Sym("no"))]
        return doc


def main():
    os.makedirs(OUT, exist_ok=True)
    sh = Sheet()
    for p in d.PARTS:
        fields = [("Footprint", p.fp), ("Datasheet", ""), ("Description", p.note),
                  ("MPN", p.mpn), ("Source", p.src)]
        sh.place(p.ref, p.value, p.sym, p.sch[0], p.sch[1], p.srot, p.pins, fields, uu=p.uuid,
                 quiet=p.quiet)
    for ra, pa, rb, pb in d.LINKS:
        (x1, y1), (x2, y2) = sh.ends[(ra, str(pa))], sh.ends[(rb, str(pb))]
        if abs(x1 - x2) > 1e-6 and abs(y1 - y2) > 1e-6:
            raise ValueError("link %s.%s - %s.%s is not straight" % (ra, pa, rb, pb))
        sh.wire(x1, y1, x2, y2)
    for i, (net, (x, y), frot) in enumerate(d.FLAGS):
        sh.place("#FLG%02d" % (i + 1), "PWR_FLAG", "power:PWR_FLAG", x, y, frot, {"1": net},
                 [("Footprint", ""), ("Datasheet", ""), ("Description", "")], on_board=False)
    for x, y, txt, size in d.TEXTS:
        sh.text(x, y, txt, size)

    # pin assignment table for the firmware
    lines = ["ESP32 PINS"] + ["%-9s %s" % (n, pin) for n, pin in d.GPIO.items()]
    sh.text(520.7, 215.9, "\n".join(lines), 1.8)
    lines = ["SHIFT REGISTER BITS (U4 is shifted out last)"]
    for key, (sr, bit) in sorted(d.KEY_DRIVE.items(), key=lambda kv: kv[1]):
        lines.append("U%d Q%s  %s" % (4 + sr, "ABCDEFGH"[bit], key))
    sh.text(600.0, 215.9, "\n".join(lines), 1.8)
    lines = ["MULTIPLEXER CHANNELS (segment -> channel)"]
    for dig, m in d.SENSOR_MAP.items():
        lines.append("%s: " % dig + "  ".join("%s=%d" % (s, m[s]) for s in d.SEGS))
    lines += ["", "Key names: L/R = left/right key group, T/B = top/bottom row of the panel."]
    sh.text(520.7, 150.0, "\n".join(lines), 1.8)

    with open(os.path.join(OUT, d.PROJECT + ".kicad_sch"), "w") as f:
        f.write(dump(sh.build()) + "\n")

    libdoc = S("kicad_symbol_lib", S("version", 20251024), S("generator", "touch_imitator_gen"),
               S("generator_version", "10.0"), *[CUSTOM[k] for k in sorted(CUSTOM)])
    with open(os.path.join(OUT, d.PROJECT + ".kicad_sym"), "w") as f:
        f.write(dump(libdoc) + "\n")
    with open(os.path.join(OUT, "sym-lib-table"), "w") as f:
        f.write('(sym_lib_table\n\t(version 7)\n\t(lib (name "%s")(type "KiCad")'
                '(uri "${KIPRJMOD}/%s.kicad_sym")(options "")(descr "Project symbols"))\n)\n'
                % (d.PROJECT, d.PROJECT))
    print("schematic:", len(d.PARTS), "parts,", sh.npwr, "power symbols")


if __name__ == "__main__":
    sys.exit(main())
