"""OpenStreetMap, clipped to the map area -> data/work/osm_<layer>.parquet (geometry in EPSG:2039 metres, tags as JSON)."""
import json, sys, osmium, shapely, numpy as np, pyarrow as pa, pyarrow.parquet as pq
from shapely import wkb
from shapely.ops import transform
from config import *
W, S, E, N = CONTEXT
class H(osmium.SimpleHandler):
    def __init__(s): super().__init__(); s.f = osmium.geom.WKBFactory(); s.a, s.l, s.p, s.bad = [], [], [], 0
    def node(s, n):
        if len(n.tags) and W <= n.location.lon <= E and S <= n.location.lat <= N: s.p.append((n.id, dict(n.tags), shapely.Point(n.location.lon, n.location.lat)))
    def way(s, w):
        if not len(w.tags) or not len(w.nodes): return
        try:
            a = w.nodes[0].location, w.nodes[-1].location, w.nodes[len(w.nodes) // 2].location
            if not any(W <= q.lon <= E and S <= q.lat <= N for q in a): return
            s.l.append((w.id, dict(w.tags), wkb.loads(s.f.create_linestring(w), hex=True)))
        except Exception: s.bad += 1
    def area(s, a):
        if not len(a.tags): return
        try:
            r = next(iter(a.outer_rings())); q = r[0]
            t = a.tags
            if not (W <= q.lon <= E and S <= q.lat <= N) and not ('boundary' in t and t.get('admin_level') == '8'): return
            s.a.append((a.orig_id() * (1 if a.from_way() else -1), dict(t), wkb.loads(s.f.create_multipolygon(a), hex=True)))
        except Exception: s.bad += 1
if __name__ == "__main__":
    h = H(); h.apply_file(str(RAW / "israel.osm.pbf"), locations=True)
    for k, rows in (("area", h.a), ("line", h.l), ("point", h.p)):
        g = np.array([r[2] for r in rows], dtype=object); g = shapely.transform(g, lambda c: np.stack(to_m.transform(c[:, 0], c[:, 1]), 1))
        pq.write_table(pa.table({"id": [r[0] for r in rows], "tags": [json.dumps(r[1], ensure_ascii=False) for r in rows], "wkb": shapely.to_wkb(g)}), WORK / f"osm_{k}.parquet"); print(k, len(rows))
    print("skipped", h.bad)
