"""Building sites in Herzliya Pituach (src/herzliya.js): level ground, forecourts and garden trees. The free height data there is a 30 m grid with the old buildings half left in it.
Each site has its own axes: u along the building, w to its right (roughly south)."""
import math, numpy as np, shapely
MS, FEDCO, O2 = (2964.1, 8714.2, -.3683), (3490.0, 9595.0, -.4517), (3490.0, 9680.0, -.2566)
def world(s, u, w): c, n = math.cos(s[2]), math.sin(s[2]); return s[0] + u * c + w * n, s[1] + u * n - w * c
def local(s, x, y): c, n = math.cos(s[2]), math.sin(s[2]); return (x - s[0]) * c + (y - s[1]) * n, (x - s[0]) * n - (y - s[1]) * c
def area(s, *p): return shapely.Polygon([world(s, *q) for q in p])
def rect(s, u0, u1, w0, w1): return area(s, (u0, w0), (u1, w0), (u1, w1), (u0, w1))
def paved(): return [rect(MS, -87, 87, -36, 26), rect(FEDCO, -28, 31, -39, 40.5), rect(O2, -56, 56, -33, 20)]
def solid(): return [area(FEDCO, (15.3, -7.2), (16.8, 7.2), (23.9, 9.9), (24.4, -9)), rect(FEDCO, 11.6, 14.2, -6.4, 5.6), rect(FEDCO, 6.2, 10, -5.4, 3.4), rect(FEDCO, 2.5, 4.9, -4.6, 2)]
PLANT = [(*world(FEDCO, u, w), 0, 5.5 + (u * 7 + w * 3) % 1.3) for w in (-15, -11.3, 12, 16) for u in (3.5, 8.5, 13.5, 18.5, 23.5)] + [(*world(MS, u, -31.5), 0, 5.2 + (u * 3.7) % 1.6) for u in (-80, -70, -60, -50, -40, -29, 28, 38, 48, 58, 68, 78)]
def level(a, x0, y1, r=2):
    """sites: rectangle (u0, u1, w0, w1), (place, height) along the axis that slopes"""
    for s, (u0, u1, w0, w1), axis, H in ((MS, (-88, 88, -34, 30), 0, ((-88, 12.4), (-20, 11.1))), (FEDCO, (-29, 29, -45, 42), 1, ((-45, 14.6), (-10, 14.2), (24, 13.3), (42, 12.8))), (O2, (-57, 55, -34, 22), 0, ((-57, 11.8), (55, 14.2)))):
        C = np.array([world(s, u, w) for u in (u0, u1) for w in (w0, w1)]); i0, i1 = int((C[:, 0].min() - x0) / r) - 8, int((C[:, 0].max() - x0) / r) + 9; j0, j1 = int((y1 - C[:, 1].max()) / r) - 8, int((y1 - C[:, 1].min()) / r) + 9
        X, Y = np.meshgrid(x0 + np.arange(i0, i1) * r, y1 - np.arange(j0, j1) * r); U, W = local(s, X, Y); d = np.hypot(np.maximum(np.maximum(u0 - U, U - u1), 0), np.maximum(np.maximum(w0 - W, W - w1), 0)); k = np.clip(1 - d / 7, 0, 1); k = k * k * (3 - 2 * k); t = np.interp((U, W)[axis], *zip(*H)); a[j0:j1, i0:i1] = a[j0:j1, i0:i1] * (1 - k) + t * k
    return a
