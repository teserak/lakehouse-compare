.PHONY: help \
	start-all stop-all down-all seed-all test-all clean-all reset-all verify-all \
	start-duckdb stop-duckdb down-duckdb seed-duckdb test-duckdb verify-ducklake \
	start-iceberg stop-iceberg down-iceberg seed-iceberg test-iceberg verify-iceberg verify-iceberg-spark \
	start-delta stop-delta down-delta seed-delta test-delta verify-delta verify-delta-spark \
	summary summary-iceberg summary-delta summary-ducklake

COMPOSE_DUCKDB=docker compose -p lake-duckdb -f docker-compose.duckdb.yml
COMPOSE_ICEBERG=docker compose -p lake-iceberg -f docker-compose.iceberg.yml
COMPOSE_DELTA=docker compose -p lake-delta -f docker-compose.delta.yml

ICEBERG_SPARK_PACKAGES=org.apache.iceberg:iceberg-spark-runtime-3.5_2.12:1.10.1,org.projectnessie.nessie-integrations:nessie-spark-extensions-3.5_2.12:0.104.5,org.apache.hadoop:hadoop-aws:3.3.4,com.amazonaws:aws-java-sdk-bundle:1.12.262,org.apache.iceberg:iceberg-aws-bundle:1.10.1
DELTA_SPARK_PACKAGES=io.delta:delta-spark_2.12:3.3.2,org.apache.hadoop:hadoop-aws:3.3.4,com.amazonaws:aws-java-sdk-bundle:1.12.262

help:
	@echo "Targets:"
	@echo "  verify-all | verify-iceberg | verify-delta | verify-ducklake"
	@echo "  start-all | seed-all | test-all | stop-all | down-all | reset-all | clean-all"
	@echo "  start-duckdb  | seed-duckdb  | test-duckdb  | stop-duckdb  | down-duckdb  | logs-duckdb"
	@echo "  start-iceberg | seed-iceberg | test-iceberg | stop-iceberg | down-iceberg | logs-iceberg"
	@echo "  start-delta   | seed-delta   | test-delta   | stop-delta   | down-delta   | logs-delta"
	@echo "  verify-iceberg-spark | verify-delta-spark | summary | summary-<stack>"

# Aggregate targets
start-all: start-duckdb start-iceberg start-delta

seed-all: seed-duckdb seed-iceberg seed-delta

test-all: test-duckdb test-iceberg test-delta

stop-all: stop-duckdb stop-iceberg stop-delta

down-all: down-duckdb down-iceberg down-delta

verify-all: verify-iceberg verify-delta verify-ducklake summary

reset-all: down-all clean-all

clean-all:
	rm -rf reports docs/verification_summary.md docs/verification_summary_*.md
	-docker rmi lake-duckdb-runner lake-iceberg-runner lake-delta-runner 2>/dev/null || true

# DuckDB / DuckLake stack
start-duckdb:
	$(COMPOSE_DUCKDB) up -d --build

seed-duckdb:
	$(COMPOSE_DUCKDB) run --rm runner python scripts/seed_ducklake.py

test-duckdb:
	rm -rf reports/duckdb
	mkdir -p reports/duckdb
	$(COMPOSE_DUCKDB) run --rm -e REPORT_DIR=/workspace/reports/duckdb \
		runner pytest -v tests/test_duckdb_distributed.py tests/test_ducklake_direct.py

verify-ducklake: down-duckdb start-duckdb seed-duckdb test-duckdb summary-ducklake

stop-duckdb:
	$(COMPOSE_DUCKDB) stop

down-duckdb:
	$(COMPOSE_DUCKDB) down -v --remove-orphans

logs-duckdb:
	$(COMPOSE_DUCKDB) logs --tail=100

# Iceberg + Nessie stack
start-iceberg:
	$(COMPOSE_ICEBERG) up -d --build

seed-iceberg:
	$(COMPOSE_ICEBERG) exec -T spark /opt/spark/bin/spark-submit \
		--conf spark.jars.ivy=/tmp/.ivy2 \
		--packages $(ICEBERG_SPARK_PACKAGES) \
		/workspace/scripts/seed_iceberg.py

test-iceberg:
	rm -rf reports/iceberg
	mkdir -p reports/iceberg
	$(COMPOSE_ICEBERG) run --rm -e REPORT_DIR=/workspace/reports/iceberg \
		runner pytest -v tests/test_iceberg_distributed.py tests/test_nessie_catalog.py tests/test_duckdb_reads_iceberg.py
	$(MAKE) verify-iceberg-spark

verify-iceberg-spark:
	mkdir -p reports/iceberg
	$(COMPOSE_ICEBERG) exec -T -e REPORT_DIR=/workspace/reports/iceberg spark /opt/spark/bin/spark-submit \
		--conf spark.jars.ivy=/tmp/.ivy2 \
		--packages $(ICEBERG_SPARK_PACKAGES) \
		/workspace/scripts/verify_iceberg.py

verify-iceberg: down-iceberg start-iceberg seed-iceberg test-iceberg summary-iceberg

stop-iceberg:
	$(COMPOSE_ICEBERG) stop

down-iceberg:
	$(COMPOSE_ICEBERG) down -v --remove-orphans

logs-iceberg:
	$(COMPOSE_ICEBERG) logs --tail=100

# Delta Lake stack
start-delta:
	$(COMPOSE_DELTA) up -d --build

seed-delta:
	$(COMPOSE_DELTA) exec -T spark /opt/spark/bin/spark-submit \
		--conf spark.jars.ivy=/tmp/.ivy2 \
		--packages $(DELTA_SPARK_PACKAGES) \
		/workspace/scripts/seed_delta.py

test-delta:
	rm -rf reports/delta
	mkdir -p reports/delta
	$(COMPOSE_DELTA) run --rm -e REPORT_DIR=/workspace/reports/delta \
		runner pytest -v tests/test_delta_distributed.py tests/test_duckdb_reads_delta.py
	$(MAKE) verify-delta-spark

verify-delta-spark:
	mkdir -p reports/delta
	$(COMPOSE_DELTA) exec -T -e REPORT_DIR=/workspace/reports/delta spark /opt/spark/bin/spark-submit \
		--conf spark.jars.ivy=/tmp/.ivy2 \
		--packages $(DELTA_SPARK_PACKAGES) \
		/workspace/scripts/verify_delta.py

verify-delta: down-delta start-delta seed-delta test-delta summary-delta

stop-delta:
	$(COMPOSE_DELTA) stop

down-delta:
	$(COMPOSE_DELTA) down -v --remove-orphans

logs-delta:
	$(COMPOSE_DELTA) logs --tail=100

# Report aggregation
summary:
	python3 scripts/aggregate_reports.py \
		--reports-dir reports \
		--output-json reports/verification_summary.json \
		--output-md docs/verification_summary.md

summary-iceberg:
	python3 scripts/aggregate_reports.py \
		--reports-dir reports \
		--stack iceberg \
		--output-json reports/iceberg/verification_summary.json \
		--output-md docs/verification_summary_iceberg.md

summary-delta:
	python3 scripts/aggregate_reports.py \
		--reports-dir reports \
		--stack delta \
		--output-json reports/delta/verification_summary.json \
		--output-md docs/verification_summary_delta.md

summary-ducklake:
	python3 scripts/aggregate_reports.py \
		--reports-dir reports \
		--stack duckdb \
		--output-json reports/duckdb/verification_summary.json \
		--output-md docs/verification_summary_ducklake.md
