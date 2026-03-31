from __future__ import annotations

import json
import time
from dataclasses import dataclass
from typing import Any

import requests


@dataclass
class TrinoResult:
    query_id: str
    columns: list[str]
    rows: list[list[Any]]
    stats: dict[str, Any]


class TrinoRestClient:
    def __init__(self, host: str, port: int, user: str, catalog: str | None = None, schema: str | None = None) -> None:
        self.base_url = f"http://{host}:{port}"
        self.headers = {
            "X-Trino-User": user,
        }
        if catalog:
            self.headers["X-Trino-Catalog"] = catalog
        if schema:
            self.headers["X-Trino-Schema"] = schema

    def execute(self, sql: str, *, timeout: float = 300.0) -> TrinoResult:
        response = requests.post(
            f"{self.base_url}/v1/statement",
            data=sql.encode("utf-8"),
            headers=self.headers,
            timeout=30,
        )
        response.raise_for_status()
        payload = response.json()
        query_id = payload["id"]
        rows: list[list[Any]] = payload.get("data", [])
        columns = [c["name"] for c in payload.get("columns", [])] if payload.get("columns") else []
        stats = payload.get("stats", {})
        next_uri = payload.get("nextUri")
        deadline = time.time() + timeout

        while next_uri:
            if time.time() > deadline:
                raise TimeoutError(f"Timed out waiting for Trino query {query_id}")
            page = requests.get(next_uri, timeout=30)
            page.raise_for_status()
            payload = page.json()
            rows.extend(payload.get("data", []))
            if payload.get("columns") and not columns:
                columns = [c["name"] for c in payload["columns"]]
            if payload.get("error"):
                raise RuntimeError(json.dumps(payload["error"], indent=2))
            stats = payload.get("stats", stats)
            next_uri = payload.get("nextUri")

        return TrinoResult(query_id=query_id, columns=columns, rows=rows, stats=stats)


def wait_for_trino(client: TrinoRestClient, *, attempts: int = 60, sleep_seconds: float = 2.0) -> None:
    last_error: Exception | None = None
    for _ in range(attempts):
        try:
            result = client.execute("SELECT 1")
            if result.rows == [[1]]:
                return
        except Exception as exc:  # pragma: no cover - startup path
            last_error = exc
        time.sleep(sleep_seconds)
    raise RuntimeError(f"Trino did not become ready: {last_error}")
