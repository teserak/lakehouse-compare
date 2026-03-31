"""DuckLake direct tests — DuckDB reads DuckLake data stored as parquet on S3 (MinIO),
with metadata in PostgreSQL."""
from __future__ import annotations

import os

import duckdb

from scripts.common.reporting import write_scenario_report


def _connect_ducklake():
    """Create a DuckDB connection with DuckLake attached to S3 + PostgreSQL."""
    pg_conn = os.environ.get("DUCKLAKE_PG_CONN", "")
    data_path = os.environ.get("DUCKLAKE_DATA", "s3://warehouse/ducklake")
    s3_endpoint = os.environ.get("S3_ENDPOINT", "http://minio:9000")
    s3_access = os.environ.get("S3_ACCESS_KEY", "admin")
    s3_secret = os.environ.get("S3_SECRET_KEY", "password")

    con = duckdb.connect()
    con.execute("INSTALL ducklake")
    con.execute("LOAD ducklake")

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
        raise ValueError("DUCKLAKE_PG_CONN is required")

    con.execute(f"ATTACH '{attach_str}' AS dl (DATA_PATH '{data_path}')")
    return con


def test_ducklake_read_row_count():
    """T4: DuckDB reads DuckLake data from S3 — expected row count 1M."""
    con = _connect_ducklake()
    row_count = con.execute("SELECT count(*) FROM dl.bench.orders").fetchone()[0]
    max_amount = con.execute("SELECT max(amount) FROM dl.bench.orders").fetchone()[0]

    assert row_count == 1_000_000
    assert max_amount is not None
    write_scenario_report(
        "duckdb_row_count",
        engine="duckdb",
        scenario="row_count_equals_1m",
        result="pass",
        evidence={
            "row_count": row_count,
            "max_amount": max_amount,
            "data_storage": os.environ.get("DUCKLAKE_DATA", "s3://warehouse/ducklake"),
            "metadata_backend": "postgresql",
        },
    )


def test_ducklake_schema():
    """T5: DuckLake table has the expected columns."""
    con = _connect_ducklake()
    cols = con.execute("DESCRIBE dl.bench.orders").fetchall()
    col_names = {r[0] for r in cols}
    expected = {"order_id", "customer_id", "bucket_id", "order_date", "amount"}
    assert col_names == expected, f"Expected {expected}, got {col_names}"
    write_scenario_report(
        "duckdb_schema",
        engine="duckdb",
        scenario="schema_matches_expected_columns",
        result="pass",
        evidence={"columns": sorted(col_names)},
    )


def test_ducklake_aggregate_on_s3():
    """T6: DuckLake aggregate query reads parquet from S3 correctly."""
    con = _connect_ducklake()
    result = con.execute(
        "SELECT bucket_id, sum(amount) AS total "
        "FROM dl.bench.orders "
        "WHERE order_date >= DATE '2026-01-10' "
        "GROUP BY bucket_id "
        "ORDER BY bucket_id"
    ).fetchall()
    assert len(result) > 0, "Aggregate returned no rows"
    # Each bucket_id should have non-zero total
    for row in result:
        assert row[1] > 0, f"bucket_id {row[0]} has zero total"
    write_scenario_report(
        "duckdb_aggregate",
        engine="duckdb",
        scenario="aggregate_over_s3_ducklake_data",
        result="pass",
        evidence={"result_row_count": len(result)},
    )
