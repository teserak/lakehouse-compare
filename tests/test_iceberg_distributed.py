"""Iceberg distributed tests — Trino with 2 workers over S3/MinIO."""
from __future__ import annotations

from tests.helpers import (
    assert_cluster_has_two_workers,
    assert_used_at_least_two_workers,
    get_coordinator_ids,
    probe_distributed_query,
)
from scripts.common.reporting import write_scenario_report


def test_iceberg_cluster_has_two_workers(trino_client):
    """T1: Trino cluster topology — 1 coordinator + 2 workers."""
    cluster = assert_cluster_has_two_workers(trino_client)
    write_scenario_report(
        "trino_cluster_topology",
        engine="trino",
        scenario="cluster_topology_1_coordinator_2_workers",
        result="pass",
        evidence=cluster,
    )


def test_iceberg_trino_distributed_query(trino_client):
    """T2: Aggregate query fans out to at least two worker nodes."""
    coordinator_ids = get_coordinator_ids(trino_client)

    report = probe_distributed_query(
        trino_client,
        sql=(
            "SELECT bucket_id, sum(amount) AS total_amount "
            "FROM iceberg.bench.orders "
            "WHERE order_date >= DATE '2026-01-10' "
            "GROUP BY bucket_id "
            "ORDER BY bucket_id"
        ),
        report_name="iceberg_distributed_probe",
    )

    node_idx = report["task_columns"].index("node_id")
    used_workers = assert_used_at_least_two_workers(
        report["task_rows"], node_id_index=node_idx, coordinator_ids=coordinator_ids
    )
    assert len(used_workers) >= 2
    write_scenario_report(
        "trino_distributed_query",
        engine="trino",
        scenario="distributed_aggregate_uses_at_least_two_workers",
        result="pass",
        evidence={
            "query_id": report["query_id"],
            "worker_nodes_used": sorted(used_workers),
            "task_row_count": len(report["task_rows"]),
        },
    )


def test_iceberg_trino_row_count(trino_client):
    """T3: Trino can read all 1M rows from the Iceberg table."""
    result = trino_client.execute("SELECT count(*) FROM iceberg.bench.orders")
    row_count = int(result.rows[0][0])
    assert row_count == 1_000_000
    write_scenario_report(
        "trino_row_count",
        engine="trino",
        scenario="row_count_equals_1m",
        result="pass",
        evidence={"row_count": row_count},
    )
