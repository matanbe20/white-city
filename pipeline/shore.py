"""Beaches that slope into the sea, a sea floor just under the waterline, and the level of rivers and ponds. Rewrites work/dem.npy; -> work/water.npy (16 m grid)"""
import json, pickle, sys, rasterio.features, shapely, numpy as np
from rasterio.transform import from_origin
from scipy import ndimage as nd
from osm import *
SEA = -.35
LOWER, WEIR, AYALON = 31991445, 3211, 1305596830   # the Yarkon below the Seven Mills weir lies level with the sea; the Ayalon runs down into it
def tidal(A):
    n = layer("line"); g = dict(zip(n.id, n.g)); low = g[LOWER]; P = [p for i in A.sel(lambda t: t.get("natural") == "water" and t.get("water") == "river") if shapely.intersection(A.g[i], low).length > 100 for p in polys(A.g[i])]
    return shapely.intersection(shapely.union_all(P), shapely.box(-2000, 0, WEIR, 6000)), g[AYALON]
def inland():
    """Jerusalem has no sea: only ponds, each level at its lowest bank, and playing fields and pools made level"""
    f = WORK / "dem_streets.npy"; m = json.loads((WORK / "dem.json").read_text())
    if not f.exists() or (WORK / "dem.npy").stat().st_mtime > f.stat().st_mtime + 1 and not m.get("shore"): f.write_bytes((WORK / "dem.npy").read_bytes())
    import sites, jerusalem; a = np.load(f).astype("f4"); a = sites.platforms(a, m["x0"], m["y1"]); a = jerusalem.ground(a, m["x0"], m["y1"]); H, W = a.shape; q = 8; h, v = H // q + 1, W // q + 1; lv = a[::q, ::q].copy(); lv = np.pad(lv, ((0, h - lv.shape[0]), (0, v - lv.shape[1])), mode="edge")
    A = layer("area"); P = [p for g in A.geo(lambda t: t.get("natural") == "water" or t.get("landuse") in ("reservoir", "basin")) for p in polys(g)]; tr = from_origin(m["x0"] - 1, m["y1"] + 1, 2, 2); X, Y = m["x0"] - 1 + q * 2 * (np.arange(v) + .5), m["y1"] + 1 - q * 2 * (np.arange(h) + .5)
    from roads import Dem; Z = Dem(a, m["x0"], m["y1"])
    for p in P:
        c = shapely.get_coordinates(shapely.segmentize(p.exterior, 3)); t = float(np.percentile(Z(*c.T), 3 if p.area > 2e4 else 30)); b = p.bounds
        if p.area < 2e4:   # a pond in a garden lies level in the slope: the banks are drawn up and down to it, softly
            r0, r1, c0, c1 = max(int((m["y1"] - b[3] - 40) / 2), 0), int((m["y1"] - b[1] + 40) / 2), max(int((b[0] - 40 - m["x0"]) / 2), 0), int((b[2] + 40 - m["x0"]) / 2); s = np.s_[r0:r1, c0:c1]; w = a[s]; d = nd.distance_transform_edt(rasterio.features.rasterize([(p, 1)], w.shape, transform=from_origin(m["x0"] - 1 + c0 * 2, m["y1"] + 1 - r0 * 2, 2, 2), dtype="u1", all_touched=True) == 0) * 2; k = np.clip((26 - d) / 20, 0, 1); k = k * k * (3 - 2 * k); a[s] = w + (t + .45 - w) * k
        i = (X > b[0] - 34) & (X < b[2] + 34); j = (Y > b[1] - 34) & (Y < b[3] + 34); lv[np.ix_(j, i)] = t
    np.save(WORK / "water.npy", lv.astype("f4")); np.save(WORK / "dem.npy", a); (WORK / "dem.json").write_text(json.dumps({**m, "shore": 1, "water": q * 2})); print("ponds", len(P), "ground from", round(float(a.min()), 1), "to", round(float(a.max()), 1))
if JLM and __name__ == "__main__": inland(); sys.exit()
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
    riv, ay = tidal(A); X, Y = m["x0"] - 1 + q * 2 * (np.arange(v) + .5), m["y1"] + 1 - q * 2 * (np.arange(h) + .5); x0, y0, x1, y1 = riv.buffer(300).bounds; ii, jj = np.meshgrid(np.nonzero((Y > y0) & (Y < y1))[0], np.nonzero((X > x0) & (X < x1))[0], indexing="ij"); pt = shapely.points(X[jj], Y[ii]); dr = shapely.distance(riv, pt); base = SEA + .1
    lv[ii, jj] = np.where(dr < 24, base, np.where(shapely.distance(ay, pt) < 30, np.minimum(lv[ii, jj], base + .012 * dr), lv[ii, jj]))
    # its banks: a slope of earth down to the water where no street, path or house stands
    near = ras([shapely.difference(riv.buffer(9), riv)]); keep = [shapely.buffer(shapely.linestrings(r["xyz"][:, :2]), r["w"] / 2 + 1.5, cap_style="flat") for r in pickle.load(open(WORK / "roads.pkl", "rb")) if not r["br"] and len(r["xyz"]) > 1] + [A.g[i].buffer(1) for i in A.sel(lambda t: "building" in t or t.get("highway") or t.get("man_made") == "pier" or t.get("surface") in ("wood", "wooden", "paving_stones"))]; PL = layer("line"); keep += [shapely.buffer(PL.g[i], 2.6, cap_style="flat") for i in PL.sel(lambda t: t.get("highway") in ("footway", "path", "cycleway", "pedestrian", "steps") and t.get("bridge", "no") == "no")]; keep = ras([g for g in keep if g.distance(riv) < 12], True)
    i0, i1 = np.nonzero(near.any(1))[0][[0, -1]]; j0, j1 = np.nonzero(near.any(0))[0][[0, -1]]; cut = np.s_[max(i0 - 9, 0):i1 + 10, max(j0 - 9, 0):j1 + 10]; dw = nd.distance_transform_edt(~ras([riv])[cut]) * 2.; iy, ix = np.nonzero(dw < 14); dw[iy, ix] = shapely.distance(riv, shapely.points(m["x0"] + 2 * (ix + cut[1].start), m["y1"] - 2 * (iy + cut[0].start))); dk = nd.distance_transform_edt(~keep[cut]) * 2; z = a[cut]; t = nd.gaussian_filter(np.clip(dk / 5 - .2, 0, 1), 1.2) * (dk > 0); a[cut] = np.where((dw < 9) & (z > .1), z + np.minimum(np.maximum(base + .35 + .38 * dw, .1) - z, 0) * t, z).astype("f4")
    print("lower Yarkon", round(riv.area / 1e4), "ha at", round(base, 2), "m")
    import tayelet; a = tayelet.lift(a, m["x0"], m["y1"]); import sites; a = sites.flatten(sites.platforms(sites.level(a, m["x0"], m["y1"]), m["x0"], m["y1"]), m["x0"], m["y1"])   # the beach meets the promenade's wall, not a slope
    np.save(WORK / "water.npy", lv); np.save(WORK / "dem.npy", a); (WORK / "dem.json").write_text(json.dumps({**m, "shore": 1, "water": q * 2})); print("beach km2", round(b.sum() * 4e-6, 2), "sea in frame km2", round(wet.sum() * 4e-6, 1), "water level percentiles", np.percentile(lv[on], [5, 50, 95]).round(1))
