#!/usr/bin/env bash
# Jerusalem, the second city of the same world: bash tools/build_jerusalem.sh [first step] [last step]. Its sources are all open, so the local and the public build share it. Writes data/work_jlm and public/tiles/jlm.
set -euo pipefail; cd "$(dirname "$0")/.."; export TLV_CITY=jlm PYTHONUTF8=1; on=0
for s in osm_extract overture gba terrain canopy roads shore buildings tiles stops traffic wires landmarks export far maps find pack; do
  [ "$s" = "${1:-osm_extract}" ] && on=1; [ $on = 1 ] || continue; echo "== $s"
  if [ $s = pack ]; then node pipeline/pack.mjs; else uv run --no-sync python pipeline/$s.py; fi
  [ "$s" = "${2:-}" ] && break
done
[ -n "${2:-}" ] || TLV_CITY=tlv uv run --no-sync python pipeline/country.py   # the land between the two
