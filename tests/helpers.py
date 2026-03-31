from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path
from typing import Any

from scripts.common.reporting import write_report
from scripts.common.trino_rest import TrinoRestClient


def fetch_scalar(client: TrinoRestClient, sql: str) -> Any:
    result = client.execute(sql)
    assert result.rows, f"Query returned no rows: {sql}"
    return result.rows[0][0]


def assert_cluster_has_two_workers(client: TrinoRestClient) -> dict[str, int]:
    result = client.execute(
        "SELECT coordinator, count(*) AS c FROM system.runtime.nodes GROUP BY coordinator ORDER BY coordinator"
    )
    rows = {bool(row[0]): int(row[1]) for row in result.rows}
    assert rows.get(True, 0) == 1, f"Expected exactly one coordinator, got {rows}"
    assert rows.get(False, 0) == 2, f"Expected exactly two workers, got {rows}"
    return {"coordinator_count": rows.get(True, 0), "worker_count": rows.get(False, 0)}


def probe_distributed_query(
    client: TrinoRestClient,
    *,
    sql: str,
    report_name: str,
) -> dict[str, Any]:
    """Execute a query and inspect Trino task distribution across workers."""
    import time

    query = client.execute(sql)
    time.sleep(1.5)

    task_sql = (
        "SELECT query_id, node_id, state, splits, completed_splits "
        "FROM system.runtime.tasks "
        f"WHERE query_id = '{query.query_id}'"
    )
    tasks = client.execute(task_sql)

    report = {
        "query_id": query.query_id,
        "query_sql": sql,
        "result_row_count": len(query.rows),
        "query_stats": query.stats,
        "task_rows": tasks.rows,
        "task_columns": tasks.columns,
    }
    write_report(report_name, report)
    return report


def get_coordinator_ids(client: TrinoRestClient) -> set[str]:
    nodes = client.execute("SELECT node_id, coordinator FROM system.runtime.nodes")
    return {str(row[0]) for row in nodes.rows if bool(row[1])}


def assert_used_at_least_two_workers(
    task_rows: list[list[Any]], *, node_id_index: int, coordinator_ids: set[str]
) -> set[str]:
    worker_nodes = {
        str(row[node_id_index])
        for row in task_rows
        if row[node_id_index] is not None and str(row[node_id_index]) not in coordinator_ids
    }
    assert len(worker_nodes) >= 2, f"Expected query to use at least two workers, got {worker_nodes}"
    return worker_nodes


def run_spark_verify(compose_project: str, compose_file: str, script: str, packages: str) -> dict[str, Any]:
    """Run a Spark verification script inside the Spark container and return parsed JSON result."""
    cmd = [
        "docker", "compose", "-p", compose_project, "-f", compose_file,
        "exec", "-T", "spark",
        "/opt/spark/bin/spark-submit",
        "--conf", "spark.jars.ivy=/tmp/.ivy2",
        "--packages", packages,
        f"/workspace/scripts/{script}",
    ]
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=300)

    # Parse the SPARK_RESULT JSON from stdout
    for line in result.stdout.splitlines():
        if line.startswith("SPARK_RESULT:"):
            return json.loads(line[len("SPARK_RESULT:"):])

    raise RuntimeError(
        f"Spark verification failed. stdout={result.stdout[-2000:]}, stderr={result.stderr[-2000:]}"
    )
