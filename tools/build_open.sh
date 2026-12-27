#!/usr/bin/env bash
# The whole city from open data only, for the public page: bash tools/build_open.sh [first step]. Needs data/raw and data/work/osm_*.parquet.
set -euo pipefail; cd "$(dirname "$0")/.."; export TLV_OPEN=1 PYTHONUTF8=1; P="uv run --no-sync python"; W=data/work_open; S=data/site_open
mkdir -p $W/{tiles,raw,raw_far} $S/tiles/far $S/load; cp data/work/osm_*.parquet data/work/osm_buslines.json $W/; cp public/load/logo.svg $S/load/; go=0
for s in roads shore buildings tiles stops traffic wires landmarks zoo export; do [ "$s" = "${1:-roads}" ] && go=1; if [ $go = 1 ]; then echo "== $s"; $P pipeline/$s.py; fi; done
$P pipeline/far.py & a=$!; $P pipeline/maps.py & b=$!; $P pipeline/find.py & c=$!; wait $a; wait $b; wait $c
node pipeline/pack.mjs; $P tools/loader_art.py; $P pipeline/country.py; $P pipeline/airport.py
# and Jerusalem, whose sources are all open: the finished region is copied in
mkdir -p $S/tiles/jlm; cp -r public/tiles/jlm/. $S/tiles/jlm/; echo "open build done"
