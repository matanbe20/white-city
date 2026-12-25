#!/usr/bin/env bash
# Everything after the street network: buildings, tiles, export, then the parts that do not depend on each other at the same time, then packing.
set -e; cd "$(dirname "$0")/.."; export PYTHONUTF8=1; P="uv run --no-sync python"
[ "$1" = tiles ] || $P pipeline/buildings.py
$P pipeline/tiles.py; $P pipeline/stops.py; $P pipeline/traffic.py; $P pipeline/landmarks.py; $P pipeline/zoo.py; $P pipeline/export.py
$P pipeline/far.py & a=$!; $P pipeline/maps.py svf mirror lamp shore coast & b=$!; $P pipeline/find.py & c=$!
wait $a; wait $b; wait $c
node pipeline/pack.mjs
