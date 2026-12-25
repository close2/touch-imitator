#!/usr/bin/env python3
"""Compare a netlist exported by KiCad with design.py.

Usage: kicad-cli sch export netlist --format kicadsexpr -o out.net x.kicad_sch
       check_netlist.py out.net
"""

import sys

import design as d
from sexp import find, first, parse


def main(path):
    doc = parse(open(path).read())
    got = {}
    for net in find(first(doc, "nets"), "net"):
        name = first(net, "name")[1].lstrip("/")
        for node in find(net, "node"):
            got[(first(node, "ref")[1], first(node, "pin")[1])] = name
    want = {}
    for name, pins in d.nets().items():
        for ref, pin in pins:
            want[(ref, pin)] = name
    bad = 0
    for key in sorted(set(got) | set(want)):
        g, w = got.get(key), want.get(key)
        if g is not None and g.startswith("unconnected-"):
            g = None
        if g != w:
            bad += 1
            print("MISMATCH %s pin %s: schematic=%s design=%s" % (key[0], key[1], g, w))
    print("%d pins compared, %d mismatches" % (len(set(got) | set(want)), bad))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
