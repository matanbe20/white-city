"""Lines, nets, hoops and goals of the mapped tennis, basketball and football pitches.
The map gives the outline and the sport. How many courts stand in one outline, and which way they run, is worked out from its size;
the lines have the regulation measures and shrink only where the outline is smaller. Pitches without a sport on the map stay bare."""
import math
import numpy as np, shapely
NET, HOOP, GOAL, GOAL5 = 14, 15, 16, 17   # numbers of the props, see src/props.js
CELL = dict(tennis=(18.2, 35.5), basketball=(17.5, 30.5))

def arc(cx, cy, r, a0, a1, n=20):
    t = np.radians(np.linspace(a0, a1, n + 1)); return np.column_stack([cx + r * np.cos(t), cy + r * np.sin(t)])
def rect(x0, y0, x1, y1): return np.array([(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0)], "f8")
def both(L): return [q for l in L for q in (np.asarray(l, "f8"), -np.asarray(l, "f8"))]

def tennis(w, h):   # x across, y along; the net runs across at y = 0
    k = min(1., (w - .3) / 10.97, (h - .3) / 23.77); a, s, b, v = 5.485 * k, 4.115 * k, 11.885 * k, 6.40 * k
    return [rect(-a, -b, a, b)] + both([[(s, -b), (s, b)], [(-s, v), (s, v)], [(0, b), (0, b - .1)]]) + [np.array([(0, -v), (0, v)])], .06, [(NET, 0, 0, 0, k)]
def basketball(w, h):
    a, b = min(7.5, w / 2 - .5), min(14., h / 2 - .7); k = min(1., a / 7.5, b / 14); y = b - 1.575 * k; r = min(6.75 * k, a - .35); f = 5.8 * k; e = b - y; t = math.degrees(math.asin(min(1, e / r)))
    one = [np.array([(-2.45 * k, b), (-2.45 * k, b - f), (2.45 * k, b - f), (2.45 * k, b)]), arc(0, b - f, 1.8 * k, 180, 360, 14), arc(0, y, 1.25 * k, 180, 360, 10), np.concatenate([[(-r, b)], arc(0, y, r, 180, 360, 24), [(r, b)]])]
    return [rect(-a, -b, a, b), np.array([(-a, 0), (a, 0)]), arc(0, 0, 1.8 * k, 0, 360, 24)] + both(one), .06, [(HOOP, 0, b, 0, 1.), (HOOP, 0, -b, math.pi, 1.)]
def soccer(w, h):
    if h > 80 and w > 45:   # a full-size pitch
        a, b = min(34., w / 2 - 1.5), min(52.5, h / 2 - 1.5); d = math.degrees(math.acos(5.5 / 9.15))
        one = [np.array([(-20.16, b), (-20.16, b - 16.5), (20.16, b - 16.5), (20.16, b)]), np.array([(-9.16, b), (-9.16, b - 5.5), (9.16, b - 5.5), (9.16, b)]), arc(0, b - 11, 9.15, 270 - d, 270 + d, 14), arc(0, b - 11, .12, 0, 360, 6), arc(a, b, 1, 180, 270, 5), arc(-a, b, 1, 270, 360, 5)]
        return [rect(-a, -b, a, b), np.array([(-a, 0), (a, 0)]), arc(0, 0, 9.15, 0, 360, 36)] + both(one), .12, [(GOAL, 0, b, 0, 1.), (GOAL, 0, -b, math.pi, 1.)]
    a, b = w / 2 - .7, h / 2 - 1.1; r = min(6., a - 1.2, b * .45)
    one = [np.concatenate([[(-r - 1.2, b)], arc(-1.2, b, r, 180, 270, 9), arc(1.2, b, r, 270, 360, 9), [(r + 1.2, b)]])] if r + 1.2 < a else []
    return [rect(-a, -b, a, b), np.array([(-a, 0), (a, 0)]), arc(0, 0, min(3., a * .4), 0, 360, 24)] + both(one), .08, [(GOAL5, 0, b, 0, 1.), (GOAL5, 0, -b, math.pi, 1.)]

def frame(g):
    """middle, direction of the long side, width, length of the box round an outline"""
    c = np.array(shapely.minimum_rotated_rectangle(g).exterior.coords)[:4]; e = c[1] - c[0], c[2] - c[1]; l = [float(np.hypot(*v)) for v in e]; k = int(l[1] >= l[0]); return c.mean(0), e[k] / l[k], l[1 - k], l[k]

def split(sport, W, H):
    """courts side by side and end to end, whether they run across the outline"""
    cw, ch = CELL[sport]; best = None
    for turn in (0, 1):
        w, h = (H, W) if turn else (W, H)
        for na in range(1, 13):
            for nb in range(1, 4):
                a, b = w / na, h / nb
                if na * nb > 1 and (a < cw * .74 or b < ch * .80): continue
                s = abs(math.log(a / cw)) + abs(math.log(b / ch)) + .05 * (na * nb - 1) * (na * nb < 3)
                if best is None or s < best[0]: best = (s, na, nb, turn, a, b)
    return best[1:]

def layout(areas, skip=None):
    """areas: (tags, outline). -> lines [(points n x 2, width)], things [(kind, x, y, direction, size)], how many of each"""
    lines, things, n = [], [], {}
    for t, g in areas:
        if t.get("leisure") != "pitch" or t.get("indoor") == "yes" or t.get("building"): continue
        sp = set((t.get("sport") or "").replace(" ", "").split(";")); kinds = [k for k in ("tennis", "basketball", "soccer") if k in sp]
        if g.geom_type == "MultiPolygon": g = max(g.geoms, key=lambda q: q.area)
        if not kinds or g.geom_type != "Polygon" or skip is not None and shapely.intersection(skip, g).area > .03 * g.area: continue
        c, d, W, H = frame(g)
        if g.area < .86 * W * H or W < 8: continue
        for k in kinds[:1] if "tennis" in kinds else kinds:
            if k == "soccer":
                if W < 11 or H < 18 or not 1.1 < H / W < 2.6: continue
                cells = [(0., 0., 0, W, H)]
            else:
                na, nb, turn, a, b = split(k, W, H)
                if k == "tennis" and (a < 9 or b < 19.5) or k == "basketball" and (a < 9.5 or b < 17): continue   # paddle courts and half courts
                cells = [((i - (na - 1) / 2) * a, (j - (nb - 1) / 2) * b, turn, a, b) for i in range(na) for j in range(nb)]
            for x, y, turn, a, b in cells:
                v = np.array([-d[1], d[0]]) if turn else d; u = np.array([v[1], -v[0]]); o = c + u * x + v * y   # u across, v along the court
                L, w, P = dict(tennis=tennis, basketball=basketball, soccer=soccer)[k](a, b); lines += [(o + q[:, :1] * u + q[:, 1:] * v, w) for q in L]
                for kind, px, py, turned, size in P: things.append((kind, *(o + u * px + v * py), math.atan2(v[1], v[0]) + turned, size))
                n[k] = n.get(k, 0) + 1
    return lines, things, n
