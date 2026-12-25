#!/bin/sh
# Regenerate everything in this folder from gen/geometry.py and gen/design.py.
#
#   ./build.sh            schematic, board (placed and autorouted), BOM, cover
#   ./build.sh sch        schematic and symbol library only
#   ./build.sh pcb        footprints, placement, autorouting, design rule check
#   ./build.sh cover      FreeCAD cover (uses the board as it is now)
#   ./build.sh bom        bill of materials
#
# Needs KiCad 10 (kicad-cli and its Python module), Java for the autorouter,
# and FreeCAD for the cover.  Autorouting takes several minutes and overwrites
# any routing done by hand in kicad/touch-imitator.kicad_pcb.
set -eu
HERE=$(cd "$(dirname "$0")" && pwd)
GEN="$HERE/gen"
KICAD="$HERE/kicad"
CACHE="$HERE/.cache"
NAME=touch-imitator
WHAT=${1:-all}
mkdir -p "$CACHE"
cd "$GEN"

want() { [ "$WHAT" = all ] || [ "$WHAT" = "$1" ]; }

# Print a KiCad ERC/DRC report as "count [kind]" and fail on any error.
summarise() {
    grep '^\[' "$1" | sed 's/\]:.*/]/' | sort | uniq -c || true
    if grep -q '; error' "$1"; then
        echo "errors in $1" >&2
        exit 1
    fi
}

if want sch; then
    echo "== schematic"
    python3 design.py
    python3 gen_sch.py
    kicad-cli sch export netlist --format kicadsexpr -o "$CACHE/$NAME.net" \
        "$KICAD/$NAME.kicad_sch" > /dev/null
    python3 check_netlist.py "$CACHE/$NAME.net"
    kicad-cli sch erc --severity-all --format report -o "$CACHE/erc.rpt" \
        "$KICAD/$NAME.kicad_sch" > /dev/null
    summarise "$CACHE/erc.rpt"
    kicad-cli sch export pdf -o "$HERE/$NAME-schematic.pdf" "$KICAD/$NAME.kicad_sch" > /dev/null
fi

if want pcb; then
    echo "== board"
    python3 gen_lib.py
    python3 gen_pcb.py place
    ./route.sh
    kicad-cli pcb drc --severity-all --format report -o "$CACHE/drc.rpt" \
        "$KICAD/$NAME.kicad_pcb" > /dev/null
    summarise "$CACHE/drc.rpt"
    if grep -q '^\[unconnected_items\]' "$CACHE/drc.rpt"; then
        echo "the autorouter left connections open, see $CACHE/drc.rpt" >&2
        exit 1
    fi
fi

if want bom; then
    echo "== bill of materials"
    python3 gen_bom.py
fi

if want cover; then
    echo "== cover"
    # The board as a solid, with the origin on the on/off key like geometry.py.
    kicad-cli pcb export step --user-origin 40x90mm --subst-models --no-dnp -f \
        -o "$CACHE/board.step" "$KICAD/$NAME.kicad_pcb" > /dev/null
    export GEN_DIR="$GEN" PCB_STEP="$CACHE/board.step"
    freecadcmd gen_cover.py 2>&1 | grep -E '^(---|  |wrote)' || true
    test -s "$HERE/cover/$NAME-cover.stl"
    # Second run inside the GUI (on a virtual display) so that the file also
    # stores colours and the camera, and to render the preview pictures.
    if command -v xvfb-run > /dev/null && command -v freecad > /dev/null; then
        COVER_PNG="$HERE/cover/preview" xvfb-run -a freecad gen_cover.py > /dev/null 2>&1 \
            || echo "GUI pass failed; the model is fine, it only lacks colours" >&2
    fi
fi
echo "done"
