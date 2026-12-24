"""How good are the atlas heights? Compared with buildings whose floors or height OpenStreetMap knows."""
import sys; sys.path.insert(0, "pipeline")
from osm import *
from roads import num
import pyarrow.parquet as pq
t = pq.read_table(RAW / "gba.parquet"); g = shapely.make_valid(shapely.transform(shapely.from_wkb(np.array(t["wkb"].to_pylist(), object)), lambda c: c - (OX, OY))); h = np.array([np.nan if v is None else v for v in t["height"].to_pylist()]); a = layer("area"); T = shapely.STRtree(g)
i = a.sel(lambda t: t.get("building", "no") not in ("no", "roof")); O = a.g[i]; lev = np.array([num(a.t[k].get("building:levels")) for k in i]); oh = np.array([num(a.t[k].get("height")) for k in i])
p, q = T.query(O, predicate="intersects"); s = shapely.area(shapely.intersection(O[p], g[q])); ok = np.isfinite(h[q]); p, q, s = p[ok], q[ok], s[ok]; A = np.bincount(p, s, len(O)); est = np.bincount(p, s * h[q], len(O)) / np.maximum(A, 1e-9); cov = A / np.maximum(shapely.area(O), 1e-9); est[cov < .3] = np.nan
print("OSM buildings", len(O), "with an atlas height", np.isfinite(est).sum(), "| atlas-only outlines", (~np.isin(np.arange(len(g)), T.query(O, predicate="intersects")[1])).sum())
c = shapely.centroid(O)
for n in ("Tel Aviv-Yafo", "Ramat Gan", "Givatayim", "Bat Yam", "Holon", "Bnei Brak"):
    I = shapely.contains(cities()[n], c); k = I & (lev > 0) & np.isfinite(est); print(n, "n", k.sum(), "corr(levels)", np.corrcoef(lev[k], est[k])[0, 1].round(2), "covered", np.isfinite(est[I]).mean().round(2))
    print("   ", {f"{a_}-{b_-1}": (int((k & (lev >= a_) & (lev < b_)).sum()), np.nanpercentile(np.r_[est[k & (lev >= a_) & (lev < b_)], np.nan], [25, 50, 75]).round(1).tolist()) for a_, b_ in ((1, 2), (2, 3), (3, 4), (4, 5), (5, 7), (7, 10), (10, 16), (16, 30), (30, 99))})
k = (oh > 3) & np.isfinite(est); print("tagged heights", k.sum(), "corr", np.corrcoef(oh[k], est[k])[0, 1].round(2), "median error", np.median(est[k] - oh[k]).round(1), "abs", np.median(abs(est[k] - oh[k])).round(1))
