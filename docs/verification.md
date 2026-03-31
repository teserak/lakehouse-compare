# Verification Methodology

Last verified: `2026-03-29` with `make verify-all`.

## Goal

The harness validates, for each lakehouse option:

1. Does it work with `Trino` distributed mode (`1 coordinator + 2 workers`)?
2. Does it work with `Spark` where applicable?
3. Does it work with `DuckDB` where applicable?
4. Is a failure expected and documented (`xfail`) or truly not applicable (`not_applicable`)?

## Verification Assumptions

- Primary target stack is fixed: `Trino distributed + Spark + DuckDB + S3-compatible storage`.
- Lakehouse candidates in scope are fixed: `Iceberg + Nessie`, `Delta + HMS`, `DuckLake + PostgreSQL`.
- Unsupported combinations are kept in the matrix and reported explicitly as `xfail` or `not_applicable` instead of being removed.

## Execution Flow

`make verify-all` runs stack workflows in deterministic order:

1. `verify-iceberg`: `down -> start -> seed -> test -> summary`
2. `verify-delta`: `down -> start -> seed -> test -> summary`
3. `verify-ducklake`: `down -> start -> seed -> test -> summary`
4. `summary`: global merged summary

Per-stack targets are:

- `verify-iceberg`
- `verify-delta`
- `verify-ducklake`

## How Distributed Trino Is Proven

For each Trino-positive stack (Iceberg, Delta):

1. Run a workload query (aggregate over `orders`).
2. Capture `query_id` via Trino REST API.
3. Query `system.runtime.tasks` for that `query_id`.
4. Remove coordinator node from task node set.
5. Assert at least 2 unique worker node IDs remain.

Cluster topology is validated separately via `system.runtime.nodes`.

## Test Categories

### Trino

- `cluster_topology_1_coordinator_2_workers`
- `distributed_aggregate_uses_at_least_two_workers`
- `row_count_equals_1m`

### Spark

- `read_back_seeded_iceberg_table`
- `read_back_seeded_delta_table`

### Catalog (Iceberg)

- `nessie_api_available_and_main_ref_exists`

### DuckDB

- `read_iceberg_table_from_s3`
- `read_delta_table_from_s3`
- `row_count_equals_1m` (DuckLake)
- `schema_matches_expected_columns` (DuckLake)
- `aggregate_over_s3_ducklake_data`

### Explicit non-support

- DuckLake through Trino DuckDB connector in distributed mode -> `xfail`
- DuckLake with Spark connector in the main matrix -> `not_applicable` (connector compatibility check is tracked separately in `docs/ducklake.md`)

## Report Format

Each normalized report file includes:

- `lakehouse`
- `engine`
- `scenario`
- `result` (`pass`, `xfail`, `fail`, `not_applicable`)
- evidence fields (`query_id`, `row_count`, `worker_nodes_used`, `root_cause`, etc.)

Global aggregation is written to:

- `reports/verification_summary.json`
- `docs/verification_summary.md`

## Current Outcome Snapshot

From the latest full run:

- `pass`: 14
- `xfail`: 3
- `not_applicable`: 1
- `fail`: 0

See `docs/verification_summary.md` for the full matrix.
