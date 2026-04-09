"""DuckDB reads Iceberg — DuckDB reads Iceberg tables seeded by Spark via Nessie catalog.

The key requirement is that Spark uses S3FileIO (not HadoopFileIO) so all
internal Iceberg paths (metadata, manifests, data files) use the s3:// scheme
which DuckDB natively supports, instead of s3a:// which DuckDB cannot resolve.
"""
from __future__ import annotations

import os

import duckdb
import requests

from scripts.common.reporting import write_scenario_report


def test_duckdb_reads_iceberg_via_s3():
    """T6: DuckDB reads Iceberg table data via iceberg_scan with Nessie metadata resolution.

    Strategy:
    1. Query Nessie API v2 for the exact metadataLocation of the current snapshot.
    2. Use DuckDB iceberg_scan(metadata_file) to read the table.

    Requires:
    - Spark seeded with S3FileIO (io-impl = org.apache.iceberg.aws.s3.S3FileIO)
      so all paths in Iceberg metadata use s3:// scheme.
    - DuckDB iceberg + httpfs extensions with S3 credentials.
    """
    s3_endpoint = os.environ.get("S3_ENDPOINT", "http://minio:9000")
    s3_access = os.environ.get("S3_ACCESS_KEY", "admin")
    s3_secret = os.environ.get("S3_SECRET_KEY", "password")
    nessie_uri = os.environ.get("NESSIE_URI", "http://nessie:19120/api/v2").rstrip("/")

    con = duckdb.connect()
    con.execute("INSTALL iceberg; LOAD iceberg")
    con.execute("INSTALL httpfs; LOAD httpfs")

    endpoint_host = s3_endpoint.replace("http://", "").replace("https://", "")
    con.execute(f"""
        CREATE SECRET iceberg_s3 (
            TYPE S3,
            KEY_ID '{s3_access}',
            SECRET '{s3_secret}',
            ENDPOINT '{endpoint_host}',
            URL_STYLE 'path',
            USE_SSL false,
            REGION 'us-east-1'
        )
    """)

    # Resolve exact metadata file path from Nessie API v2.
    resp = requests.get(f"{nessie_uri}/trees/main/contents/bench.orders", timeout=20)
    resp.raise_for_status()
    metadata_file = resp.json()["content"]["metadataLocation"]

    # Read Iceberg table via DuckDB iceberg_scan.
    # NOTE: Do NOT use allow_moved_paths=true — it causes DuckDB to resolve
    # manifest paths relative to the metadata file, breaking absolute s3:// paths.
    row_count = con.execute(
        f"SELECT count(*) FROM iceberg_scan('{metadata_file}')"
    ).fetchone()[0]

    assert row_count == 1_000_000, f"Expected 1M rows, got {row_count}"

    write_scenario_report(
        "duckdb_cross_read",
        engine="duckdb",
        scenario="read_iceberg_table_from_s3",
        result="pass",
        evidence={
            "row_count": row_count,
            "method": "nessie_api_v2_iceberg_scan",
            "metadata_file": metadata_file,
        },
    )
