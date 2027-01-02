"""Export OpenAPI 3.0 spec and Postman Collection v2.1 JSON (Sprint 6 — Day 40)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from src.api.main import app

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_OPENAPI_PATH = PROJECT_ROOT / "docs" / "openapi.json"
DEFAULT_POSTMAN_PATH = PROJECT_ROOT / "docs" / "postman_collection.json"


def export_openapi_and_postman(
    openapi_path: Path = DEFAULT_OPENAPI_PATH,
    postman_path: Path = DEFAULT_POSTMAN_PATH,
    base_url: str = "http://localhost:8000",
) -> tuple[Path, Path]:
    """Export ``docs/openapi.json`` and ``docs/postman_collection.json``."""
    spec = app.openapi()
    openapi_path.parent.mkdir(parents=True, exist_ok=True)
    openapi_path.write_text(json.dumps(spec, indent=2), encoding="utf-8")

    items: list[dict[str, Any]] = []
    for path, methods in spec.get("paths", {}).items():
        for method, meta in methods.items():
            raw_url = f"{base_url}{path}".replace("{ticker}", "TCS").replace("{sector}", "Information Technology").replace("{group_name}", "IT Services")
            items.append(
                {
                    "name": meta.get("summary") or f"{method.upper()} {path}",
                    "request": {
                        "method": method.upper(),
                        "header": [],
                        "url": {
                            "raw": raw_url,
                            "host": [base_url],
                            "path": [seg for seg in path.strip("/").split("/")],
                        },
                    },
                }
            )

    postman = {
        "info": {
            "name": spec.get("info", {}).get("title", "Nifty 100 Financial Intelligence API"),
            "schema": "https://schema.getpostman.com/json/collection/v2.1.0/collection.json",
            "version": spec.get("info", {}).get("version", "1.0.0"),
        },
        "item": items,
    }
    postman_path.parent.mkdir(parents=True, exist_ok=True)
    postman_path.write_text(json.dumps(postman, indent=2), encoding="utf-8")
    return openapi_path, postman_path


if __name__ == "__main__":
    o, p = export_openapi_and_postman()
    print(f"Exported {o} and {p}")
