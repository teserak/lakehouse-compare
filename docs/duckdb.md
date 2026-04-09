# DuckDB Integration Notes

This document covers DuckDB's cross-read capabilities with Iceberg and Delta Lake tables.

---

## DuckDB → Delta Lake (direct S3 read)

**Status: PASS ✅**

DuckDB reads Delta Lake tables from MinIO using the `delta` extension with `CREATE SECRET`
for S3 authentication. The `s3://` URI scheme is used.

```sql
CREATE SECRET delta_s3 (
    TYPE S3,
    KEY_ID 'admin',
    SECRET 'password',
    ENDPOINT 'minio:9000',
    URL_STYLE 'path',
    USE_SSL false,
    REGION 'us-east-1'
);
SELECT count(*) FROM delta_scan('s3://warehouse/delta/orders');
```

---

## DuckDB → Iceberg (direct S3 read via Nessie metadata)

**Status: PASS ✅**

DuckDB reads Iceberg tables seeded by Spark using `iceberg_scan` with the metadata
file path resolved from Nessie API v2.

### Key configuration requirement

Spark must use **`S3FileIO`** (not the default `HadoopFileIO`) when writing Iceberg
tables. `S3FileIO` writes all internal Iceberg paths (table location, manifest lists,
data files) with the **`s3://`** scheme, which DuckDB natively supports.

The default `HadoopFileIO` uses `s3a://` paths (Hadoop filesystem convention) which
DuckDB cannot resolve — it maps `s3a://` to plain HTTP, causing 404 errors.

### Spark configuration

```python
# S3FileIO — writes s3:// paths instead of s3a://
.config("spark.sql.catalog.lake.io-impl", "org.apache.iceberg.aws.s3.S3FileIO")
.config("spark.sql.catalog.lake.s3.endpoint", "http://minio:9000")
.config("spark.sql.catalog.lake.s3.access-key-id", "admin")
.config("spark.sql.catalog.lake.s3.secret-access-key", "password")
.config("spark.sql.catalog.lake.s3.path-style-access", "true")
.config("spark.sql.catalog.lake.client.region", "us-east-1")
.config("spark.sql.catalog.lake.warehouse", "s3://warehouse/iceberg")
```

Requires `iceberg-aws-bundle` in Spark packages.

### DuckDB read pattern

```python
# Resolve metadata path from Nessie API v2
resp = requests.get(f"{nessie_uri}/trees/main/contents/bench.orders")
metadata_file = resp.json()["content"]["metadataLocation"]

# Read via iceberg_scan (no allow_moved_paths!)
con.execute(f"SELECT count(*) FROM iceberg_scan('{metadata_file}')")
```

> **Note:** Do NOT use `allow_moved_paths = true` with absolute `s3://` paths — it
> causes DuckDB to resolve manifest paths relative to the metadata file, breaking
> the absolute paths.

---

## DuckDB via Trino connector (DuckLake stack)

**Status: PARTIAL — topology PASS, distributed aggregate XFAIL**

| Scenario | Result |
|---|---|
| Trino topology (1+2) | PASS |
| Trino distributed aggregate on DuckDB catalog | XFAIL |
| Trino row count on DuckDB catalog | PASS |

### Root cause

The Trino DuckDB pass-through aggregate is executed on a single worker (the connector does not
distribute aggregation across workers), so the `>= 2 workers` assertion fails.

### Practical implication

- This path validates read access to S3 parquet data from Trino.
- Do not expect distributed aggregation through the DuckDB connector.
- For multi-worker distributed Trino queries, use Iceberg or Delta Lake connectors.
