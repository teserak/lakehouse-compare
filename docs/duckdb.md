# Trino DuckDB Connector Notes

This document tracks the Trino-side behavior when querying DuckDB-backed tables in a distributed cluster.

## Context

In this project, Trino accesses DuckLake-seeded parquet files through the `duckdb` connector and the table function:

- `duckdb.system.query(...)`

Data plane used by this check:

- parquet files stored in `MinIO` (`S3-compatible`)
- metadata seeded in DuckLake (`PostgreSQL + S3`), then validated from Trino by querying those S3 parquet files

Cluster shape:

- 1 Trino coordinator
- 2 Trino workers

## Verified Outcome (2026-03-29)

| Scenario | Result |
|---|---|
| Trino topology (1+2) | PASS |
| Trino distributed aggregate on DuckDB catalog | XFAIL |
| Trino row count on DuckDB catalog | PASS |

## Root Cause

The Trino DuckDB pass-through aggregate is executed on a single worker in this setup, so distributed execution proof (`>=2` workers) fails.

## Practical Implication

- This path can validate read access to S3 parquet data.
- Do not treat this connector path as a distributed Trino lakehouse solution.
- For distributed Trino with object storage, use formats/connectors designed for split distribution (Iceberg/Delta).
