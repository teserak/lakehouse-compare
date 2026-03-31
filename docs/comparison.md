# Lakehouse Comparison (Verified)

Last verified: `2026-03-29` (`make verify-all`).

## Verification Assumption

This PoC is designed to answer a single platform question:

Can one lakehouse approach cover a mixed engine stack with:

- `Trino` in distributed mode (`1 coordinator + 2 workers`)
- `Spark`
- `DuckDB`
- shared object storage (`S3-compatible`)

Compared options are:

- `Iceberg + Nessie`
- `Delta Lake + Hive Metastore`
- `DuckLake + PostgreSQL`

Compared engines are:

- `Trino` distributed mode (`1 coordinator + 2 workers`)
- `Spark`
- `DuckDB`

## Capability Matrix

| Capability | Iceberg + Nessie | Delta + HMS | DuckLake + PostgreSQL |
|---|---|---|---|
| Real Hive replacement path in this repo | YES | PARTIAL (still HMS-backed) | NO (DuckDB-first format) |
| Trino distributed aggregate | PASS | PASS | XFAIL |
| Trino row-count read | PASS | PASS | PASS |
| Spark read-back | PASS | PASS | N/A |
| DuckDB direct read | XFAIL | XFAIL | PASS |
| Metadata backend | Nessie | Hive Metastore | PostgreSQL |

## Results by Lakehouse

### Iceberg + Nessie

| Engine | Scenario | Result | Notes |
|---|---|---|---|
| Trino | topology (1+2) | PASS | cluster shape verified |
| Trino | distributed aggregate | PASS | both workers used |
| Trino | row count = 1M | PASS | end-to-end read OK |
| Spark | read-back | PASS | row count = 1,000,000 |
| Catalog | Nessie API smoke | PASS | `main` reference visible |
| DuckDB | direct read from S3 | XFAIL | metadata-path compatibility limitation |

### Delta + HMS

| Engine | Scenario | Result | Notes |
|---|---|---|---|
| Trino | topology (1+2) | PASS | cluster shape verified |
| Trino | distributed aggregate | PASS | both workers used |
| Trino | row count = 1M | PASS | end-to-end read OK |
| Spark | read-back | PASS | row count = 1,000,000 |
| DuckDB | direct read from S3 | XFAIL | DuckDB delta extension limitation in this setup |

### DuckLake + PostgreSQL

| Engine | Scenario | Result | Notes |
|---|---|---|---|
| DuckDB | row count = 1M | PASS | direct DuckLake read OK |
| DuckDB | schema check | PASS | expected columns present |
| DuckDB | aggregate over S3 data | PASS | S3-backed reads work |
| Trino | topology (1+2) | PASS | cluster shape verified |
| Trino | distributed aggregate | XFAIL | pass-through query executes on one worker only |
| Trino | row count = 1M | PASS | S3 parquet read works through `duckdb.system.query` |
| Spark | support for DuckLake | N/A | no connector in project scope |

## Distributed Trino Assessment

- `Iceberg + Nessie`: verified distributed execution.
- `Delta + HMS`: verified distributed execution.
- `DuckLake via Trino DuckDB connector`: not viable for distributed execution.

## Test Suite Assessment

- The suite distinguishes:
  - supported and verified (`pass`)
  - unsupported but intentionally tested (`xfail`)
  - not applicable (`not_applicable`)
- End-to-end execution is reproducible via `make verify-all`.
- Aggregated evidence is available in `reports/verification_summary.json` and `docs/verification_summary.md`.
