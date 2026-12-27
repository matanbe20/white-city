"""work/ -> flat little-endian buffers per tile for pack.mjs, and the building table the shaders read."""
import json, struct, numpy as np
from scipy.spatial import cKDTree; from tiles import Z; from config import *
TS = 512
def q(a, s): return np.clip(np.round(a * s), -32767, 32767).astype("<i2")
if __name__ == "__main__":
    ZZ = np.load(WORK / "buildings.npz"); V, N, D, I, vo, io = (ZZ[k] for k in ("V", "N", "D", "I", "vo", "io")); A = json.loads((WORK / "buildings.json").read_text(encoding="utf8")); P = np.load(WORK / "props.npy"); P = P[np.argsort(P[:, 0], kind="stable")]; hide = [i for v in json.loads((OUT / "landmarks.json").read_text()).values() for i in v["hide"]]; P = P[~np.isin(P[:, 0], hide)];   # nothing stays floating over a block that a hand-made landmark replaces
    SG = np.load(WORK / "poles.npy"); R = WORK / "raw"; R.mkdir(exist_ok=True); [f.unlink() for f in R.glob("*.raw")]; T = json.loads((WORK / "tiles.json").read_text())
    for i, j in T:
        t = np.load(WORK / "tiles" / f"{i}_{j}.npz"); cx, cy = (i + .5) * TS, (j + .5) * TS; bs = t["b"]; out, h = {}, {}
        def put(k, a): out[k] = np.ascontiguousarray(a)
        if len(bs):
            vi = np.concatenate([np.arange(vo[b], vo[b + 1]) for b in bs]); ii, base = [], 0
            for b in bs: ii.append(I[io[b]:io[b + 1]].astype("i8") + base); base += vo[b + 1] - vo[b]
            v = V[vi]; k = np.repeat(bs, vo[bs + 1] - vo[bs]); n = N[vi]; d = D[vi]; roof = d[:, 1] < 0; put("bpos", np.column_stack([q(v[:, 0] - cx, 64), q(v[:, 2] - 256, 64), q(-(v[:, 1] - cy), 64), (k % 65535 - 32767).astype("<i2")])); put("bnor", np.clip(np.round(np.column_stack([n[:, 0], n[:, 2], -n[:, 1], k // 65535 / 127]) * 127), -127, 127).astype("i1"))
            put("buv", np.column_stack([np.clip(d[:, 0] * 64, 0, 65535), np.where(roof, 0, np.clip(d[:, 1] * 64, 1, 65535)), np.clip((d[:, 2] + 32) * 64, 0, 65535), np.clip((d[:, 3] + 32) * 64, 0, 65535)]).round().astype("<u2")); put("bidx", np.concatenate(ii).astype("<u4")); h["top"] = float(v[:, 2].max())
        g, c, gi = t["gV"], t["gC"], t["gI"]
        gb = 0. if not len(g) or -250 < g[:, 2].min() and g[:, 2].max() < 250 else round((g[:, 2].min() + g[:, 2].max()) / 2)   # heights are kept within 256 m of a level of the tile's own where the land is high
        if gb: h["gb"] = gb
        if len(g): put("gpos", np.column_stack([q(g[:, 0] - cx, 64), q(g[:, 2] - gb, 128), q(-(g[:, 1] - cy), 64), c.astype("<i2")])); put("gidx", gi.astype("<u4")); h["lo"], h["hi"] = float(g[:, 2].min()), float(g[:, 2].max())
        if len(bs): lo, hi = np.searchsorted(P[:, 0], bs), np.searchsorted(P[:, 0], bs, "right"); pr = P[np.concatenate([np.arange(a, b) for a, b in zip(lo, hi)]).astype(int)] if (hi > lo).any() else P[:0]
        else: pr = P[:0]
        be, se = t["bench"], t["sea"]; q0 = WORK / "traffic" / f"{i}_{j}"; ca = np.load(f"{q0}.npz")["cars"] if q0.with_suffix(".npz").exists() else np.zeros((0, 5)); put("props", np.concatenate([np.column_stack([pr[:, 1], pr[:, 2] - cx, pr[:, 4], -(pr[:, 3] - cy), pr[:, 5], pr[:, 6]]), np.column_stack([np.full(len(be), 3), be[:, 0] - cx, be[:, 2], -(be[:, 1] - cy), be[:, 3], np.ones(len(be))]), np.column_stack([se[:, 0], se[:, 1] - cx, se[:, 3], -(se[:, 2] - cy), se[:, 4], se[:, 5]]), np.column_stack([ca[:, 4] + 10, ca[:, 0] - cx, ca[:, 2], -(ca[:, 1] - cy), ca[:, 3], np.ones(len(ca))])]).astype("<f4")); inst = lambda a, w: np.column_stack([a[:, 0] - cx, a[:, 2], -(a[:, 1] - cy), *a[:, 3:].T]).astype("<f4") if len(a) else np.zeros((0, w), "<f4"); put("trees", inst(t["trees"], 6)); put("lamps", inst(t["lamps"], 5)); put("sig", inst(SG[(np.floor(SG[:, 0] / 512) == i) & (np.floor(SG[:, 1] / 512) == j)], 6))
        gx, gy = np.meshgrid(np.arange(65) * 8 + i * TS, (j + 1) * TS - np.arange(65) * 8); put("dem", Z(gx.ravel(), gy.ravel()).astype("<f4").reshape(-1, 1))
        if JLM:   # an 8 m grid turns a wall into a slope: the cells it runs through get heights every metre, for the people who walk there
            import shapely, jerusalem; cx0, cy0 = gx[:64, :64].ravel(), gy[:64, :64].ravel(); e = jerusalem.cuts()["edge"]; k = np.flatnonzero(shapely.intersects(shapely.box(cx0, cy0 - 8, cx0 + 8, cy0), e.buffer(5.2)) ) if e.distance(shapely.box(i * TS, j * TS, (i + 1) * TS, (j + 1) * TS)) < 6 else np.zeros(0, int)
            if len(k): u, v = np.meshgrid(np.arange(9.), np.arange(9.)); put("fin", np.column_stack([k, Z((cx0[k][:, None] + u.ravel()).ravel(), (cy0[k][:, None] - v.ravel()).ravel()).reshape(len(k), 81)]).astype("<f4"))
        nf = q0.with_suffix(".json"); net = json.loads(nf.read_text(encoding="utf8")) if nf.exists() else dict(graph=[], walks=[])
        b = json.dumps(dict(i=i, j=j, c=[cx, -cy], **h, a={k: [str(a.dtype), a.shape[1] if a.ndim > 1 else 1, len(a)] for k, a in out.items()}, **net), separators=(",", ":")).encode(); b += b" " * (-len(b) % 4)
        with open(R / f"{i}_{j}.raw", "wb") as f:
            f.write(struct.pack("<I", len(b))); f.write(b)
            for a in out.values(): r = a.tobytes(); f.write(r + b"\0" * (-len(r) % 4))
    OUT.mkdir(parents=True, exist_ok=True); rng = np.random.default_rng(7); np.array([[a["g"], a["top"], a["fl"], a["st"] + 16 * a.get("tone", 0), a["y"], rng.random(), a["r"] + 2 * a["pil"], a["use"], a["lo"], a["src"] + 8 * a["rgb"], a["h"], a["ang"]] for a in A], "<f4").tofile(OUT / "buildings.bin"); print("tiles", len(T), "buildings", len(A))
