from __future__ import annotations

import argparse
import json
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

STACK_TO_LAKEHOUSE = {
    "iceberg": "iceberg",
    "delta": "delta",
    "duckdb": "ducklake",
}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Aggregate verification reports into JSON and Markdown summaries.")
    parser.add_argument("--reports-dir", default="reports")
    parser.add_argument("--output-json", required=True)
    parser.add_argument("--output-md", required=True)
    parser.add_argument("--stack", help="Optional stack filter: iceberg, delta, duckdb")
    return parser.parse_args()


def _is_summary_file(path: Path) -> bool:
    return path.name.startswith("verification_summary")


def _load_json(path: Path) -> dict[str, Any] | None:
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return None
    if not isinstance(payload, dict):
        return None
    return payload


def _normalize_record(payload: dict[str, Any], *, stack: str, file_name: str) -> dict[str, Any] | None:
    scenario = payload.get("scenario")
    engine = payload.get("engine")
    result = payload.get("result")
    if not isinstance(scenario, str) or not isinstance(engine, str) or not isinstance(result, str):
        return None
    lakehouse = payload.get("lakehouse")
    if not isinstance(lakehouse, str) or not lakehouse:
        lakehouse = STACK_TO_LAKEHOUSE.get(stack, stack)

    evidence = {
        "query_id": payload.get("query_id"),
        "row_count": payload.get("row_count"),
        "worker_nodes_used": payload.get("worker_nodes_used"),
        "root_cause": payload.get("root_cause"),
        "error": payload.get("error"),
        "metadata_file": payload.get("metadata_file"),
        "table_path": payload.get("table_path"),
        "references": payload.get("references"),
    }
    return {
        "stack": stack,
        "lakehouse": lakehouse,
        "engine": engine,
        "scenario": scenario,
        "result": result,
        "source_file": file_name,
        "evidence": {k: v for k, v in evidence.items() if v is not None},
    }


def _add_static_not_applicable(records: list[dict[str, Any]], stack_filter: str | None) -> None:
    if stack_filter not in (None, "duckdb"):
        return
    records.append(
        {
            "stack": "duckdb",
            "lakehouse": "ducklake",
            "engine": "spark",
            "scenario": "spark_support_for_ducklake",
            "result": "not_applicable",
            "source_file": "synthetic",
            "evidence": {
                "root_cause": "DuckLake has no Spark connector in this project scope.",
            },
        }
    )


def _evidence_to_text(evidence: dict[str, Any]) -> str:
    for key in ("root_cause", "row_count", "worker_nodes_used", "query_id", "error", "metadata_file", "table_path"):
        if key in evidence:
            value = evidence[key]
            if isinstance(value, list):
                return f"{key}={','.join(map(str, value))}"
            return f"{key}={value}"
    return "-"


def _write_markdown(path: Path, records: list[dict[str, Any]], counts: Counter[str]) -> None:
    lines: list[str] = []
    lines.append("# Verification Summary")
    lines.append("")
    lines.append(f"Generated at: {datetime.now(timezone.utc).isoformat()}")
    lines.append("")
    lines.append("## Result Counts")
    lines.append("")
    lines.append(f"- pass: {counts.get('pass', 0)}")
    lines.append(f"- xfail: {counts.get('xfail', 0)}")
    lines.append(f"- fail: {counts.get('fail', 0)}")
    lines.append(f"- not_applicable: {counts.get('not_applicable', 0)}")
    lines.append("")
    lines.append("## Test Matrix")
    lines.append("")
    lines.append("| Lakehouse | Engine | Scenario | Result | Evidence |")
    lines.append("|---|---|---|---|---|")
    for record in sorted(records, key=lambda r: (r["lakehouse"], r["engine"], r["scenario"])):
        lines.append(
            f"| {record['lakehouse']} | {record['engine']} | {record['scenario']} | {record['result']} | {_evidence_to_text(record['evidence'])} |"
        )
    lines.append("")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    args = parse_args()
    reports_dir = Path(args.reports_dir)
    stacks = [args.stack] if args.stack else sorted(STACK_TO_LAKEHOUSE)

    records: list[dict[str, Any]] = []
    for stack in stacks:
        stack_dir = reports_dir / stack
        if not stack_dir.exists():
            continue
        for path in sorted(stack_dir.glob("*.json")):
            if _is_summary_file(path):
                continue
            payload = _load_json(path)
            if payload is None:
                continue
            record = _normalize_record(payload, stack=stack, file_name=path.name)
            if record:
                records.append(record)

    _add_static_not_applicable(records, args.stack)
    counts = Counter(record["result"] for record in records)

    output = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "scope": args.stack or "all",
        "result_counts": dict(counts),
        "records": records,
    }

    output_json = Path(args.output_json)
    output_json.parent.mkdir(parents=True, exist_ok=True)
    output_json.write_text(json.dumps(output, indent=2, sort_keys=True), encoding="utf-8")
    _write_markdown(Path(args.output_md), records, counts)

    print(f"Wrote JSON summary to {output_json}")
    print(f"Wrote Markdown summary to {args.output_md}")


if __name__ == "__main__":
    main()
