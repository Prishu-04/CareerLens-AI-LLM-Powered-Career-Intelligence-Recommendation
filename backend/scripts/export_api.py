"""Reproducible local API contract. No database or credentials required."""

import json
from pathlib import Path

from careerlens.composition import build_app
from careerlens.config import Settings

if __name__ == "__main__":
    schema = build_app(Settings(_env_file=None,app_env="development",cookie_secure=False)).openapi()
    target = Path(__file__).resolve().parents[2] / "docs/openapi-v1.json"
    target.write_text(
        json.dumps(schema, indent=2, sort_keys=True) + "\n", encoding="utf8", newline="\n"
    )
    print(len(schema["paths"]), "paths exported")
