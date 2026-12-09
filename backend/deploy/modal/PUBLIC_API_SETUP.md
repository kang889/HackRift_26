# Hosted questionnaire/session API

Deployed on **9 December 2026** to
`https://kang889--voice-survey-api.us-east.modal.run`. Later that day it moved to
app `voice-survey-api-sg` at `https://kang889--voice-survey-api-sg.ap-south.modal.run`
(region `ap-southeast`, routing `ap-south`) to sit beside the Singapore database.
The evidence below was recorded against the original us-east app.
The existing `voice-ai-service` hosts inference. This separate CPU-only app hosts
`app.main`: questionnaire state, patient confirmation, authentication, persistence
and the public routes used by the Next.js proxy. No model weights are mounted or
downloaded here. Real voice requests still use the existing Modal/Azure services.

## Prerequisites

1. Create a Supabase project. Apply the existing migration and configure a
   restricted backend login as described in [the database setup](../../../supabase/README.md).
   Keep clinical-language review flags unchanged and use fictional data.
2. Configure a Modal secret **`voice-survey-api-config`**, environment **`main`**:
   - `SUPABASE_DB_URL`: the restricted login's PostgreSQL URI, including
     `sslmode=require` or certificate-verifying TLS settings. For a shared pooler,
     the username is `hackrift_api.<project-ref>` rather than `postgres.<project-ref>`.
   - `BACKEND_SHARED_SECRET`: a randomly generated secret of at least 32 characters.
     Vercel will need this exact value too. Never put it in a `NEXT_PUBLIC_*` variable.
3. Reuse the existing **`voice-ai-service-auth`** Modal secret. It already supplies
   `AI_SERVICE_TOKEN`. Azure secrets remain attached to the existing AI service.

Temporary administrator access for initial migration/role creation can be supplied
in the ignored `backend/.env.local` as `SUPABASE_ADMIN_DB_URL`. A separate
`SUPABASE_ADMIN_DB_PASSWORD` value can supply the password without URI encoding.
Administrator credentials must never be
attached to the deployed app or sent to Vercel. Do not paste connection strings,
passwords or tokens into chat or Git. The cloud startup check rejects the default
`postgres` database login, missing secrets, unencrypted URIs, demo/no-auth settings
and SQLite configuration. Role permissions still require a database-level check.

The Supabase **Connect → Connection string → Method** selector provides the
connection modes. Session pooler supports IPv4 for initial setup. A transaction
pooler is suitable for the serverless API; its port is 6543 and prepared statements
are already disabled by `PostgresStore`. Copy the actual host from the dashboard.
Reserved characters in passwords must be percent-encoded in a URI.

## Build and deploy

The Python 3.13 CPU image uses a hash-pinned export of the existing `uv.lock`, with
development dependencies and the Modal CLI dependency tree pruned. Refresh it
from `backend/` only when the project lock changes:

```powershell
uv export --frozen --no-dev --no-emit-project --prune modal --format requirements-txt --output-file deploy/modal/requirements-api.lock
uv run modal deploy deploy/modal/public_api.py -e main
```

Resources: 0.5 CPU, 512 MiB RAM, minimum 0 / maximum 1 containers, eight concurrent
inputs, 60-second scaledown window, 200-second function timeout. Supabase keeps
sessions across container restarts. Only `app` source and the active survey JSON
are uploaded, with server credentials injected as Modal secrets. No admin route
token is configured by default, so admin operations remain unavailable.

## Verification before wiring Vercel

Use the actual URL printed by Modal; do not substitute the internal AI-service
URL for this public application API.

- `GET /health` returns HTTP 200; this alone does not verify the database or AI.
- `POST /sessions` without the shared proxy secret returns HTTP 401.
- With the correct proxy secret, create a fictional session, read it using its
  session token, stop it and verify persistence across a container restart.
- Exercise one bounded fictional audio turn through the existing AI service.
  Keep interpretations provisional and verify the explicit confirmation step.
- Recheck idle scaling and test through Vercel with the development laptop off.

## Hosted setup evidence

The existing migration was applied once to the new hosted Supabase project.
It was executed directly from the checked-in SQL inside a transaction; Supabase
CLI migration history was not changed. Before adopting `supabase db push` for
this project, reconcile migration `20261208000100` as already applied rather
than executing its CREATE statements again.
The `hackrift_api` login inherits `hackrift_backend`, has no superuser,
database-creation, role-creation or RLS-bypass privileges, and owns neither table.
Both tables have RLS enabled. The administrator credentials were not uploaded.

Three existing PostgreSQL integration tests passed against the hosted database:
reconnect/correction/idempotent confirmation, transaction rollback, and session
and admin authorization. The fourth test requires a second test login and was
skipped; an equivalent hosted RLS probe instead used temporary grants in a rolled
back transaction. The untrusted `anon` role saw zero of four fictional sessions
and four fictional answer rows and was blocked from inserting a session. No
temporary grants were committed. Fictional integration-test records remain in
the protected development database.

The API image built successfully from the hash-pinned lock. Its health endpoint,
proxy/session authentication, Supabase session creation, actual SpeechBrain
Mandarin detection, existing Whisper/Azure/Qwen answer processing, and Mandarin
question/confirmation MP3 synthesis were exercised through the hosted URL.
The AI interpretation stayed provisional at progress 0/5. This single reused
synthetic clip verifies deployment integration, not general medical accuracy.
After the API scaled to zero, a fresh container recovered the same confirmed
language, unchanged provisional answer and progress from Supabase. The test
session was then stopped. GPU worker statistics reported zero runners. All 15
deployment checks passed. The local regression run passed 188 backend tests
with four database tests skipped in that run; the hosted database checks above
were executed separately with private configuration.

Single observed request times: initial cold health 7.856 s, Mandarin answer
28.532 s, and session recovery after scale-to-zero 9.493 s. These include network
and database work and are not isolated model timings. No latency-target pass or
regional-placement optimisation is claimed by this deployment check.

Sanitized local evidence is in `.cache/deployment/database-setup.json`,
`database-tests.json`, `database-rls.json` and `public-api-verification.json`.
Local ignored credential handoff files:

- `.cache/deployment/voice-survey-api.env.local`: restricted database URI and
  backend proxy secret; used for Modal only.
- `.cache/deployment/vercel.env.local`: API URL, matching backend proxy secret,
  and public mode flags. Contains no database or AI-service credentials.

The frontend is deployed at `https://hack-rift-26.vercel.app/`. A single existing
fictional Mandarin WAV was submitted through its public proxy on 9 December 2026.
The page and recording worklet returned HTTP 200; real-AI mode was visible and
the developer debug control was hidden. Hosted session creation, SpeechBrain
detection, language confirmation, native question MP3, real transcription and
translation, provisional interpretation, native confirmation MP3 and draft
reconnect all passed. Progress stayed 0/5; no test interpretation was confirmed.
The fictional session was stopped. This uses no backend/database credentials in
the client. Sanitized evidence: `.cache/deployment/vercel-verification.json`.
All 13 scripted checks passed. Single observed request times were 5.724 s for
language detection, 19.487 s for the answer, 6.474 s for question audio and
5.843 s for confirmation audio. These are end-to-end observations, not isolated
model timings or a performance-target pass.
After the idle window, GPU worker statistics confirmed zero runners and zero
running inputs. No GPU was left running by the Vercel test.

This verifies the public HTTP/API flow with a reused synthetic clip. It does not
exercise browser microphone permission/capture, manual listening, mobile UI or
laptop-off operation. Those acceptance checks remain outstanding. No broader
language-accuracy or medical-fidelity pass is implied.
Do not commit either credential file. The administrator setup connection remains
local and is not used by the running service.

## Vercel settings for the subsequent frontend deployment

Root directory: `frontend`. Build-time public settings: `NEXT_PUBLIC_MOCK=0`,
`NEXT_PUBLIC_DEMO=0`, `NEXT_PUBLIC_DEBUG_PANEL=0`. Server-only settings:
`BACKEND_URL=<the deployed questionnaire API URL>` and the matching
`BACKEND_SHARED_SECRET`. AI-service tokens and database credentials stay off
Vercel. Verify the host's function duration accommodates the proxy's 160-second
upstream deadline and the existing bounded audio upload size.

References: [Modal ASGI apps](https://modal.com/docs/guide/webhooks),
[Modal secrets](https://modal.com/docs/guide/secrets),
[Supabase connection modes](https://supabase.com/docs/guides/database/connecting-to-postgres).
