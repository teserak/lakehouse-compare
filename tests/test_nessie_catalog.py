"""Nessie catalog smoke tests for the Iceberg stack."""
from __future__ import annotations

import os
from typing import Any

import requests

from scripts.common.reporting import write_scenario_report


def _extract_reference_names(payload: Any) -> set[str]:
    names: set[str] = set()
    if isinstance(payload, list):
        for item in payload:
            if isinstance(item, dict) and item.get("name"):
                names.add(str(item["name"]))
        return names
    if not isinstance(payload, dict):
        return names
    refs = payload.get("references")
    if isinstance(refs, list):
        for item in refs:
            if isinstance(item, dict) and item.get("name"):
                names.add(str(item["name"]))
    if payload.get("name"):
        names.add(str(payload["name"]))
    return names


def test_nessie_catalog_smoke():
    """Validate that Nessie is reachable and exposes the main reference."""
    nessie_uri = os.environ.get("NESSIE_URI", "http://nessie:19120/api/v2").rstrip("/")

    config_response = requests.get(f"{nessie_uri}/config", timeout=20)
    config_response.raise_for_status()
    trees_response = requests.get(f"{nessie_uri}/trees", timeout=20)
    trees_response.raise_for_status()

    ref_names = _extract_reference_names(trees_response.json())
    assert "main" in ref_names, f"Expected Nessie ref 'main' in {sorted(ref_names)}"

    write_scenario_report(
        "nessie_catalog_smoke",
        engine="catalog",
        scenario="nessie_api_available_and_main_ref_exists",
        result="pass",
        evidence={
            "nessie_uri": nessie_uri,
            "references": sorted(ref_names),
        },
    )
