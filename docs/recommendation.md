# Recommendation

For a stack that must support `Trino (distributed) + Spark + DuckDB`, the most practical Hive replacement path in this repository is:

- `Iceberg + Nessie + object storage`

## Why

- Iceberg with Nessie passed distributed Trino verification and Spark read-back verification.
- It is the only option in this harness that both:
  - removes Hive from the Iceberg metadata path, and
  - preserves multi-engine behavior for Trino and Spark.

## Delta Positioning

- Delta performed strongly for Trino distributed queries and Spark read-back.
- In this harness it is still configured with Hive Metastore.
- Therefore, Delta here validates engine compatibility, not a clean Hive-replacement architecture.

## DuckLake Positioning

- DuckLake with PostgreSQL metadata is strong for DuckDB-native workflows.
- Trino can read DuckLake-seeded S3 parquet data for row-count validation.
- It is still not a distributed Trino solution in this setup because the aggregate path uses only one worker.
- Spark is marked not applicable for DuckLake in current scope.

## Production Direction

If you are migrating off Hive and need the same 3-engine shape:

1. Use `Iceberg` tables.
2. Use `Nessie` (or another supported Iceberg catalog) for metadata.
3. Keep object storage as the data plane.
4. Keep Spark for heavy writes and maintenance.
5. Use Trino for distributed SQL reads.
6. Use DuckDB for local and embedded analytics, with explicit validation where extension support is evolving.

## Evidence

- Full matrix: `docs/verification_summary.md`
- Per stack summaries:
  - `docs/verification_summary_iceberg.md`
  - `docs/verification_summary_delta.md`
  - `docs/verification_summary_ducklake.md`
