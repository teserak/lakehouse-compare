"""Spark reads Delta — validates Spark can read back the seeded Delta table."""
from __future__ import annotations

from tests.helpers import run_spark_verify

from scripts.common.reporting import write_scenario_report

DELTA_PACKAGES = (
    "io.delta:delta-spark_2.12:3.3.2,"
    "org.apache.hadoop:hadoop-aws:3.3.4,"
    "com.amazonaws:aws-java-sdk-bundle:1.12.262"
)


def test_spark_reads_delta():
    """T7: Spark can read back the Delta table and sees 1M rows."""
    result = run_spark_verify(
        compose_project="lake-delta",
        compose_file="docker-compose.delta.yml",
        script="verify_delta.py",
        packages=DELTA_PACKAGES,
    )
    write_scenario_report(
        "spark_read_back",
        engine="spark",
        scenario="read_back_seeded_delta_table",
        result="pass",
        evidence=result,
    )
    assert result["row_count"] == 1_000_000
    assert result["max_amount"] is not None
    assert "order_id" in result["columns"]
