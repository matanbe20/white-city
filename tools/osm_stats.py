import json, sys, collections; sys.path.insert(0, 'pipeline')
import numpy as np, shapely, pyarrow.parquet as pq
from config import *
a = pq.read_table(WORK / 'osm_area.parquet'); T = [json.loads(t) for t in a['tags'].to_pylist()]; G = shapely.from_wkb(np.array(a['wkb'].to_pylist(), dtype=object))
C = {t.get('name:en') or t.get('name'): g for t, g in zip(T, G) if t.get('boundary') == 'administrative' and t.get('admin_level') == '8'}
print(sorted(str(k) for k in C))
B = [i for i, t in enumerate(T) if t.get('building', 'no') != 'no']; P = [i for i, t in enumerate(T) if t.get('building:part', 'no') != 'no']; c = shapely.centroid(G)
print('parts', len(P))
for n, g in C.items():
    if not any(k in str(n) for k in ('Tel-Aviv', 'Azor', 'Givat Sh', 'Givat Sh', 'Zzz')): continue
    shapely.prepare(g); m = [i for i in B if shapely.contains(g, c[i])]; f = lambda *k: sum(any(q in T[i] for q in k) for i in m)
    ar = sum(shapely.area(G[i]) for i in m); hv = sum(shapely.area(G[i]) for i in m if 'height' in T[i] or 'building:levels' in T[i])
    print(f"{n}: {len(m)} buildings | levels {f('building:levels')} height {f('height')} either {f('height','building:levels')} ({hv/max(ar,1):.0%} of area) | addr {f('addr:housenumber')} year {f('start_date')} | parts {sum(shapely.contains(g, c[i]) for i in P)}")
for lay in ('point', 'line'):
    t = [json.loads(x) for x in pq.read_table(WORK / f'osm_{lay}.parquet')['tags'].to_pylist()]
    for k in ('natural=tree', 'addr:housenumber', 'highway=street_lamp', 'highway=traffic_signals', 'shop', 'highway=crossing', 'highway=bus_stop', 'natural=tree_row', 'railway=light_rail', 'highway=residential', 'natural=coastline'):
        q = k.split('='); print(lay, k, sum((q[0] in x and (len(q) < 2 or x[q[0]] == q[1])) for x in t), end=' ; ')
    print()
