"""The loading picture: the real skyline of Tel Aviv, Ramat Gan and Givatayim as seen from the sea, by day outline and with its windows lit -> public/load/night.svg, lit.svg"""
import json, sys, numpy as np; sys.path.insert(0, "pipeline"); from config import *
A = json.loads((WORK / "buildings.json").read_text(encoding="utf8")); rng = np.random.default_rng(4); Y0, Y1, W, H = -3400, 4300, 1920, 520; sx = W / (Y1 - Y0); sz = 2.35 * sx * 1.0
B = [(a["n"], a["top"], a["x"], max(9, min(60, a["area"] ** .5))) for a in A if Y0 < a["n"] < Y1 and a["x"] < 4300 and (a["h"] > 26 or a["x"] < 500 and a["h"] > 13)]
near = sorted(B, key=lambda b: -b[2]); far, lit, front = [], [], []; hz = H
for n, t, x, w in near:   # seen from the west: north is on the left
    k = 1 / (1 + max(x, 0) / 9000); X = (Y1 - n) * sx; X = W / 2 + (X - W / 2) * k; ww = max(2.6, w * sx * k * 1.25); hh = t * sz * k; r = (round(X - ww / 2, 1), round(hz - hh, 1), round(ww, 1), round(hh, 1)); (far if x > 1500 else front).append("M%s %sh%sv%sh-%sz" % (*r, r[2]))
    if hh > 14:
        for q in range(int(ww * hh / 34)): lit.append("M%.1f %.1fh1.3v1.5h-1.3z" % (r[0] + .6 + rng.random() * max(.1, ww - 1.8), r[1] + 2 + rng.random() * (hh - 4)))
svg = lambda b: f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" preserveAspectRatio="xMidYMax slice">{b}</svg>'; night = f'<path fill="#2b2f4a" d="{"".join(far)}"/><path fill="#141a30" d="{"".join(front)}"/>'
(LOAD / "night.svg").write_text(svg(night)); (LOAD / "lit.svg").write_text(svg(f'<path fill="#3d3f5e" d="{"".join(far)}"/><path fill="#1d2440" d="{"".join(front)}"/><path fill="#ffd28a" d="{"".join(lit)}"/>')); print(len(B), [round((ROOT / f"public/load/{n}.svg").stat().st_size / 1e3) for n in ("night", "lit")], "kB")
