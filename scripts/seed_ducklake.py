"""Seed DuckLake catalog — stores data as parquet on S3 (MinIO), metadata in PostgreSQL."""
from __future__ import annotations

import os

import duckdb


def main() -> None:
    pg_conn = os.environ.get("DUCKLAKE_PG_CONN", "")
    data_path = os.environ.get("DUCKLAKE_DATA", "s3://warehouse/ducklake")
    trino_probe_prefix = os.environ.get("DUCKLAKE_TRINO_PROBE_PREFIX", "s3://warehouse/ducklake/trino_probe")
    trino_probe_shards = int(os.environ.get("DUCKLAKE_TRINO_PROBE_SHARDS", "16"))

    s3_endpoint = os.environ.get("S3_ENDPOINT", "http://minio:9000")
    s3_access = os.environ.get("S3_ACCESS_KEY", "admin")
    s3_secret = os.environ.get("S3_SECRET_KEY", "password")

    con = duckdb.connect()
    con.execute("INSTALL ducklake")
    con.execute("LOAD ducklake")

    # Configure S3 for DuckLake data path
    if data_path.startswith("s3://"):
        con.execute("INSTALL httpfs")
        con.execute("LOAD httpfs")
        endpoint_host = s3_endpoint.replace("http://", "").replace("https://", "")
        con.execute(f"SET s3_endpoint='{endpoint_host}'")
        con.execute(f"SET s3_access_key_id='{s3_access}'")
        con.execute(f"SET s3_secret_access_key='{s3_secret}'")
        con.execute("SET s3_use_ssl=false")
        con.execute("SET s3_url_style='path'")
        con.execute("SET s3_region='us-east-1'")

    if pg_conn:
        con.execute("INSTALL postgres")
        con.execute("LOAD postgres")
        attach_str = f"ducklake:postgres:{pg_conn}"
    else:
        raise ValueError("DUCKLAKE_PG_CONN is required for this project")

    con.execute(f"ATTACH '{attach_str}' AS dl (DATA_PATH '{data_path}')")
    con.execute("USE dl")
    con.execute("CREATE SCHEMA IF NOT EXISTS bench")
    con.execute("SET schema='bench'")
    con.execute("DROP TABLE IF EXISTS orders")
    con.execute(
        """
        CREATE TABLE orders AS
        SELECT
            i AS order_id,
            i % 1000 AS customer_id,
            (i % 16) AS bucket_id,
            DATE '2026-01-01' + CAST(i % 30 AS INTEGER) AS order_date,
            CAST((i % 5000) / 10.0 AS DOUBLE) AS amount
        FROM range(0, 1000000) t(i)
        """
    )
    row_count = con.execute("SELECT count(*) FROM dl.bench.orders").fetchone()[0]

    # Create deterministic parquet shards for Trino duckdb.system.query probes.
    # This avoids any dependency on a .duckdb file while still testing data on S3.
    for shard_id in range(trino_probe_shards):
        shard_path = f"{trino_probe_prefix.rstrip('/')}/orders_bucket_{shard_id}.parquet"
        con.execute(
            f"""
            COPY (
                SELECT *
                FROM dl.bench.orders
                WHERE bucket_id = {shard_id}
            )
            TO '{shard_path}'
            (FORMAT PARQUET, OVERWRITE_OR_IGNORE 1)
            """
        )

    storage = "S3" if data_path.startswith("s3://") else "local"
    print(
        "Seeded DuckLake catalog with "
        f"{row_count} rows (metadata: PostgreSQL, data: {storage} → {data_path}, "
        f"Trino probe shards: {trino_probe_shards} in {trino_probe_prefix})"
    )


if __name__ == "__main__":
    main()
