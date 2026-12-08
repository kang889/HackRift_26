"""Regenerate integration/r2/openapi.json from the implemented service.

Run from backend/:  uv run python -m app.service.export_openapi
A contract test fails if the committed file drifts from the implementation.
"""

from pathlib import Path

from app.service.api import ServiceSettings, create_app, openapi_json

TARGET = Path(__file__).resolve().parents[2] / "integration" / "r2" / "openapi.json"


def main():
    """Input: none | Action: build spec without backends | Output: file written."""
    app = create_app(None, ServiceSettings(auth_token="unused-for-export"))
    TARGET.parent.mkdir(parents=True, exist_ok=True)
    TARGET.write_text(openapi_json(app), encoding="utf-8", newline="\n")
    print(f"Wrote {TARGET}")


if __name__ == "__main__":
    main()
