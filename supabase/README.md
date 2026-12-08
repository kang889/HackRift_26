# R5-04 interview storage

FastAPI connects directly to Supabase PostgreSQL using psycopg. Apply the migration in `supabase/migrations` to the intended development project using its migration credentials. It creates a private `hackrift` schema and the `hackrift_backend` group role. Configure a separate server-only login with membership in that role, without ownership, superuser privileges or BYPASSRLS. For example, as the administrator in psql:

```sql
CREATE ROLE hackrift_api LOGIN INHERIT;
GRANT hackrift_backend TO hackrift_api;
\password hackrift_api
```

Set `SUPABASE_DB_URL` in the FastAPI environment to that login's PostgreSQL DSN with TLS. Use the project's database host or pooler connection details. Keep the schema private and retain the existing backend proxy, session and admin authentication. Without the DSN, the existing SQLite and in-memory options remain available. Existing local SQLite records stay local.

## Records and API

- `sessions.state` retains the session language and revision, pending and partial interpretations, progress, helper observations, and request replay data. `answers.record` stores each decided question's source, confirmation revision, field values, uncertainty and independent paramedic review. The session row lock serializes updates across API processes. Saving the answer, progress and replay result uses one transaction.
- For a patient reporting through a helper, submit the usual multipart `POST /sessions/{id}/answers` with `entered_by=helper` and `relationship=caregiver` (or the actual relationship). These fields can be omitted on subsequent clarification turns. Patient-operated clients can use the existing request. Both routes require the normal session token and proxy authentication.
- For an independent helper account, use `POST /sessions/{id}/questions/{question_id}/accounts` in an active session. Send the helper's own words and language, relationship, source kind, request ID and whether the contributor identifies a disagreement. Example fictional payload:

```json
{
  "request_id": "helper-observation-1",
  "relationship": "caregiver",
  "source_kind": "observation",
  "source_language": "id",
  "native_text": "Saya melihat dia minum satu tablet pagi ini.",
  "disputed": true
}
```

The account is available under `helper_accounts[question_id]` on session recovery and the authorized admin response. It does not advance the interview, replace the patient's decision, or assert clinical verification. Retry with the same request ID and payload to retrieve the original result. Changes to the patient-facing controls and the handover display belong to the subsequent UI work.

## Database tests

Run against a disposable migrated PostgreSQL database containing fictional records. Set `R5_TEST_DB_URL` to the restricted backend login. For the row-level security test, set `R5_TEST_CLIENT_DB_URL` to a second, non-owner login without backend-role membership or BYPASSRLS. In the disposable database only, grant that second login schema usage and SELECT/INSERT on both tables to exercise the row policies even with direct table privileges.

From `backend`, run `uv run python -m unittest discover -s tests -p test_r5_postgres.py -v`. The test creates fictional sessions and exercises restart, revision checks, concurrent confirmation, rollback, reporter attribution, independent clinical verification, and access control. Speech inference is stubbed so results measure storage behavior.
