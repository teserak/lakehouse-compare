# Verification Summary

Generated at: 2026-03-29T10:30:45.765338+00:00

## Result Counts

- pass: 5
- xfail: 1
- fail: 0
- not_applicable: 0

## Test Matrix

| Lakehouse | Engine | Scenario | Result | Evidence |
|---|---|---|---|---|
| iceberg | catalog | nessie_api_available_and_main_ref_exists | pass | - |
| iceberg | duckdb | read_iceberg_table_from_s3 | xfail | root_cause=DuckDB iceberg extension limitation on this metadata/layout. |
| iceberg | spark | read_back_seeded_iceberg_table | pass | row_count=1000000 |
| iceberg | trino | cluster_topology_1_coordinator_2_workers | pass | - |
| iceberg | trino | distributed_aggregate_uses_at_least_two_workers | pass | worker_nodes_used=iceberg-worker-1,iceberg-worker-2 |
| iceberg | trino | row_count_equals_1m | pass | row_count=1000000 |
