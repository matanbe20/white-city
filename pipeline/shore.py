"""Beaches that slope into the sea, a sea floor just under the waterline, and the level of rivers and ponds. Rewrites work/dem.npy; -> work/water.npy (16 m grid)"""
import json, pickle, rasterio.features, shapely, numpy as np
from rasterio.transform import from_origin
from scipy import ndimage as nd
from osm import *
SEA = -.35
if __name__ == "__main__":
    f = WORK / "dem_streets.npy"; m = json.loads((WORK / "dem.json").read_text())
    if not f.exists() or (WORK / "dem.npy").stat().st_mtime > f.stat().st_mtime + 1 and not m.get("shore"): f.write_bytes((WORK / "dem.npy").read_bytes())
    a = np.load(f).astype("f4"); H, W = a.shape; tr = from_origin(m["x0"] - 1, m["y1"] + 1, 2, 2); ras = lambda g, at=False: rasterio.features.rasterize(((q, 1) for q in g), (H, W), transform=tr, dtype="u1", all_touched=at).astype(bool)
    A = layer("area"); S = sea(); wet = ras([S]); beach = ras([g for g in A.geo(lambda t: t.get("natural") in ("beach", "sand", "shingle")) if g.distance(S) < 60])   # sand at the sea only: not playgrounds, not the dunes of Holon
    c0, c1 = 0, min(W, int(np.nonzero(wet.any(0))[0].max()) + 400); w, b = wet[:, c0:c1], beach[:, c0:c1]
    out = nd.distance_transform_edt(~w).astype("f4") * 2; ins = nd.distance_transform_edt(w).astype("f4") * 2; b &= out < 260; near = nd.binary_dilation(b, iterations=12); z = a[:, c0:c1]
    z = np.where(~w & b, np.minimum(np.maximum(z, SEA + .02 * out), SEA + .10 + .052 * out + .3 * np.maximum(out - 70, 0)), z); z = np.where(~w & ~b, np.maximum(z, 1.0), z); z = np.where(w, np.where(near, SEA - .055 * ins, -4.0), z)   # the drape stops at the shoreline except on beaches
    k = nd.gaussian_filter(z, 1.5); soft = near & (out < 90) & (ins < 60); z = np.where(soft, k, z)
    st = ras([shapely.buffer(shapely.linestrings(r["xyz"][:, :2]), r["w"] / 2 + 2, cap_style="flat") for r in pickle.load(open(WORK / "roads.pkl", "rb")) if r["k"] >= 0 and not r["br"] and len(r["xyz"]) > 1], True)[:, c0:c1] & ~w; dist, i = nd.distance_transform_edt(~st, return_indices=True); own = np.maximum(a[:, c0:c1], .8); t = np.clip(1 - dist * 2 / 6, 0, 1); t = np.where(w, 0, t * t * (3 - 2 * t))   # a street keeps its own ground: the slope to the water begins beside it
    z = np.where(st | (np.abs(own - z)[i[0], i[1]] > .1), z + (own[i[0], i[1]] - z) * t, z); a[:, c0:c1] = z
    # level of inland water: low bank heights nearby, harbours at the level of the sea they open to, smoothed along the river, never below the sea
    L = [p for i in A.sel(lambda t: t.get("natural") == "water" or t.get("waterway") in ("riverbank", "dock") or t.get("landuse") in ("reservoir", "basin") or t.get("leisure") == "marina") for p in polys(A.g[i])]; q = 8; r = ras(L, True); h, v = H // q + 1, W // q + 1
    pad = lambda x, fill: np.pad(x, ((0, h * q - H), (0, v * q - W)), constant_values=fill).reshape(h, q, v, q); lo = pad(np.where(wet, SEA + .4, a), 99).min((1, 3)); on = pad(r, False).any((1, 3)); lo = nd.minimum_filter(lo, 3); g = np.where(on, lo, 0); n = nd.gaussian_filter(on.astype(float), 3); lv = np.where(n > 1e-4, nd.gaussian_filter(g, 3) / np.maximum(n, 1e-4), lo); i = nd.distance_transform_edt(n <= 1e-4, return_distances=False, return_indices=True); lv = np.maximum(lv[i[0], i[1]] - .35, SEA + .05).astype("f4")
    import tayelet; a = tayelet.lift(a, m["x0"], m["y1"]); import sites; a = sites.flatten(sites.level(a, m["x0"], m["y1"]), m["x0"], m["y1"])   # the beach meets the promenade's wall, not a slope
    np.save(WORK / "water.npy", lv); np.save(WORK / "dem.npy", a); (WORK / "dem.json").write_text(json.dumps({**m, "shore": 1, "water": q * 2})); print("beach km2", round(b.sum() * 4e-6, 2), "sea in frame km2", round(wet.sum() * 4e-6, 1), "water level percentiles", np.percentile(lv[on], [5, 50, 95]).round(1))
