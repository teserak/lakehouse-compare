# Verification Summary

Generated at: 2026-03-29T10:50:18.460345+00:00

## Result Counts

- pass: 5
- xfail: 1
- fail: 0
- not_applicable: 1

## Test Matrix

| Lakehouse | Engine | Scenario | Result | Evidence |
|---|---|---|---|---|
| ducklake | duckdb | aggregate_over_s3_ducklake_data | pass | - |
| ducklake | duckdb | row_count_equals_1m | pass | row_count=1000000 |
| ducklake | duckdb | schema_matches_expected_columns | pass | - |
| ducklake | spark | spark_support_for_ducklake | not_applicable | root_cause=DuckLake has no Spark connector in this project scope. |
| ducklake | trino | cluster_topology_1_coordinator_2_workers | pass | - |
| ducklake | trino | distributed_aggregate_uses_at_least_two_workers | xfail | root_cause=Trino duckdb connector executes DuckDB pass-through parquet scans on a single worker in this setup (S3 parquet data seeded from DuckLake with PostgreSQL metadata). |
| ducklake | trino | row_count_equals_1m | pass | row_count=1000000 |
