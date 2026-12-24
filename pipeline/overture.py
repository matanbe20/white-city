"""Overture Maps buildings (ODbL) for the map area -> data/raw/overture_<type>.parquet"""
import duckdb, sys
from config import *
rel = sys.argv[1]; W, S, E, N = CONTEXT
c = duckdb.connect(); c.execute("install httpfs; load httpfs; install spatial; load spatial; set s3_region='us-west-2'")
for t, th in (('building', 'buildings'), ('building_part', 'buildings'), ('address', 'addresses')):
    try:
        c.execute(f"copy (select * from read_parquet('s3://overturemaps-us-west-2/release/{rel}/theme={th}/type={t}/*', hive_partitioning=1) where bbox.xmin between {W} and {E} and bbox.ymin between {S} and {N}) to '{(RAW / f'overture_{t}.parquet').as_posix()}' (format parquet)")
        print(t, c.execute(f"select count(*) from '{(RAW / f'overture_{t}.parquet').as_posix()}'").fetchone())
    except Exception as e: print(t, 'FAILED', str(e)[:300])
