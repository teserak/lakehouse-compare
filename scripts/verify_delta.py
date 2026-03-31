"""Spark read-back verification for Delta Lake.

Executed via spark-submit inside the Spark container.
Prints a JSON result to stdout for the test runner to capture.
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

from pyspark.sql import SparkSession


def _write_report(name: str, payload: dict[str, object]) -> None:
    report_dir = Path(os.environ.get("REPORT_DIR", "/workspace/reports"))
    report_dir.mkdir(parents=True, exist_ok=True)
    (report_dir / f"{name}.json").write_text(json.dumps(payload, indent=2, sort_keys=True), encoding="utf-8")


def main() -> None:
    spark = (
        SparkSession.builder.appName("verify-delta")
        .config("spark.sql.extensions", "io.delta.sql.DeltaSparkSessionExtension")
        .config("spark.sql.catalog.spark_catalog", "org.apache.spark.sql.delta.catalog.DeltaCatalog")
        .config("hive.metastore.uris", "thrift://metastore:9083")
        .config("spark.sql.warehouse.dir", "s3a://warehouse/delta")
        .config("spark.hadoop.fs.s3a.endpoint", "http://minio:9000")
        .config("spark.hadoop.fs.s3a.access.key", "admin")
        .config("spark.hadoop.fs.s3a.secret.key", "password")
        .config("spark.hadoop.fs.s3a.path.style.access", "true")
        .config("spark.hadoop.fs.s3a.impl", "org.apache.hadoop.fs.s3a.S3AFileSystem")
        .enableHiveSupport()
        .getOrCreate()
    )

    row_count = spark.sql("SELECT count(*) AS c FROM bench.orders").collect()[0]["c"]
    max_amount = spark.sql("SELECT max(amount) AS m FROM bench.orders").collect()[0]["m"]
    schema = spark.sql("DESCRIBE bench.orders").collect()
    col_names = [r["col_name"] for r in schema if not r["col_name"].startswith("#")]

    result = {
        "lakehouse": "delta",
        "engine": "spark",
        "scenario": "read_back_seeded_delta_table",
        "result": "pass",
        "row_count": row_count,
        "max_amount": max_amount,
        "columns": col_names,
    }
    _write_report("spark_read_back", result)
    print(f"SPARK_RESULT:{json.dumps(result)}")
    spark.stop()
    sys.exit(0)


if __name__ == "__main__":
    main()
