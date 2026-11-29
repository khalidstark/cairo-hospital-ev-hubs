"""Overture Maps buildings (incl. Microsoft/Google-derived footprints) for Greater Cairo bbox, release 2026-11-18.0 (ODbL/CDLA). Streams only the bbox slice from S3 with DuckDB.
Output data/raw/overture_buildings.parquet (bbox slice; git-ignored). Also Overture places category=hospital as a cross-check."""
import duckdb, time
con=duckdb.connect(); con.execute("INSTALL httpfs; LOAD httpfs; INSTALL spatial; LOAD spatial; SET s3_region='us-west-2';")
REL="2026-11-18.0"; bb="bbox.xmin>31.0 AND bbox.xmax<31.9 AND bbox.ymin>29.7 AND bbox.ymax<30.3"
t=time.time()
con.execute(f"""COPY (SELECT id, height, num_floors, class, subtype, names.primary AS name, sources[1].dataset AS src, ST_AsWKB(geometry) AS wkb
 FROM read_parquet('s3://overturemaps-us-west-2/release/{REL}/theme=buildings/type=building/*', hive_partitioning=1) WHERE {bb}) TO 'data/raw/overture_buildings_all.parquet' (FORMAT PARQUET)""")
print("buildings",con.execute("select count(*) from 'data/raw/overture_buildings_all.parquet'").fetchone(),time.time()-t)
