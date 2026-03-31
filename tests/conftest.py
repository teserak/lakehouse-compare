from __future__ import annotations

import os
from pathlib import Path

import pytest

from scripts.common.trino_rest import TrinoRestClient, wait_for_trino


@pytest.fixture(scope="session")
def trino_client() -> TrinoRestClient:
    client = TrinoRestClient(
        host=os.environ["TRINO_HOST"],
        port=int(os.environ["TRINO_PORT"]),
        user=os.environ.get("TRINO_USER", "test"),
        catalog=os.environ.get("TRINO_CATALOG"),
        schema=os.environ.get("TRINO_SCHEMA"),
    )
    wait_for_trino(client)
    return client


@pytest.fixture(scope="session")
def report_dir() -> Path:
    path = Path(os.environ.get("REPORT_DIR", "/workspace/reports"))
    path.mkdir(parents=True, exist_ok=True)
    return path


@pytest.fixture(scope="session")
def stack_name() -> str:
    return os.environ.get("STACK_NAME", "unknown")
