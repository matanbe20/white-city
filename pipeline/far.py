"""The always-loaded distance layer: every building as a simple block of its real outline and height (towers keep their shape), and a 4 m ground map."""
import gzip, json, struct, time, numpy as np, shapely, mapbox_earcut as earcut, rasterio.features
from PIL import Image
from rasterio.transform import from_origin
from scipy import ndimage as nd
from osm import *; import pickle
RAWO = WORK / "raw_far"; TS = 512
def prism(p, z0, z1, idv, V, N, U, I, n):
    r = np.asarray(shapely.geometry.polygon.orient(p).exterior.coords)[:-1, :2]; q = np.roll(r, -1, 0); d = q - r; L = np.hypot(*d.T); ok = L > .05; r, q, d, L = r[ok], q[ok], d[ok], L[ok]; m = len(r)
    if m < 3: return n
    nn = np.column_stack([d[:, 1], -d[:, 0]]) / L[:, None]; v = np.empty((m * 5, 3)); v[:4 * m:4, :2] = r; v[1:4 * m:4, :2] = q; v[2:4 * m:4, :2] = q; v[3:4 * m:4, :2] = r; v[:4 * m:4, 2] = v[1:4 * m:4, 2] = z0; v[2:4 * m:4, 2] = v[3:4 * m:4, 2] = z1; v[4 * m:, :2] = r; v[4 * m:, 2] = z1
    no = np.zeros((5 * m, 3)); no[:4 * m, :2] = np.repeat(nn, 4, 0); no[4 * m:, 2] = 1; u = np.zeros((5 * m, 4)); u[1:4 * m:4, 0] = u[2:4 * m:4, 0] = L; u[:4 * m, 1] = np.repeat(L, 4); u[:, 2] = z1; u[:, 3] = -30; b = np.arange(m) * 4; t = earcut.triangulate_float64(r, np.array([m], np.uint32)).reshape(-1, 3); V.append(np.column_stack([v, np.full(5 * m, idv)])); N.append(no); U.append(u); I.append(np.concatenate([np.column_stack([b, b + 1, b + 2]), np.column_stack([b, b + 2, b + 3]), t + 4 * m]) + n); return n + 5 * m
def simp(g, tol):
    s = g.simplify(tol); s = s if s.geom_type == "Polygon" and s.is_valid and s.area > .5 * g.area else g; return shapely.Polygon(s.exterior)
if __name__ == "__main__":
    t0 = time.time(); RAWO.mkdir(exist_ok=True); [f.unlink() for f in RAWO.glob("*.raw")]; A = json.loads((WORK / "buildings.json").read_text(encoding="utf8")); G = shapely.from_wkb(np.load(WORK / "outlines.npy", allow_pickle=True)); z = np.load(WORK / "buildings.npz"); BV, BN, BD, BI, vo, io = (z[k] for k in ("V", "N", "D", "I", "vo", "io")); tot = full = 0
    for ti, tj in json.loads((WORK / "tiles.json").read_text()):
        bs = np.load(WORK / "tiles" / f"{ti}_{tj}.npz")["b"]; V, N, U, I = [], [], [], []; n = 0
        for b in bs:
            a, idv = A[b], int(b)
            if a["area"] < 38 and a["h"] < 6: continue
            if a["h"] > 60 or a["src"] == 2 and a["h"] > 28: s = slice(vo[b], vo[b + 1]); v = BV[s]; V.append(np.column_stack([v, np.full(len(v), idv)])); N.append(BN[s]); U.append(np.maximum(BD[s], [0, 0, -30, -30])); I.append(BI[io[b]:io[b + 1]].reshape(-1, 3).astype("i8") + n); n += len(v); full += 1; continue
            g = max(polys(G[b]), key=lambda p: p.area); r = shapely.minimum_rotated_rectangle(g); g = r if r.geom_type == "Polygon" and a["area"] / max(r.area, 1) > (.68 if a["area"] < 400 else .85) else simp(g, 1.3); n = prism(g, a["lo"] - 1.5, a["roof"], idv, V, N, U, I, n)
        if not V: continue
        V, N, U, I = map(np.concatenate, (V, N, U, I)); x0, y0 = (ti + .5) * TS, (tj + .5) * TS; out = dict(bpos=np.clip(np.round(np.column_stack([(V[:, 0] - x0) * 64, (V[:, 2] - 256) * 64, -(V[:, 1] - y0) * 64, V[:, 3] % 65535 - 32767])), -32767, 32767).astype("<i2"), bnor=np.round(np.column_stack([N[:, 0], N[:, 2], -N[:, 1], V[:, 3] // 65535 / 127]) * 127).astype("i1"), buv=np.clip(np.round(np.column_stack([U[:, 0], U[:, 1], U[:, 2] + 32, U[:, 3] + 32]) * 64), 0, 65535).astype("<u2"), bidx=I.astype("<u4").ravel()); b = json.dumps(dict(i=ti, j=tj, far="m", c=[x0, -y0], top=float(V[:, 2].max()), a={k: [str(a.dtype), a.shape[1] if a.ndim > 1 else 1, len(a)] for k, a in out.items()}, graph=[])).encode(); b += b" " * (-len(b) % 4); tot += len(I)
        with open(RAWO / f"m_{ti}_{tj}.raw", "wb") as f:
            f.write(struct.pack("<I", len(b))); f.write(b); [f.write((r := a.tobytes()) + b"\0" * (-len(r) % 4)) for a in out.values()]
    print("far triangles", tot, "towers in full", full, round(time.time() - t0, 1), flush=True)
    m = json.loads((WORK / "dem.json").read_text()); d4 = np.asarray(np.load(WORK / "dem.npy", mmap_mode="r")[::2, ::2], "f4")[:-1, :-1]; H, W = d4.shape; tr = from_origin(m["x0"], m["y1"], 4, 4); ras = lambda g: rasterio.features.rasterize(((q, 1) for q in g), (H, W), transform=tr, dtype="u1").astype(bool); S = pickle.load(open(WORK / "tiles_state.pkl", "rb")); lay = lambda k: ras(S[k][1]); R = S["R"]; L = S["street"][1]; road = ras([shapely.buffer(g, r["w"] / 2) for g, r in zip(L, R) if r["k"] >= 0]); water = ras([sea()]) & ~lay("shoal") & ~lay("break"); rg = np.random.default_rng(1); n1 = nd.gaussian_filter(rg.standard_normal((H, W)).astype("f4"), 1.2); n1 /= n1.std(); im = np.empty((H, W, 3), "f4"); im[:] = (178, 162, 128) if JLM else (150, 138, 104)
    T = S["trees"]; tree = np.zeros((H, W), "f4"); np.add.at(tree, (((m["y1"] - T[:, 1]) / 4).astype(int).clip(0, H - 1), ((T[:, 0] - m["x0"]) / 4).astype(int).clip(0, W - 1)), 1); tree = np.clip(nd.gaussian_filter(tree, .9) * 4, 0, 1)[..., None]
    HILL = dict(yard=(174, 165, 146), dirt=(168, 150, 116), scrub=(128, 124, 88), grass=(122, 126, 80), plaza=(190, 180, 158)) if JLM else {}   # limestone, terra rossa and dry grass
    for k, c in (("yard", (146, 139, 124)), ("dirt", (158, 134, 98)), ("scrub", (102, 108, 70)), ("grass", (104, 118, 66)), ("parking", (112, 111, 108)), ("plaza", (164, 157, 144)), ("sand", (214, 194, 152)), ("pool", (90, 160, 175)), ("break", (120, 114, 104)), ("shoal", (150, 160, 130)), ("lake", (62, 80, 66))): im[lay(k)] = HILL.get(k, c)
    im[road] = (98, 98, 99); im[ras(G)] = (192, 182, 162) if JLM else (176, 172, 164); im = im * (1 - tree * .55) + np.array((62, 82, 40)) * tree * .55; im *= (1 + .06 * n1)[..., None]; land = ~water
    if not JLM: full = land.all(1); a, b = np.flatnonzero(~full)[[0, -1]]; land[:a], land[b + 1:] = land[a + 4], land[b - 4]; print('rows past the end of the mapped sea', a, H - 1 - b)   # there the shore simply goes on
    OUT.mkdir(parents=True, exist_ok=True); Image.fromarray(np.dstack([np.clip(im, 0, 255).astype("u1"), (land * 255).astype("u1")]), "RGBA").save(OUT / "ctx.webp", quality=80, method=4); hh = nd.uniform_filter(np.where(land, d4, 0), 5)[::8, ::8]; lm = nd.maximum_filter(land, 17)[::8, ::8]; (OUT / "ctx_h.bin").write_bytes(gzip.compress(np.round(hh * 50).astype("<i2").tobytes())); (OUT / "ctx_l.bin").write_bytes(gzip.compress(lm.astype("u1").tobytes())); (OUT / "ctx.json").write_text(json.dumps(dict(x0=m["x0"], z0=-m["y1"], w=W * 4, h=H * 4, gw=hh.shape[1], gh=hh.shape[0], step=32))); print("ground map", W, H, round(time.time() - t0, 1))
