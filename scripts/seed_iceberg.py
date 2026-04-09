from __future__ import annotations

from pyspark.sql import SparkSession
from pyspark.sql.functions import col, expr


def main() -> None:
    spark = (
        SparkSession.builder.appName("seed-iceberg")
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
        # Use S3FileIO instead of HadoopFileIO — writes all paths with s3://
        # (not s3a://), which makes Iceberg metadata DuckDB-compatible.
        .config("spark.sql.catalog.lake.io-impl", "org.apache.iceberg.aws.s3.S3FileIO")
        .config("spark.sql.catalog.lake.s3.endpoint", "http://minio:9000")
        .config("spark.sql.catalog.lake.s3.access-key-id", "admin")
        .config("spark.sql.catalog.lake.s3.secret-access-key", "password")
        .config("spark.sql.catalog.lake.s3.path-style-access", "true")
        .config("spark.sql.catalog.lake.client.region", "us-east-1")
        # Hadoop fs.s3a config is still needed for Spark's own I/O (shuffle, etc.)
        .config("spark.hadoop.fs.s3a.endpoint", "http://minio:9000")
        .config("spark.hadoop.fs.s3a.access.key", "admin")
        .config("spark.hadoop.fs.s3a.secret.key", "password")
        .config("spark.hadoop.fs.s3a.path.style.access", "true")
        .config("spark.hadoop.fs.s3a.impl", "org.apache.hadoop.fs.s3a.S3AFileSystem")
        # Also register s3:// scheme so Spark can read back s3:// paths written by S3FileIO
        .config("spark.hadoop.fs.s3.impl", "org.apache.hadoop.fs.s3a.S3AFileSystem")
        .config("spark.hadoop.fs.s3.endpoint", "http://minio:9000")
        .config("spark.hadoop.fs.s3.access.key", "admin")
        .config("spark.hadoop.fs.s3.secret.key", "password")
        .config("spark.hadoop.fs.s3.path.style.access", "true")
        .config("spark.sql.shuffle.partitions", "64")
        .getOrCreate()
    )

    spark.sql("CREATE NAMESPACE IF NOT EXISTS lake.bench")
    spark.sql("DROP TABLE IF EXISTS lake.bench.orders")
    spark.sql(
        """
        CREATE TABLE lake.bench.orders (
            order_id BIGINT,
            customer_id BIGINT,
            bucket_id BIGINT,
            order_date DATE,
            amount DOUBLE
        )
        USING iceberg
        PARTITIONED BY (bucket_id, days(order_date))
        TBLPROPERTIES ('format-version'='2')
        """
    )

    df = (
        spark.range(0, 1_000_000).withColumnRenamed("id", "order_id")
        .withColumn("customer_id", expr("order_id % 1000"))
        .withColumn("bucket_id", expr("order_id % 16"))
        .withColumn("day_offset", expr("order_id % 30"))
        .withColumn("order_date", expr("date_add(to_date('2026-01-01'), CAST(day_offset AS INT))"))
        .withColumn("amount", (col("order_id") % 5000).cast("double") / expr("10.0"))
        .drop("day_offset")
        .repartition(64, "bucket_id")
    )

    df.select("order_id", "customer_id", "bucket_id", "order_date", "amount").writeTo("lake.bench.orders").append()
    spark.sql("SELECT count(*) AS row_count FROM lake.bench.orders").show(truncate=False)
    spark.stop()


if __name__ == "__main__":
    main()
