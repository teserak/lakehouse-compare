# Lakehouse Comparison PoC

This PoC helps platform/data teams choose a lakehouse setup for a mixed engine stack.

## Verification Objective

Find which lakehouse option can be used in a stack that requires:

- `Trino` in distributed mode (`1 coordinator + 2 workers`)
- `Spark`
- `DuckDB`
- object storage (`S3-compatible`)

The project evaluates three options:

- `Iceberg + Nessie`
- `Delta Lake + Hive Metastore`
- `DuckLake + PostgreSQL`

## What This PoC Checks

For each relevant stack/engine combination:

- cluster topology correctness for distributed Trino (`1+2`)
- real distributed execution proof via `system.runtime.tasks`
- row-count correctness (`1,000,000` rows)
- Spark read-back where applicable
- DuckDB direct-read behavior where applicable
- explicit unsupported paths as `xfail` or `not_applicable`

## Current Architecture

### Iceberg stack

- Metadata: `Nessie`
- Storage: `MinIO` (`s3://warehouse/iceberg/...`)
- Engines checked: Trino, Spark, DuckDB

### Delta stack

- Metadata: `Hive Metastore`
- Storage: `MinIO` (`s3://warehouse/delta/...`)
- Engines checked: Trino, Spark, DuckDB

### DuckLake stack

- Metadata: `PostgreSQL`
- Storage: `MinIO` (`s3://warehouse/ducklake/...`)
- Engines checked: DuckDB + Trino (S3 parquet passthrough via DuckDB connector), Spark marked N/A in current scope
- Trino probe source: deterministic parquet shard files generated during seed (`s3://warehouse/ducklake/trino_probe/orders_bucket_*.parquet`)

## How to Use

Prerequisites:

- Docker + Docker Compose v2
- GNU Make

Run full validation:

```bash
make verify-all
```

Stop and clean all running stacks after verification:

```bash
make down-all
```

Run per stack:

```bash
make verify-iceberg
make verify-delta
make verify-ducklake
```

Generate summaries:

```bash
make summary
make summary-iceberg
make summary-delta
make summary-ducklake
```

Raw JSON reports are written under `reports/<stack>/`.

## Latest Verified Results

Latest full run: `2026-04-09` via `make verify-all`.

Overall:

- `pass`: 16
- `xfail`: 1
- `not_applicable`: 1
- `fail`: 0

### Test Matrix by Lakehouse

| Lakehouse | Engine | Scenario | Result |
|---|---|---|---|
| Iceberg + Nessie | Trino | topology (1+2) | PASS |
| Iceberg + Nessie | Trino | distributed aggregate | PASS |
| Iceberg + Nessie | Trino | row count 1M | PASS |
| Iceberg + Nessie | Spark | read-back | PASS |
| Iceberg + Nessie | Catalog | Nessie API + `main` ref | PASS |
| Iceberg + Nessie | DuckDB | direct read | **PASS** |
| Delta + HMS | Trino | topology (1+2) | PASS |
| Delta + HMS | Trino | distributed aggregate | PASS |
| Delta + HMS | Trino | row count 1M | PASS |
| Delta + HMS | Spark | read-back | PASS |
| Delta + HMS | DuckDB | direct read | **PASS** |
| DuckLake + PostgreSQL | DuckDB | row count 1M | PASS |
| DuckLake + PostgreSQL | DuckDB | schema | PASS |
| DuckLake + PostgreSQL | DuckDB | aggregate over S3 | PASS |
| DuckLake + PostgreSQL | Trino | topology (1+2) | PASS |
| DuckLake + PostgreSQL | Trino | distributed aggregate | XFAIL |
| DuckLake + PostgreSQL | Trino | row count 1M | PASS |
| DuckLake + PostgreSQL | Spark | support | N/A |

## Distributed Trino Assessment

- `Iceberg + Nessie`: distributed mode verified.
- `Delta + HMS`: distributed mode verified.
- `DuckLake via Trino DuckDB connector`: row-count reads from S3 parquet work, but distributed aggregate still runs on a single worker in this setup.

## Spark + DuckLake Extension Option

Checked extension: [`motherduckdb/ducklake-spark`](https://github.com/motherduckdb/ducklake-spark), jar `ducklake-spark_2.12-0.1.0-SNAPSHOT.jar`.

Observed result on this PoC stack (`2026-03-29`):

- connector initializes in Spark,
- append attempt to `ducklake.bench.orders` fails before write,
- runtime error: `Only DuckLake versions 0.1, 0.2, 0.3-dev1 and 0.3 are supported`.

Implication for this PoC:

- DuckLake + Spark stays `N/A` in the verification matrix,
- current blocker is connector/catalog-version compatibility in this environment, not missing infrastructure.

## Documentation

- [Verification Methodology](docs/verification.md)
- [Comparison](docs/comparison.md)
- [Recommendation](docs/recommendation.md)
- [Iceberg stack](docs/iceberg.md)
- [Delta stack](docs/delta.md)
- [DuckLake stack](docs/ducklake.md)
- [DuckDB/Trino limitations](docs/duckdb.md)
- [Latest full summary](docs/verification_summary.md)
