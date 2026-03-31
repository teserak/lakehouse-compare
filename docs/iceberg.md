# Iceberg Stack (`Iceberg + Nessie`)

## Purpose

Validate Iceberg as a real Hive-replacement candidate while keeping compatibility with distributed Trino and Spark.

## Components

- `Trino 480`: 1 coordinator + 2 workers
- `Spark 3.5.5`
- `Nessie 0.104.5`
- `MinIO` (S3-compatible storage)
- `runner` (pytest + DuckDB)

## Data Model

- Table: `iceberg.bench.orders`
- Rows: `1,000,000`
- Storage path base: `s3://warehouse/iceberg/...`
- Metadata catalog: Nessie (`main` ref)

## Verified Scenarios (2026-03-29)

| Engine | Scenario | Result |
|---|---|---|
| Trino | topology (1+2) | PASS |
| Trino | distributed aggregate | PASS |
| Trino | row count = 1M | PASS |
| Spark | read-back | PASS |
| Catalog | Nessie API + `main` ref | PASS |
| DuckDB | direct Iceberg read | XFAIL |

## Interpretation

- Distributed Trino support is confirmed.
- Spark interoperability is confirmed.
- Nessie catalog path is confirmed.
- DuckDB direct Iceberg read remains a known limitation in this setup (captured as explicit `xfail`).

## Commands

```bash
make verify-iceberg
make summary-iceberg
```

Summary file: `docs/verification_summary_iceberg.md`.
