"""Cloud deployment must never silently fall back to memory, SQLite or demo AI."""

import unittest

from app.cloud import validate_cloud_environment


def configured():
    return {
        "BACKEND_SHARED_SECRET": "fictional-shared-secret-" + "x" * 32,
        "AI_SERVICE_TOKEN": "fictional-ai-token",
        "SUPABASE_DB_URL": "postgresql://hackrift_api:fictional-password@"
        "db.example.invalid:5432/postgres?sslmode=require",
        "DEMO_MODE": "0",
        "ALLOW_NO_PROXY_SECRET": "0",
        "SURVEY_DB": "",
    }


class CloudConfigTests(unittest.TestCase):
    def test_restricted_tls_database_configuration_is_accepted(self):
        values = configured()
        before = dict(values)
        validate_cloud_environment(values)
        self.assertEqual(values, before)

    def test_missing_secrets_cannot_fall_back_to_local_behavior(self):
        for key in ("BACKEND_SHARED_SECRET", "AI_SERVICE_TOKEN", "SUPABASE_DB_URL"):
            with (
                self.subTest(key=key),
                self.assertRaisesRegex(RuntimeError, "cloud_required_secret_missing"),
            ):
                values = configured()
                values[key] = ""
                validate_cloud_environment(values)

    def test_demo_no_auth_and_sqlite_are_rejected(self):
        for key, value in (
            ("DEMO_MODE", "1"),
            ("ALLOW_NO_PROXY_SECRET", "1"),
            ("SURVEY_DB", "data/sessions.db"),
        ):
            with (
                self.subTest(key=key),
                self.assertRaisesRegex(
                    RuntimeError,
                    "cloud_requires_real_ai_authenticated_persistent_storage",
                ),
            ):
                validate_cloud_environment({**configured(), key: value})

    def test_database_configuration_errors_do_not_expose_credentials(self):
        for uri in (
            "postgresql://hackrift_api:private-password@db.invalid/postgres",
            "postgresql://hackrift_api:private-password@db.invalid/postgres?sslmode=disable",
            "postgresql://hackrift_api:private-password@[bad/postgres?sslmode=require",
            "postgresql://hackrift_api:private-password@db.invalid/postgres?sslmode=require#private",
        ):
            with self.subTest(uri_kind=uri.split(":", 1)[0]):
                with self.assertRaises(RuntimeError) as caught:
                    validate_cloud_environment({**configured(), "SUPABASE_DB_URL": uri})
                self.assertEqual(
                    str(caught.exception), "cloud_database_uri_requires_tls"
                )
                self.assertNotIn("private-password", str(caught.exception))

    def test_database_owner_credentials_cannot_be_used_by_the_application(self):
        for user in ("postgres", "postgres.fictionalproject"):
            with (
                self.subTest(user=user),
                self.assertRaisesRegex(
                    RuntimeError, "cloud_requires_restricted_database_login"
                ),
            ):
                uri = configured()["SUPABASE_DB_URL"].replace(
                    "hackrift_api:", user + ":"
                )
                validate_cloud_environment({**configured(), "SUPABASE_DB_URL": uri})

    def test_short_proxy_secret_is_rejected(self):
        with self.assertRaisesRegex(RuntimeError, "cloud_proxy_secret_too_short"):
            validate_cloud_environment(
                {**configured(), "BACKEND_SHARED_SECRET": "short"}
            )
