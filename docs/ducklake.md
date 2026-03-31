# DuckLake Stack (`DuckLake + PostgreSQL`)

## Purpose

Validate DuckLake in a DuckDB-first architecture with shared metadata storage.

## Components

- `DuckDB` (primary query engine)
- `PostgreSQL 17` (DuckLake metadata backend)
- `MinIO` (S3-compatible data storage)
- `Trino 480` cluster present for explicit negative validation via DuckDB JDBC connector
- `runner` (pytest)

## Why PostgreSQL Here

DuckLake can run with different metadata backends, but PostgreSQL is intentionally used for this project because:

- it provides shared transactional metadata access,
- it matches a multi-client setup better than local single-user metadata,
- it lets us test realistic concurrency-oriented behavior for DuckDB-native workflows.

## Verified Scenarios (2026-03-29)

| Engine | Scenario | Result |
|---|---|---|
| DuckDB | row count = 1M | PASS |
| DuckDB | schema check | PASS |
| DuckDB | aggregate over S3 data | PASS |
| Trino | topology (1+2) | PASS |
| Trino | distributed aggregate | XFAIL |
| Trino | row count = 1M | PASS |
| Spark | DuckLake support | N/A |

## Interpretation

- DuckLake works well for DuckDB with PostgreSQL metadata and S3 data.
- Trino can read the seeded S3 parquet files (row count passes) through `duckdb.system.query`.
- Distributed Trino execution is still not viable for DuckLake in this setup because the pass-through aggregate is executed on a single worker.
- Spark support for DuckLake is not available in project scope.

## Optional Spark Extension

Checked connector: `ducklake-spark`.

- repository: [motherduckdb/ducklake-spark](https://github.com/motherduckdb/ducklake-spark)
- tested jar: `ducklake-spark_2.12-0.1.0-SNAPSHOT.jar`
- test date: `2026-03-29`

Observed result in this environment:

- Spark can load the connector classes and start catalog initialization.
- Append to `ducklake.bench.orders` fails before write with:
  - `Only DuckLake versions 0.1, 0.2, 0.3-dev1 and 0.3 are supported`
- DuckDB in this stack is `v1.5.1`, so current connector/catalog compatibility is not sufficient for this PoC baseline.

Status in this PoC remains `N/A` for DuckLake + Spark in the main matrix.

## Commands

```bash
make verify-ducklake
make summary-ducklake
```

Summary file: `docs/verification_summary_ducklake.md`.
