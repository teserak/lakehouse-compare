"""Spark reads Iceberg — validates Spark can read back the seeded Iceberg table."""
from __future__ import annotations

from tests.helpers import run_spark_verify

from scripts.common.reporting import write_scenario_report

ICEBERG_PACKAGES = (
    "org.apache.iceberg:iceberg-spark-runtime-3.5_2.12:1.10.1,"
    "org.projectnessie.nessie-integrations:nessie-spark-extensions-3.5_2.12:0.104.5,"
    "org.apache.hadoop:hadoop-aws:3.3.4,"
    "com.amazonaws:aws-java-sdk-bundle:1.12.262"
)


def test_spark_reads_iceberg():
    """T7: Spark can read back the Iceberg table and sees 1M rows."""
    result = run_spark_verify(
        compose_project="lake-iceberg",
        compose_file="docker-compose.iceberg.yml",
        script="verify_iceberg.py",
        packages=ICEBERG_PACKAGES,
    )
    write_scenario_report(
        "spark_read_back",
        engine="spark",
        scenario="read_back_seeded_iceberg_table",
        result="pass",
        evidence=result,
    )
    assert result["row_count"] == 1_000_000
    assert result["max_amount"] is not None
    assert "order_id" in result["columns"]
