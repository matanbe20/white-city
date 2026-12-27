"""Search index: addresses, streets and places in Hebrew and English, tied to buildings. -> public/tiles/find.bin (gzipped JSON)"""
import collections, gzip, json, re, numpy as np
from osm import *; from muni_read import MUNI; import muni_read
if __name__ == "__main__":
    A = json.loads((WORK / "buildings.json").read_text(encoding="utf8")); G = shapely.from_wkb(np.load(WORK / "outlines.npy", allow_pickle=True)); T = shapely.STRtree(G); C = cities(); P = layer("point"); W = layer("line"); AR = layer("area"); he = lambda s: bool(re.search("[\u0590-\u05ff]", s or "")); cn = {k: next((AR.t[i].get("name:he") or AR.t[i].get("name", "") for i in AR.sel(lambda t: t.get("admin_level") == "8" and CITY.get(t.get("name:en"), t.get("name:en")) == k)), "") for k in C}
    EN = {}   # Hebrew street name -> English one, from the map
    for t in W.t:
        if t.get("highway") and t.get("name:en"): EN.setdefault(t.get("name:he") or t.get("name"), t["name:en"])
    Q = []    # Hebrew street, English, number, x, y, city
    if MUNI:
        for f in muni_read.features("addresses"):
            a, g = f["attributes"], f.get("geometry") or {}
            if not isinstance(g.get("x"), float) or not a["ms_bayit"] or re.fullmatch(r"\d*", (a["t_rechov"] or "").strip()): continue
            s = a["t_rechov"].strip(); Q.append((s, EN.get(s) or (a["t_rechov_eng"] or "").strip().title(), f"{a['ms_bayit']}{(a['knisa'] or '').strip()}", g["x"] - OX, g["y"] - OY, "Tel Aviv-Yafo"))
        if muni_read.RG:
            for f in muni_read.features("rg_numbers"):
                a, g = f["attributes"], f.get("geometry") or {}; s = (a["STREET_NAM"] or "").strip()
                if isinstance(g.get("x"), float) and a["BLDG_NUM"] and s and not re.fullmatch(r"\d*", s): Q.append((s, EN.get(s, ""), f"{a['BLDG_NUM']}{(a['BLDG_LETT'] or '').strip()}", g["x"] - OX, g["y"] - OY, "Ramat Gan"))
    X, Y = [], []
    for L in (P, AR):
        for i in L.sel(lambda t: t.get("addr:housenumber") and t.get("addr:street")): X.append(L.g[i].representative_point()); Y.append(L.t[i])
    ct = np.full(len(X), "", object)
    for k, z in C.items(): shapely.prepare(z); ct[shapely.contains(z, np.array(X, object))] = k
    for p, t, k in zip(X, Y, ct):
        if k == HOME and MUNI or k == "Ramat Gan" and muni_read.RG or not k: continue
        s = t.get("addr:street:he") or t["addr:street"]; Q.append((s, t.get("addr:street:en") or EN.get(s, "" if he(s) else s), t["addr:housenumber"], p.x, p.y, k))
    xy = np.array([(q[3], q[4]) for q in Q]); near = T.query_nearest(shapely.points(xy), max_distance=18, all_matches=False); own = np.full(len(Q), -1); own[near[0]] = near[1]; S = collections.defaultdict(dict)
    k = np.flatnonzero(own < 0); a, b = T.query(shapely.points(xy[k]), predicate="dwithin", distance=30); one = np.bincount(a, minlength=len(k)) == 1; m = one[a]; own[k[a[m]]] = b[m]; print("a little further off, but only one building there", int(m.sum()))
    for q, b in sorted(zip(Q, own), key=lambda v: v[1] < 0): S[(q[5], q[0])].setdefault(q[2], (int(b), round(q[3]), round(q[4]), q[1]))
    for t, g in zip(W.t, W.g):   # streets without a single address still can be found
        n = t.get("name:he") or t.get("name")
        if t.get("highway") in ("motorway", "trunk", "primary", "secondary", "tertiary", "residential", "unclassified", "living_street", "pedestrian") and n:
            p = g.interpolate(.5, normalized=True); k = next((k for k, z in C.items() if z.contains(p)), None)
            if k: S.setdefault((k, n), {}).setdefault("", (-1, round(p.x), round(p.y), t.get("name:en", "")))
    num = lambda h: (int(re.match(r"\d+", h)[0]) if re.match(r"\d+", h) else 0, h); names = sorted(S); cnt, hn, bi, px, pn, en = [], [], [], [], [], []; main = {}; kn = list(C)
    for s in names:
        e = {k: v for k, v in S[s].items() if k} or S[s]; L = sorted(e.items(), key=lambda v: num(v[0])); cnt.append(len(L)); en.append(collections.Counter(v[3] for v in S[s].values()).most_common(1)[0][0] or EN.get(s[1], ""))
        for h, (b, x, n, _) in L:
            if b >= 0: main.setdefault(b, len(hn))
            hn.append(h); bi.append(b); px.append(x); pn.append(n)
    KEY = ("tourism", "amenity", "historic", "leisure", "shop", "office", "railway", "place", "natural", "man_made", "building"); SKIP = {"parking", "bench", "waste_basket", "recycling", "bicycle_parking", "shelter", "vending_machine", "atm", "toilets", "drinking_water", "telephone", "post_box", "charging_station", "social_facility", "parking_entrance", "information"}; PL = {}
    for L in (AR, P):
        for i, t in enumerate(L.t):
            n, e = t.get("name:he") or t.get("name", ""), t.get("name:en", ""); k = next((k for k in KEY if t.get(k) not in (None, "no")), None)
            if not (n or e) or not k or t[k] in SKIP or t.get("boundary") or t.get("highway"): continue
            q = L.g[i].representative_point(); kind = t[k] if t[k] != "yes" else k; rank = 2 * ("wikidata" in t) + (k in ("tourism", "historic", "place", "railway")) + (L is AR); PL.setdefault((n or e, round(q.x / 300), round(q.y / 300)), [n if he(n) else "", e or ("" if he(n) else n), q, kind.replace("_", " "), rank])
    for n, e, o, kind in (("זמיר טריקים", "Zamir Tricks", 157388106, "magic and costume shop"), ("ורטיקל סיטי", "Vertical City", 157445606, "planned towers"), ("אפספלייר", "AppsFlyer", 1076716546, "company"), ("מיקרוסופט", "Microsoft", 850603618, "company"), ("כיכר אורדע", "Ordea Square", 56135949, "square"), ("כופר היישוב", "Kofer HaYishuv Square", 175068410, "square"), ("כפר היישוב", "Kfar HaYishuv Square", 175068410, "square")):   # known to people here, not on the map: placed by its address
        for i in np.nonzero(AR.id == o)[0]: PL[(n, 0, 0)] = [n, e, AR.g[i].representative_point(), kind, 3]
    PL = list(PL.values()); pb = np.full(len(PL), -1); a = T.query(np.array([p[2] for p in PL], object), predicate="within"); pb[a[0]] = a[1]; PL = [[p[0], p[1], int(b), round(p[2].x), round(p[2].y), p[3], p[4]] for p, b in zip(PL, pb)]
    out = dict(cities=[[cn[k], k] for k in kn], sc=[kn.index(s[0]) for s in names], streets=[[s[1], e] for s, e in zip(names, en)], count=cnt, hn=hn, b=bi, x=px, n=pn, main=[main.get(i, -1) for i in range(len(A))], places=PL, bx=[round(a["x"]) for a in A], bn=[round(a["n"]) for a in A], est=[a["e"] for a in A], muni=[int(a["id"][0] == "m" and a["id"][1:].isdigit()) for a in A])
    raw = json.dumps(out, separators=(",", ":"), ensure_ascii=False).encode(); (OUT / "find.bin").write_bytes(gzip.compress(raw, 9, mtime=0)); print("streets", len(names), "with English name", sum(map(bool, en)), "addresses", len(hn), "not at a building", int((own < 0).sum()), "places", len(PL), "size MB", round(len(raw) / 1e6, 1), "gz", round((OUT / "find.bin").stat().st_size / 1e6, 1)); print(collections.Counter(s[0] for s, c in zip(names, cnt) for _ in range(c)).most_common(6))
