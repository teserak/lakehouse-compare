# Verification Summary

Generated at: 2026-04-09T03:16:01.679988+00:00

## Result Counts

- pass: 5
- xfail: 0
- fail: 0
- not_applicable: 0

## Test Matrix

| Lakehouse | Engine | Scenario | Result | Evidence |
|---|---|---|---|---|
| delta | duckdb | read_delta_table_from_s3 | pass | row_count=1000000 |
| delta | spark | read_back_seeded_delta_table | pass | row_count=1000000 |
| delta | trino | cluster_topology_1_coordinator_2_workers | pass | - |
| delta | trino | distributed_aggregate_uses_at_least_two_workers | pass | worker_nodes_used=delta-worker-1,delta-worker-2 |
| delta | trino | row_count_equals_1m | pass | row_count=1000000 |
