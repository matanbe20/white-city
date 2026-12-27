"""Checks of Jerusalem against facts from outside our own pipeline: published coordinates and elevations, and that nothing stands where it cannot. TLV_CITY=jlm python tests/jerusalem.py"""
import os; os.environ["TLV_CITY"] = "jlm"
import gzip, json, sys; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))
import numpy as np, shapely; from scipy.spatial import cKDTree; from scipy import ndimage as nd
from config import *; from tiles import Z; import jerusalem; B0 = jerusalem.B0
A = json.loads((WORK / "buildings.json").read_text(encoding="utf8")); G = shapely.from_wkb(np.load(WORK / "outlines.npy", allow_pickle=True)); T = shapely.STRtree(G); F = json.loads(gzip.decompress((OUT / "find.bin").read_bytes())); D = json.loads((OUT / "landmarks.json").read_text(encoding="utf8")); bad = 0
def check(name, ok, got=""):
    global bad; bad += not ok; print("ok  " if ok else "FAIL", name, got)
at = lambda lat, lon: (lambda p: (p[0] - OX, p[1] - OY))(to_m.transform(lon, lat))
# coordinates as published in Wikipedia
for n, lat, lon, r in [("domerock", 31.7780, 35.2354, 30), ("aqsa", 31.7761, 35.2358, 60), ("sepulchre", 31.7785, 35.2296, 50), ("citadel", 31.7761, 35.2278, 70), ("hurva", 31.7752, 35.2314, 50), ("knesset", 31.7767, 35.2053, 110), ("teddy", 31.7511, 35.1906, 110), ("allnations", 31.7792, 35.2396, 60), ("dormition", 31.7722, 35.2290, 60), ("chords", 31.7886, 35.1998, 130)]:
    q = D.get(n); x, y = at(lat, lon)
    if not q: check(f"{n} stands", False); continue
    d = float(np.hypot(q["x"] - x, -q["z"] - y)); check(f"{n} stands within {r} m of its published coordinates", d < r, f"{d:.0f} m")
# elevations as published, metres over the sea
for n, lat, lon, h, tol in [("Mount Zion", 31.7717, 35.2290, 765, 12), ("Mount Herzl", 31.7739, 35.1805, 834, 14), ("the Temple Mount", 31.7770, 35.2360, 740, 5), ("Mount Scopus (Hebrew University)", 31.7925, 35.2440, 826, 20)]:
    x, y = at(lat, lon); z = float(Z(np.array([x]), np.array([y]))[0]) + B0; check(f"{n}: {h} m, within {tol}", abs(z - h) < tol, f"{z:.0f} m")
xx, yy = np.meshgrid(np.arange(500, 1300, 10.), np.arange(-400, 900, 10.)); z = float(Z(xx.ravel(), yy.ravel()).max()) + B0; check("the ridge of the Mount of Olives: 800 to 830 m (published 818 m at A-Tur, 826 m for the ridge)", 800 < z < 830, f"{z:.0f} m")
e = float(Z(np.array([70.]), np.array([-240.]))[0]) - float(Z(np.array([-75.]), np.array([-205.]))[0]); check("the esplanade lies 17 to 20 m over the plaza of the Western Wall", 16.5 < e < 20.5, f"{e:.1f} m")
# the retaining walls: outside them, nothing leans on the wall
c = jerusalem.cuts()["m"]; q = shapely.get_coordinates(shapely.segmentize(c.exterior, 6)); f = Z(q[:, 0], q[:, 1]); tri = 0; worst = 0
R = c.exterior.buffer(1.2).difference(c); shapely.prepare(R)
for p in (WORK / "tiles").glob("*.npz"):
    i, j = map(int, p.stem.split("_"))
    if not (-2 <= i <= 1 and -2 <= j <= 1): continue
    t = np.load(p); V, I = t["gV"], t["gI"].reshape(-1, 3); m = V[I].mean(1); k = shapely.contains_xy(R, m[:, 0], m[:, 1]) & np.isin(t["gC"][I[:, 0]], [0, 1, 2, 3, 4, 15, 18, 20, 27]); s = np.ptp(V[I][k][:, :, 2], axis=1) if k.any() else np.zeros(1); worst = max(worst, float(s.max())); tri += int((s > 3.5).sum())
check("no ground leans on the retaining walls: no piece just outside them rises over 3.5 m", tri == 0, f"{tri} pieces, worst {worst:.1f} m")
n = [i for i in D["mount"]["hide"]]; h = [a["h"] for a in A if (lambda p: c.contains(p))(shapely.Point(a["x"], a["n"]))]; check("houses on the Temple Mount are low: at most 6.6 m", max(h, default=0) < 6.6, f"{len(h)} houses, {max(h, default=0):.1f} m")
n = [a["id"] for a in A if a["h"] > 60 and a["h"] / max(a["fl"], 1) > 5.2]; check("no tower with storeys over 5.2 m", not n, n[:6])
tall = sorted(((round(a["h"]), a["name"][:24]) for a in A), reverse=True)[:6]; check("no building over the 175 m of the Marom Tower", tall[0][0] <= 175, tall)
W, m = np.load(WORK / "water.npy"), json.loads((WORK / "dem.json").read_text()); v = np.concatenate([(lambda t: t["gV"][t["gC"] == 13])(np.load(f)) for f in (WORK / "tiles").glob("*.npz")]); d = v[:, 2] - Z(v[:, 0], v[:, 1]); check("no water stands in the air: at most 6 m over the ground (Beit Zait reservoir, at its dam)", d.max() < 6, f"{d.max():.1f} m at {v[d.argmax()].round().tolist()}")
N, PK = [], []
for f in (WORK / "traffic").glob("*.json"): N += json.loads(f.read_text(encoding="utf8"))["graph"]; PK.append(np.load(f.with_suffix(".npz"))["cars"])
PK = np.concatenate(PK); i = T.query(shapely.points(PK[:, :2]), predicate="within")[0]; check("no parked car stands inside a building: under 0.1 %", len(set(i)) / len(PK) < .001, f"{len(set(i))} of {len(PK)}")
c2 = sum(1 for a, b in cKDTree(PK[:, :2]).query_pairs(1.7)); check("no parked car stands in another", c2 == 0, c2)
st, en, e = set(), set(), lambda p: (p[0], p[1])
for r in N: st.add(e(r["p"][0])); en.add(e(r["p"][-1])); (None if r["d"] else (st.add(e(r["p"][-1])), en.add(e(r["p"][0]))))
check("the street network holds together: under 3 % of all ends lead nowhere", len(en - st) / len(en) < .03, f"{len(en - st) / len(en):.1%} of {len(en)}")
name = {p[1] for p in F["places"]} | {p[0] for p in F["places"]}; miss = [n for n in ("Knesset", "Western Wall", "Dome of the Rock", "Israel Museum", "Mount Herzl", "Damascus Gate", "שוק מחנה יהודה", "גן סאקר") if n not in name]; check("the search knows the famous places", not miss, miss)
s = {(a or "") for a, _ in F["streets"]} | {(b or "") for _, b in F["streets"]}; miss = [n for n in ("יפו", "בן יהודה", "המלך ג'ורג'", "עזה", "עמק רפאים", "הרצל") if not any(n in q for q in s)]; check("the search knows the main streets", not miss, miss); check("at least 15,000 addresses", len(F["hn"]) > 15000, len(F["hn"]))
print(f"{bad} failures" if bad else "all ok"); sys.exit(bad > 0)
