#!/usr/bin/env python3
"""Write the project footprint library (touch-imitator.pretty)."""

import math
import os

import design as d
import geometry as g
from sexp import S, Sym, dump, find, first, parse

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "kicad")
PRETTY = os.path.join(OUT, d.PROJECT + ".pretty")
KICAD_FP = "/usr/share/kicad/footprints/"


def stroke(w):
    return S("stroke", S("width", w), S("type", Sym("solid")))


def line(x1, y1, x2, y2, layer, w=0.1):
    return S("fp_line", S("start", x1, y1), S("end", x2, y2), stroke(w), S("layer", layer))


def rect(x1, y1, x2, y2, layer, w=0.05):
    return S("fp_rect", S("start", x1, y1), S("end", x2, y2), stroke(w),
             S("fill", Sym("no")), S("layer", layer))


def circle(cx, cy, r, layer, w=0.1):
    return S("fp_circle", S("center", cx, cy), S("end", cx + r, cy), stroke(w),
             S("fill", Sym("no")), S("layer", layer))


def arc(sx, sy, mx, my, ex, ey, layer, w=0.1):
    return S("fp_arc", S("start", sx, sy), S("mid", mx, my), S("end", ex, ey), stroke(w),
             S("layer", layer))


def text(kind, txt, x, y, layer, size=1.0, hide=False):
    eff = S("effects", S("font", S("size", size, size), S("thickness", size * 0.15)))
    if kind in ("Reference", "Value"):
        node = S("property", kind, txt, S("at", x, y, 0), S("layer", layer))
        if hide:
            node.append(S("hide", Sym("yes")))
        node.append(eff)
        return node
    return S("fp_text", Sym("user"), txt, S("at", x, y, 0), S("layer", layer), eff)


def smd(num, x, y, w, h, layers=("F.Cu", "F.Mask", "F.Paste"), shape="roundrect"):
    p = S("pad", num, Sym("smd"), Sym(shape), S("at", x, y), S("size", w, h),
          S("layers", *layers))
    if shape == "roundrect":
        p.append(S("roundrect_rratio", 0.15))
    return p


def footprint(name, descr, items, attr="smd"):
    return S("footprint", name, S("version", 20240108), S("generator", "touch_imitator_gen"),
             S("layer", "F.Cu"), S("descr", descr), S("attr", Sym(attr)), *items)


def rounded_rect_cut(w, h, r, layer="Edge.Cuts"):
    x, y = w / 2, h / 2
    k = r * (1 - math.sqrt(0.5))
    out = [line(-x + r, -y, x - r, -y, layer), line(x, -y + r, x, y - r, layer),
           line(x - r, y, -x + r, y, layer), line(-x, y - r, -x, -y + r, layer),
           arc(x - r, -y, x - k, -y + k, x, -y + r, layer),
           arc(x, y - r, x - k, y - k, x - r, y, layer),
           arc(-x + r, y, -x + k, y - k, -x, y - r, layer),
           arc(-x, -y + r, -x + k, -y + k, -x + r, -y, layer)]
    return out


def touch_pad():
    ro, ri = g.PAD_D / 2, g.SIGHT_HOLE_D / 2 + 0.5
    ax, ay = 0.0, 3.4                       # pad anchor, inside the copper ring

    def half(a0):
        pts = []
        for i in range(37):
            a = math.radians(a0 + i * 5)
            pts.append(S("xy", round(ro * math.cos(a) - ax, 4), round(ro * math.sin(a) - ay, 4)))
        for i in range(37):
            a = math.radians(a0 + 180 - i * 5)
            pts.append(S("xy", round(ri * math.cos(a) - ax, 4), round(ri * math.sin(a) - ay, 4)))
        return S("gr_poly", S("pts", *pts), S("width", 0), S("fill", Sym("yes")))

    pad = S("pad", "1", Sym("smd"), Sym("custom"), S("at", ax, ay), S("size", 1.0, 1.0),
            S("layers", "B.Cu"),
            S("options", S("clearance", Sym("outline")), S("anchor", Sym("circle"))),
            S("primitives", half(-1), half(179)))
    hole = S("pad", "", Sym("np_thru_hole"), Sym("circle"), S("at", 0, 0),
             S("size", g.SIGHT_HOLE_D, g.SIGHT_HOLE_D), S("drill", g.SIGHT_HOLE_D),
             S("layers", "*.Cu", "*.Mask"))
    items = [text("Reference", "REF**", 0, -3.6, "F.Fab", 0.8),
             text("Value", "KEY", 0, -2.4, "F.SilkS", 1.0),
             circle(0, 0, ro, "F.SilkS", 0.12), circle(0, 0, ro + 0.1, "F.CrtYd", 0.05),
             circle(0, 0, ro, "B.Fab", 0.1),
             line(-2.2, 0, -1.2, 0, "F.SilkS", 0.12), line(1.2, 0, 2.2, 0, "F.SilkS", 0.12),
             line(0, 1.2, 0, 2.2, "F.SilkS", 0.12),
             pad, hole]
    return footprint("TouchPad_D11mm_SightHole",
                     "Copper touch pad on the bottom (glass) side, covered by solder mask, "
                     "with a hole in the middle to line it up with the printed key symbol",
                     items, attr="exclude_from_pos_files")


def sensor():
    w, h, r = g.SENSOR_CUT_W, g.SENSOR_CUT_H, g.SENSOR_CUT_R
    inner = w / 2 + 0.2
    pw = 1.4
    cx = inner + pw / 2
    items = [text("Reference", "REF**", 0, -1.5, "F.Fab", 0.5),
             text("Value", "PT26-21C", 0, 1.5, "F.Fab", 0.5, hide=True),
             rect(-1.6, -0.8, 1.6, 0.8, "F.Fab", 0.1), rect(-1.7, -0.9, 1.7, 0.9, "F.CrtYd"),
             text("user", "C", cx, 0, "F.Fab", 0.6), text("user", "E", -cx, 0, "F.Fab", 0.6),
             smd("1", -cx, 0, pw, 1.6), smd("2", cx, 0, pw, 1.6)]
    items += rounded_rect_cut(w, h, r)
    return footprint("PT26-21C_ReverseMount",
                     "Everlight PT26-21C/TR8 reverse-mount phototransistor: the dome goes "
                     "down through the cut-out. Pad 1 emitter, pad 2 collector. The part is "
                     "symmetric, so turn it until its collector is on pad 2.",
                     items)


def solder_pads(name, descr, labels, w, h, label_dy):
    n = len(labels)
    items = [text("Reference", "REF**", 0, -label_dy - 1.6 if label_dy > 0 else -label_dy + 1.6,
                  "F.Fab", 0.8),
             text("Value", name, 0, 0, "F.Fab", 0.5, hide=True)]
    x0 = -(n - 1) * 2.54 / 2
    for i, lab in enumerate(labels):
        x = x0 + i * 2.54
        items.append(smd(str(i + 1), x, 0, w, h, layers=("F.Cu", "F.Mask")))
        items.append(text("user", lab, x, label_dy, "F.SilkS", 0.8))
    items.append(rect(x0 - w / 2 - 0.3, -h / 2 - 0.3, -x0 + w / 2 + 0.3, h / 2 + 0.3, "F.CrtYd"))
    return footprint(name, descr, items, attr="exclude_from_pos_files")


def esp32_tight():
    src = parse(open(KICAD_FP + "RF_Module.pretty/ESP32-WROOM-32.kicad_mod").read())
    xs, ys = [], []
    keep = []
    for item in src:
        if isinstance(item, list) and first(item, "layer") is not None:
            layer = first(item, "layer")[1]
            if item[0].startswith("fp_") and layer == "F.CrtYd":
                continue
        if isinstance(item, list) and item[0] == "zone":
            continue          # the library's 48 x 41 mm antenna keep-out; the board has its own
            if item[0] in ("fp_line", "fp_rect") and layer == "F.Fab":
                for key in ("start", "end"):
                    p = first(item, key)
                    xs.append(float(p[1]))
                    ys.append(float(p[2]))
        keep.append(item)
    for p in find(src, "pad"):
        drill = first(p, "drill")
        if drill is not None and float(drill[1]) < 0.3:
            drill[1] = 0.3    # ground vias in the centre pad: 0.2 mm is below the cheap fab limit
        at, size = first(p, "at"), first(p, "size")
        xs += [float(at[1]) - float(size[1]) / 2, float(at[1]) + float(size[1]) / 2]
        ys += [float(at[2]) - float(size[2]) / 2, float(at[2]) + float(size[2]) / 2]
    keep[1] = "ESP32-WROOM-32_TightCourtyard"
    keep.append(rect(min(xs) - 0.25, min(ys) - 0.25, max(xs) + 0.25, max(ys) + 0.25, "F.CrtYd"))
    return keep, (min(xs), min(ys), max(xs), max(ys))


def charger_fp():
    """SOIC-8 with exposed pad; the library's 0.2 mm thermal vias widened to 0.3 mm."""
    src = parse(open(KICAD_FP + "Package_SO.pretty/"
                     "SOIC-8-1EP_3.9x4.9mm_P1.27mm_EP2.41x3.3mm_ThermalVias.kicad_mod").read())
    for p in find(src, "pad"):
        drill = first(p, "drill")
        if drill is not None and float(drill[1]) < 0.3:
            drill[1] = 0.3
    src[1] = "SOIC-8-1EP_3.9x4.9mm_ThermalVias_Drill0.3"
    return src


def crystal_fp():
    """2 x 6 mm cylinder crystal lying on the board, its leads bent onto two pads."""
    items = [text("Reference", "REF**", 0, -2.2, "F.Fab", 0.6),
             text("Value", "32.768kHz", 0, 2.2, "F.Fab", 0.5, hide=True),
             smd("1", -1.1, 0, 1.2, 1.6, layers=("F.Cu", "F.Mask")),
             smd("2", 1.1, 0, 1.2, 1.6, layers=("F.Cu", "F.Mask")),
             rect(-1.0, 1.2, 1.0, 7.2, "F.Fab", 0.1), rect(-1.0, 1.2, 1.0, 7.2, "F.SilkS", 0.12),
             rect(-1.8, -1.0, 1.8, 7.5, "F.CrtYd")]
    return footprint("Crystal_Cylinder_2x6mm_Lying",
                     "32.768 kHz cylinder crystal (2 x 6 mm) laid flat; the bottom of the "
                     "board has to stay flat, so the leads are soldered to pads", items)


def main():
    os.makedirs(PRETTY, exist_ok=True)
    fps = [touch_pad(), sensor(),
           solder_pads("SolderPads_1x02_P2.54mm_Receiver",
                       "Two pads for the output of the wireless power receiver: +5V, GND",
                       ["5V", "G"], 1.7, 2.6, -2.3),
           solder_pads("SolderPads_1x02_P2.54mm_Cell",
                       "Two pads for the leads of the cell: +, -",
                       ["B+", "B-"], 1.7, 2.6, 2.3),
           charger_fp(), crystal_fp(),
           solder_pads("SolderPads_1x06_P2.54mm_Prog",
                       "Programming pads: GND, 3V3, EN, IO0, TX (from ESP32), RX (to ESP32)",
                       ["G", "3V", "EN", "IO0", "TX", "RX"], 1.6, 2.6, 2.3),
           esp32_tight()[0]]
    for fp in fps:
        with open(os.path.join(PRETTY, fp[1] + ".kicad_mod"), "w") as f:
            f.write(dump(fp) + "\n")
    with open(os.path.join(OUT, "fp-lib-table"), "w") as f:
        f.write('(fp_lib_table\n\t(version 7)\n\t(lib (name "%s")(type "KiCad")'
                '(uri "${KIPRJMOD}/%s.pretty")(options "")(descr "Project footprints"))\n)\n'
                % (d.PROJECT, d.PROJECT))
    print("footprints:", ", ".join(fp[1] for fp in fps))


if __name__ == "__main__":
    main()
