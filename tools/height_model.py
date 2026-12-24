import sys; sys.path.insert(0, "pipeline")
from muni_read import *; from roads import base_dem, Dem; from osm import *; import rasterio
from rasterio.warp import reproject, Resampling; from rasterio.transform import from_origin
g, A = buildings(); c = shapely.get_coordinates(shapely.centroid(g)); v = lambda k: np.array([np.nan if a.get(k) in (None, "") else float(a[k]) for a in A]); lo, h, fl, dm, dx = v("min_height"), v("gova_simplex_2019"), v("ms_komot"), v("dsm_mean"), v("dsm_max"); d = Dem(*base_dem()); z = d(*c.T); r = lo - z; ok = np.isfinite(r)
print("ground residual muni-GEDTM percentiles 1/10/25/50/75/90/99", np.percentile(r[ok], [1, 10, 25, 50, 75, 90, 99]).round(1))
from scipy.spatial import cKDTree
T = cKDTree(c[ok]); q = T.query(c[ok], 9)[1][:, 1:]; print("spread against the 8 nearest neighbours' median", np.percentile(abs(lo[ok] - np.median(lo[ok][q], 1)), [50, 75, 90, 95, 99]).round(2), "| GEDTM alone after its median", np.percentile(abs(r[ok] - np.median(r[ok])), [50, 75, 90, 95, 99]).round(2))
k = np.isfinite(h) & (fl > 0); print("measured height by floors", {int(n): (int((k & (fl == n)).sum()), np.percentile(h[k & (fl == n)], [10, 50, 90]).round(1).tolist()) for n in (1, 2, 3, 4, 5, 6, 8, 10, 15, 20, 30, 40)})
a = shapely.area(g); print("areas", np.percentile(a, [5, 25, 50, 75, 95]).round(), "h/roof-ground check", np.nanpercentile(abs(v("max_height") - lo - h), [50, 90, 99]).round(2), "dsm_max vs h", np.nanmedian(dx - h).round(2))
f = np.zeros((2600, 2600), "f4")
with rasterio.open(RAW / "cop30.tif") as s: reproject(rasterio.band(s, 1), f, dst_transform=from_origin(-13000 + OX - 5, 13000 + OY + 5, 10, 10), dst_crs=CRS, resampling=Resampling.bilinear)
D = Dem.__new__(Dem); i = np.clip(((13000 - c[:, 1]) / 10).astype(int), 0, 2599); j = np.clip(((c[:, 0] + 13000) / 10).astype(int), 0, 2599); s = f[i, j] - z
k = np.isfinite(h) & (a > 80) & (h > 2.5)
print("cop30-GEDTM vs measured: corr", np.corrcoef(s[k], h[k])[0, 1].round(2), "big footprints", np.corrcoef(s[k & (a > 500)], h[k & (a > 500)])[0, 1].round(2), "towers", np.corrcoef(s[k & (h > 40)], h[k & (h > 40)])[0, 1].round(2))
