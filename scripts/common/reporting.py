from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def write_report(name: str, payload: dict[str, Any]) -> None:
    report_dir = Path(os.environ.get("REPORT_DIR", "/workspace/reports"))
    report_dir.mkdir(parents=True, exist_ok=True)
    (report_dir / f"{name}.json").write_text(json.dumps(payload, indent=2, sort_keys=True), encoding="utf-8")


def _infer_lakehouse() -> str:
    stack_name = os.environ.get("STACK_NAME", "").strip().lower()
    if stack_name == "duckdb":
        return "ducklake"
    if stack_name in {"iceberg", "delta"}:
        return stack_name
    return stack_name or "unknown"


def write_scenario_report(
    name: str,
    *,
    engine: str,
    scenario: str,
    result: str,
    evidence: dict[str, Any] | None = None,
    lakehouse: str | None = None,
) -> None:
    payload: dict[str, Any] = {
        "lakehouse": lakehouse or _infer_lakehouse(),
        "engine": engine,
        "scenario": scenario,
        "result": result,
        "generated_at": datetime.now(timezone.utc).isoformat(),
    }
    if evidence:
        payload.update(evidence)
    write_report(name, payload)
