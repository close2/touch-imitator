#!/usr/bin/env python3
"""Write the bill of materials (../bom.csv) and print a shopping list."""

import csv
import os
import re

import design as d
import geometry as g

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "bom.csv")


def natural(ref):
    m = re.match(r"([A-Z]+)(\d+)", ref)
    return m.group(1), int(m.group(2))


def main():
    optional = {"K%d" % (i + 1) for i, k in enumerate(g.KEYS) if k[0] not in g.REQUIRED_KEYS}
    optional |= {p.ref for p in d.PARTS
                 if p.group and p.group not in g.REQUIRED_KEYS and p.ref.startswith("R")
                 and not p.group.startswith("digit")}
    groups = {}
    for p in d.PARTS:
        if p.src == "-":                       # copper only: pads on the board
            continue
        key = (p.value, p.fp.split(":")[1], p.mpn, p.src)
        groups.setdefault(key, []).append(p)
    rows = []
    for (value, fp, mpn, src), parts in groups.items():
        refs = sorted((p.ref for p in parts), key=natural)
        opt = [r for r in refs if r in optional]
        notes = {}
        for p in sorted(parts, key=lambda p: natural(p.ref)):
            text = p.note.replace(" Optional key.", "")
            if text:
                notes.setdefault(text, []).append(p.ref)
        if len(notes) == 1 and len(list(notes.values())[0]) == len(parts):
            note = list(notes)[0]
        else:
            note = " ".join("%s: %s." % (" ".join(r), t.rstrip(".")) for t, r in notes.items())
        if opt:
            note = (note + " " if note else "") + \
                "%d of these belong to optional keys (%s)." % (len(opt), " ".join(opt))
        rows.append((natural(refs[0]), [len(refs), " ".join(refs), value, fp, mpn, src, note]))
    rows.sort()
    with open(OUT, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Qty", "References", "Value", "Footprint", "Part", "Source", "Note"])
        for _k, row in rows:
            w.writerow(row)
    print("bom: %d lines, %d parts -> %s" % (len(rows), sum(r[1][0] for r in rows),
                                             os.path.normpath(OUT)))
    print("not in the inventory:")
    for _k, (qty, refs, value, fp, mpn, src, _note) in rows:
        if src != d.INV:
            print("  %3d x %-10s %-45s %s" % (qty, value, mpn or fp, src))


if __name__ == "__main__":
    main()
