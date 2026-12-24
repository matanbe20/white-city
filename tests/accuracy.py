"""Checks of the built city against facts that do not come from our own pipeline: published heights, known coordinates, known addresses. python tests/accuracy.py"""
import gzip, json, re, sys; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))
import numpy as np, shapely
from config import *; from tiles import Z
A = json.loads((WORK / "buildings.json").read_text(encoding="utf8")); G = shapely.from_wkb(np.load(WORK / "outlines.npy", allow_pickle=True)); T = shapely.STRtree(G); F = json.loads(gzip.decompress((OUT / "find.bin").read_bytes())); bad = 0
def check(name, ok, got):
    global bad; bad += not ok; print("ok  " if ok else "FAIL", name, got)
def near(lat, lon, r=45): x, y = to_m.transform(lon, lat); p = shapely.Point(x - OX, y - OY); i = T.query(p.buffer(r), predicate="intersects"); return p, i
# published heights (Wikidata) against the survey, for towers inside Tel Aviv-Yafo, where the pipeline does not use them. Matched by the building's identity in OpenStreetMap, not by height; buildings that took their height from this same list are left out
bad_items = {"Q9141733", "Q131338833", "Q20501898"}   # 377 m is feet; the other two are not finished
B = json.loads((RAW / "wikidata_heights.json").read_text(encoding="utf8"))["results"]["bindings"]; seen, E = set(), []
from osm import layer; L = layer("area"); cl = lambda n: re.sub(r"[^a-z0-9\u05d0-\u05ea]+", " ", re.sub(r"\(.*?\)|building|hotel", " ", (n or "").lower())).strip(); O = {}
for k in L.sel(lambda t: "building" in t):   # the outline that carries the item's own id or name
    t = L.t[k]
    for n in {t.get("wikidata", ""), cl(t.get("name")), cl(t.get("name:en")), cl(t.get("name:he"))}:
        if len(n) > 5: O.setdefault(n, k)
for b in B:
    q = b["i"]["value"].rsplit("/", 1)[1]; h = float(b.get("h", {}).get("value", 0)); k = next((O[n] for n in (q, cl(b["iLabel"]["value"]), cl(b.get("he", {}).get("value"))) if n in O), None)
    f = float(b.get("f", {}).get("value", 0))
    if q in seen or q in bad_items or not 60 <= h <= 300 or k is None or f and not 2.4 < h / f < 7: continue   # the same sanity rule as in the pipeline: a published height with impossible storeys counts a mast or is a mistake
    seen.add(q); g = L.g[k]; i = [j for j in T.query(g, predicate="intersects") if shapely.intersection(G[j], g).area > .4 * min(G[j].area, g.area) and A[j]["city"] == "Tel Aviv-Yafo"]
    if i and not any(A[j]["e"] & 32 for j in i): j = max(i, key=lambda j: A[j]["h"]); E.append((b["iLabel"]["value"], h, A[j]["h"]))
d = np.array([o - h for _, h, o in E]); ok = np.abs(d) < np.maximum(8, .07 * np.array([h for _, h, _ in E])); print("     outside 7 %:", [(n[:26], round(h), round(o)) for (n, h, o), g in zip(E, ok) if not g]); check(f"{len(E)} published tower heights in Tel Aviv: at least 80 % within 7 %, median error under 4 m", ok.mean() >= .8 and np.median(np.abs(d)) < 4, f"{ok.mean():.0%} within, median error {np.median(np.abs(d)):.1f} m")
p, i = near(32.083333, 34.803889, 60); k = max(i, key=lambda k: A[k]["h"]); check("Moshe Aviv Tower, Ramat Gan: 244 m (published height, used by the pipeline)", abs(A[k]["h"] - 244) < 12, f"{A[k]['h']:.0f} m {A[k]['id']}")
for i, h in [("m19151", 40), ("m31607", 40), ("m23862", 20)]: k = next(k for k, a in enumerate(A) if a["id"] == i); check(f"podium {i} ({A[k]['name']}) is not a tower: under {h} m", A[k]["h"] < h, f"{A[k]['h']:.0f} m")
for i, lo, hi in [("m64468", 55, 66), ("m29701", 95, 108)]: k = next(k for k, a in enumerate(A) if a["id"] == i); check(f"tower {i} (City Hall 62 m, Isrotel 104 m)", lo < A[k]["h"] < hi, f"{A[k]['h']:.0f} m")
# ground levels, metres over the sea
for n, lat, lon, lo, hi in [("Gordon beach", 32.0826, 34.7672, -.5, 4), ("Old Jaffa hill", 32.0541, 34.7522, 18, 40), ("Dizengoff Square", 32.07806, 34.77415, 5, 16), ("Givatayim hill (Kozlovsky)", 32.0693, 34.8133, 55, 90), ("Ayalon at HaShalom", 32.0735, 34.7930, 3, 20)]: p, _ = near(lat, lon); z = float(Z([p.x], [p.y])[0]); check(f"ground at {n}: {lo} to {hi} m", lo <= z <= hi, f"{z:.1f} m")
# addresses: city hall, theatres, museums... within 60 m of their known position
S = {}; k = 0
for (h, e), c, sc in zip(F["streets"], F["count"], F["sc"]):
    for q in range(k, k + c): S[h, F["hn"][q], F["cities"][sc][1]] = q
    k += c
TA, RG, GV = "Tel Aviv-Yafo", "Ramat Gan", "Givatayim"
for s, no, city, lat, lon in [("אבן גבירול", "69", TA, 32.08155, 34.78075), ("דיזנגוף", "50", TA, 32.0752, 34.7749), ("רוטשילד", "16", TA, 32.0631, 34.7706), ("אלנבי", "110", TA, 32.06441, 34.77219), ("שאול המלך", "27", TA, 32.0774, 34.7868)]:
    q = next((v for (h, n, c), v in S.items() if n == no and c == city and s in h), None)
    if q is None: check(f"address {s} {no}", False, "missing"); continue
    p, _ = near(lat, lon); d = np.hypot(F["x"][q] - p.x, F["n"][q] - p.y); check(f"address {s} {no}, {city}", d < 75, f"{d:.0f} m off, building height {A[F['b'][q]]['h']:.0f} m")
n = {c: sum(k for k, sc in zip(F["count"], F["sc"]) if F["cities"][sc][1] == c) for c in (TA, RG, GV)}; check("addresses in Tel Aviv, Ramat Gan, Givatayim", n[TA] > 5e4, n)
h = np.array([a["h"] for a in A]); g = np.array([a["g"] for a in A]); check("no building without height or under the sea", (h > 1.5).all() and (g > -1.5).all(), f"lowest {h.min():.1f}, ground {g.min():.1f} to {g.max():.1f}"); print("failed", bad); sys.exit(bool(bad))
