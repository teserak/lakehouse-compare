# Verification Summary

Generated at: 2026-03-29T10:50:23.147912+00:00

## Result Counts

- pass: 14
- xfail: 3
- fail: 0
- not_applicable: 1

## Test Matrix

| Lakehouse | Engine | Scenario | Result | Evidence |
|---|---|---|---|---|
| delta | duckdb | read_delta_table_from_s3 | xfail | root_cause=DuckDB delta extension limitation on this table layout. |
| delta | spark | read_back_seeded_delta_table | pass | row_count=1000000 |
| delta | trino | cluster_topology_1_coordinator_2_workers | pass | - |
| delta | trino | distributed_aggregate_uses_at_least_two_workers | pass | worker_nodes_used=delta-worker-1,delta-worker-2 |
| delta | trino | row_count_equals_1m | pass | row_count=1000000 |
| ducklake | duckdb | aggregate_over_s3_ducklake_data | pass | - |
| ducklake | duckdb | row_count_equals_1m | pass | row_count=1000000 |
| ducklake | duckdb | schema_matches_expected_columns | pass | - |
| ducklake | spark | spark_support_for_ducklake | not_applicable | root_cause=DuckLake has no Spark connector in this project scope. |
| ducklake | trino | cluster_topology_1_coordinator_2_workers | pass | - |
| ducklake | trino | distributed_aggregate_uses_at_least_two_workers | xfail | root_cause=Trino duckdb connector executes DuckDB pass-through parquet scans on a single worker in this setup (S3 parquet data seeded from DuckLake with PostgreSQL metadata). |
| ducklake | trino | row_count_equals_1m | pass | row_count=1000000 |
| iceberg | catalog | nessie_api_available_and_main_ref_exists | pass | - |
| iceberg | duckdb | read_iceberg_table_from_s3 | xfail | root_cause=DuckDB iceberg extension limitation on this metadata/layout. |
| iceberg | spark | read_back_seeded_iceberg_table | pass | row_count=1000000 |
| iceberg | trino | cluster_topology_1_coordinator_2_workers | pass | - |
| iceberg | trino | distributed_aggregate_uses_at_least_two_workers | pass | worker_nodes_used=iceberg-worker-1,iceberg-worker-2 |
| iceberg | trino | row_count_equals_1m | pass | row_count=1000000 |
