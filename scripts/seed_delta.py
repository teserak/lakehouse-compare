from __future__ import annotations

from pyspark.sql import SparkSession
from pyspark.sql.functions import col, expr


def main() -> None:
    spark = (
        SparkSession.builder.appName("seed-delta")
        .config("spark.sql.extensions", "io.delta.sql.DeltaSparkSessionExtension")
        .config("spark.sql.catalog.spark_catalog", "org.apache.spark.sql.delta.catalog.DeltaCatalog")
        .config("hive.metastore.uris", "thrift://metastore:9083")
        .config("spark.sql.warehouse.dir", "s3a://warehouse/delta")
        .config("spark.hadoop.fs.s3a.endpoint", "http://minio:9000")
        .config("spark.hadoop.fs.s3a.access.key", "admin")
        .config("spark.hadoop.fs.s3a.secret.key", "password")
        .config("spark.hadoop.fs.s3a.path.style.access", "true")
        .config("spark.hadoop.fs.s3a.impl", "org.apache.hadoop.fs.s3a.S3AFileSystem")
        .config("spark.sql.shuffle.partitions", "64")
        .enableHiveSupport()
        .getOrCreate()
    )

    spark.sql("CREATE DATABASE IF NOT EXISTS bench")
    spark.sql("DROP TABLE IF EXISTS bench.orders")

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

    (
        df.write.format("delta")
        .mode("overwrite")
        .partitionBy("bucket_id")
        .option("path", "s3a://warehouse/delta/orders")
        .saveAsTable("bench.orders")
    )

    spark.sql("SELECT count(*) AS row_count FROM bench.orders").show(truncate=False)
    spark.stop()


if __name__ == "__main__":
    main()
