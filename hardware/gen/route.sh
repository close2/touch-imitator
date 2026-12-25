#!/bin/sh
# Autoroute the placed board with Freerouting and read the result back.
#   route.sh [passes]
# Needs Java and a Freerouting jar (https://github.com/freerouting/freerouting/releases);
# point FREEROUTING_JAR at it, or let this script fetch v2.6.0 into hardware/.cache.
set -eu
HERE=$(cd "$(dirname "$0")" && pwd)
CACHE="$HERE/../.cache"
JAR=${FREEROUTING_JAR:-$CACHE/freerouting-2.6.0.jar}
PASSES=${1:-60}
mkdir -p "$CACHE"
if [ ! -f "$JAR" ]; then
    echo "fetching Freerouting 2.6.0 ..."
    curl -fsSL -o "$JAR" \
        https://github.com/freerouting/freerouting/releases/download/v2.6.0/freerouting-2.6.0.jar
fi
python3 "$HERE/gen_pcb.py" dsn "$CACHE/board.dsn"
# The relay-to-pad links are already drawn (a via inside the pad), which the
# router does not recognise as connected.  It would report them as unrouted
# and spend a quarter of an hour on fallback strategies, hence "none"; the
# KiCad design rule check afterwards is what decides whether routing is complete.
rm -f "$CACHE/board.ses"
java -Djava.awt.headless=true -jar "$JAR" -de "$CACHE/board.dsn" -do "$CACHE/board.ses" \
    --gui.enabled=false --router.autorouter.max_passes="$PASSES" \
    --router.autorouter.fallback_strategies=none > "$CACHE/freerouting.log" 2>&1
test -s "$CACHE/board.ses" || { echo "autorouter failed, see $CACHE/freerouting.log" >&2; exit 1; }
python3 "$HERE/gen_pcb.py" ses "$CACHE/board.ses"
