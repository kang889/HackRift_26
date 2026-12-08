"""Fail closed before starting the separately hosted real-AI application API."""

import os
from collections.abc import Mapping
from urllib.parse import parse_qs, unquote, urlsplit


def validate_cloud_environment(env: Mapping[str, str] | None = None) -> None:
    values = os.environ if env is None else env
    if any(
        not values.get(key, "").strip()
        for key in ("BACKEND_SHARED_SECRET", "AI_SERVICE_TOKEN", "SUPABASE_DB_URL")
    ):
        raise RuntimeError("cloud_required_secret_missing")
    if len(values["BACKEND_SHARED_SECRET"].strip()) < 32:
        raise RuntimeError("cloud_proxy_secret_too_short")
    if (
        values.get("DEMO_MODE") != "0"
        or values.get("ALLOW_NO_PROXY_SECRET") != "0"
        or values.get("SURVEY_DB")
    ):
        raise RuntimeError("cloud_requires_real_ai_authenticated_persistent_storage")
    try:
        database = urlsplit(values["SUPABASE_DB_URL"])
        encrypted = parse_qs(database.query).get("sslmode", [])
        user = unquote(database.username or "")
        if (
            database.scheme not in {"postgres", "postgresql"}
            or not database.hostname
            or not database.password
            or database.path in {"", "/"}
            or database.fragment
            or encrypted not in [["require"], ["verify-ca"], ["verify-full"]]
        ):
            raise ValueError
        if not user or user == "postgres" or user.startswith("postgres."):
            raise RuntimeError("cloud_requires_restricted_database_login")
    except ValueError:
        # Do not include a DSN, parsed URL or underlying parser exception.
        raise RuntimeError("cloud_database_uri_requires_tls") from None
