"""Spark verify for Iceberg — reads back seeded data and reports result."""
from __future__ import annotations

import json
import os
import sys

from pyspark.sql import SparkSession


def main() -> None:
    report_dir = os.environ.get("REPORT_DIR", "/workspace/reports/iceberg")
    os.makedirs(report_dir, exist_ok=True)

    spark = (
        SparkSession.builder.appName("verify-iceberg")
        .config(
            "spark.sql.extensions",
            "org.apache.iceberg.spark.extensions.IcebergSparkSessionExtensions,"
            "org.projectnessie.spark.extensions.NessieSparkSessionExtensions",
        )
        .config("spark.sql.catalog.lake", "org.apache.iceberg.spark.SparkCatalog")
        .config("spark.sql.catalog.lake.type", "nessie")
        .config("spark.sql.catalog.lake.uri", "http://nessie:19120/api/v2")
        .config("spark.sql.catalog.lake.ref", "main")
        .config("spark.sql.catalog.lake.warehouse", "s3://warehouse/iceberg")
        # S3FileIO — same config as seed so Spark can read s3:// paths in metadata
        .config("spark.sql.catalog.lake.io-impl", "org.apache.iceberg.aws.s3.S3FileIO")
        .config("spark.sql.catalog.lake.s3.endpoint", "http://minio:9000")
        .config("spark.sql.catalog.lake.s3.access-key-id", "admin")
        .config("spark.sql.catalog.lake.s3.secret-access-key", "password")
        .config("spark.sql.catalog.lake.s3.path-style-access", "true")
        .config("spark.sql.catalog.lake.client.region", "us-east-1")
        # Hadoop fs config
        .config("spark.hadoop.fs.s3a.endpoint", "http://minio:9000")
        .config("spark.hadoop.fs.s3a.access.key", "admin")
        .config("spark.hadoop.fs.s3a.secret.key", "password")
        .config("spark.hadoop.fs.s3a.path.style.access", "true")
        .config("spark.hadoop.fs.s3a.impl", "org.apache.hadoop.fs.s3a.S3AFileSystem")
        .config("spark.hadoop.fs.s3.impl", "org.apache.hadoop.fs.s3a.S3AFileSystem")
        .config("spark.hadoop.fs.s3.endpoint", "http://minio:9000")
        .config("spark.hadoop.fs.s3.access.key", "admin")
        .config("spark.hadoop.fs.s3.secret.key", "password")
        .config("spark.hadoop.fs.s3.path.style.access", "true")
        .getOrCreate()
    )

    df = spark.sql("SELECT * FROM lake.bench.orders")
    rows = df.collect()
    row_count = len(rows)
    columns = df.columns
    max_amount = df.agg({"amount": "max"}).collect()[0][0]

    result = {
        "lakehouse": "iceberg",
        "engine": "spark",
        "scenario": "read_back_seeded_iceberg_table",
        "result": "pass" if row_count == 1_000_000 else "fail",
        "row_count": row_count,
        "max_amount": max_amount,
        "columns": columns,
    }
    print(f"SPARK_RESULT:{json.dumps(result)}")

    report_path = os.path.join(report_dir, "spark_verify.json")
    with open(report_path, "w") as f:
        json.dump(result, f, indent=2, default=str)

    spark.stop()
    if row_count != 1_000_000:
        sys.exit(1)


if __name__ == "__main__":
    main()
