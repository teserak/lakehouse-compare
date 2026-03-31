# Delta Stack (`Delta Lake + Hive Metastore`)

## Purpose

Validate Delta in the same distributed Trino and Spark harness.

This stack is a control stack for engine behavior, not a full Hive replacement path in current form.

## Components

- `Trino 480`: 1 coordinator + 2 workers
- `Spark 3.5.5`
- `Hive Metastore 4.0`
- `MinIO` (S3-compatible storage)
- `runner` (pytest + DuckDB)

## Data Model

- Table: `delta.bench.orders`
- Rows: `1,000,000`
- Storage path base: `s3://warehouse/delta/orders`
- Metadata: Hive Metastore

## Verified Scenarios (2026-03-29)

| Engine | Scenario | Result |
|---|---|---|
| Trino | topology (1+2) | PASS |
| Trino | distributed aggregate | PASS |
| Trino | row count = 1M | PASS |
| Spark | read-back | PASS |
| DuckDB | direct Delta read | XFAIL |

## Interpretation

- Distributed Trino support is confirmed.
- Spark interoperability is confirmed.
- DuckDB direct Delta read is currently an expected limitation in this setup (`xfail`).
- Because this stack remains HMS-backed, it does not demonstrate Hive removal by itself.

## Commands

```bash
make verify-delta
make summary-delta
```

Summary file: `docs/verification_summary_delta.md`.
