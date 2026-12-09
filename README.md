# Lantern — multilingual patient voice interviewer

Prototype for fictional patient-history demonstrations. Architecture:
[BUILD (5).md](<BUILD (5).md>); roles: [TEAM_PLAN.md](TEAM_PLAN.md);
AI service reference: [R2_INTEGRATION.md](R2_INTEGRATION.md).

## Start locally on Windows

Prerequisites: Node.js 22+ with npm, Python 3.13, and uv.
Install/update dependencies after pulling lockfile changes:

```powershell
cd frontend
npm.cmd ci
cd ../backend
uv sync --locked
cd ..
```

Stop existing development servers before using the launcher:

```powershell
.\start-demo.ps1
```

Open http://localhost:3000. This starts the Next.js frontend and FastAPI backend
together in **backend demo mode**. Answers are simulated, but recordings are
uploaded to the local backend. Sessions and confirmed answers use SQLite at
`backend/data/sessions.db`. Ctrl+C stops the processes started by this script.

If your shell blocks scripts, you can instead use two terminals:

```powershell
# Terminal 1, from repository root
cd backend
$env:DEMO_MODE = "1"
$env:ALLOW_NO_PROXY_SECRET = "1"
$env:SURVEY_DB = "data/sessions.db"
uv run uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

```powershell
# Terminal 2, from repository root
cd frontend
$env:NEXT_PUBLIC_MOCK = "0"
$env:NEXT_PUBLIC_DEMO = "1"
$env:BACKEND_URL = "http://127.0.0.1:8000"
npm.cmd run dev
```

The local authentication bypass is for loopback development only.
`/health` reports process liveness; it does not establish AI readiness.
API documentation is at http://127.0.0.1:8000/docs.

## Three operating modes

| Mode         | Configuration                                              | Audio/data behavior                                                                             |
| ------------ | ---------------------------------------------------------- | ----------------------------------------------------------------------------------------------- |
| Browser mock | Frontend `NEXT_PUBLIC_MOCK=1`, `NEXT_PUBLIC_DEMO=1`        | No backend calls. Simulated answers; refresh starts over.                                       |
| Backend demo | Frontend mock=0/demo=1; backend `DEMO_MODE=1`              | Browser uploads recordings to FastAPI. No real AI inference. Sessions/answers may be persisted. |
| Real AI      | Frontend mock=0/demo=0; backend demo=0 plus R2 credentials | FastAPI sends recordings to R2's service. Modal/Azure usage may consume credits.                |

To run real AI, obtain the token securely from R2. Put `AI_SERVICE_TOKEN=<token>`
(and optionally `AI_SERVICE_URL=<url>`) in ignored `backend/.env.local`.
Then explicitly opt in:

```powershell
.\start-demo.ps1 -UseRealAi
```

The launcher reads that file only for real AI mode. FastAPI itself does not
automatically load environment files. Never commit tokens or put them in
`NEXT_PUBLIC_*` variables. Use fictional speech only. A successful demo-mode
run does not verify real transcription, translation or speech synthesis.

## Active frontend and backend

`frontend/app/page.tsx` renders `components/Interview.tsx`.
The active client is `lib/http.ts` (or `lib/mock.ts` in browser mock mode).
It uses the same-origin `app/api/voice/[...path]/route.ts` proxy; the browser
never calls R2 directly. Earlier `frontend/app/recorder.tsx`, fixtures and audio
components remain as legacy mock code and are not used by the homepage.

The connected flow includes consent, language selection/detection, recording
upload, proposed answer confirmation/rejection/correction, question decisions,
prompt playback, session recovery and stop. Confirming a draft is separate from
uploading audio: progress must advance only after a server-accepted decision.

Prompt playback requires a user gesture. Only demo mode may substitute a labeled
test tone. Real mode displays a playback error and keeps the prompt text visible;
reviewed spoken fallback assets are still a team dependency.

The backend now includes session/survey logic, R2 adapters, SQLite persistence
when `SURVEY_DB` is set, and admin APIs. Without a configured database it uses
memory. The Supabase migration and PostgreSQL adapter are implemented; the hosted
application API now uses the restricted Supabase login.

## Review recorded answers

Choose **Review recorded answers** during an interview or on the finished/stopped
screen. The Lantern review form shows structured fields, original transcripts,
English translations, evidence, uncertainty and independent paramedic verification
status. Confirmed answers, unconfirmed drafts, skipped/declined questions and
missing information stay distinct. This is a read-only English handover for the
current session; opening it never confirms or changes medical facts.

Use **English summary**, **Copy English summary** or **Print / save PDF** for a
handover. Printing includes every section, even when a screen filter is active.
The session token stays out of URLs and printed content. Review requires the same
patient-session token as the interview; no public record list or new admin access
is exposed. Completed interviews resume in the same tab after refresh. After Stop,
review is available until the page is refreshed or the interview is restarted,
because Stop removes the tab's saved token. Server-side records remain stored.

The additive `GET /sessions/{session_id}/review` endpoint uses the existing patient
and proxy guards with `Cache-Control: no-store`. Deploy the updated FastAPI API
and frontend together for hosted use. Backend demo and browser mock modes support
review with explicitly simulated answers.

## Paramedic dashboard

Open `/paramedic` on the frontend (locally, `http://localhost:3000/paramedic`).
Sign in with your individual staff access code. **All interviews** shows stored
sessions. **Unresolved queue** filters for follow-up, including medication and
allergy checks. Open an interview to compare original words, translations,
patient decisions and separate helper accounts before recording a staff decision.
Use **Request correction** with a note to flag a saved answer. **Mark answer
verified** applies to a patient-confirmed answer. Both preserve the original
answer. The dashboard shows the latest decision and reviewer, and keeps
earlier staff decisions and notes available in the interview.

Set these server-side variables for the frontend locally in `frontend/.env.local`
or in the Vercel project's environment settings:

- `BACKEND_URL` points to the FastAPI deployment running this branch.
- `BACKEND_SHARED_SECRET` and `ADMIN_TOKEN` must match the backend configuration.
- `STAFF_ACCESS_CODES` is a JSON object mapping reviewer names to individual
  access codes. Generate a different code for each reviewer with
  `python -c "import secrets; print(secrets.token_urlsafe(32))"`.
  Give each reviewer only their own code. Removing or rotating their entry
  invalidates their session when the frontend loads the new configuration.

Deploy the backend and redeploy the frontend after changing hosted settings.
Use a persistent backend database for shared interviews. Browser-only mock
interviews are held in the patient tab and do not appear on the dashboard.
Staff sessions expire after four hours. Use fictional interviews for demo QA.

## Cloud deployment

The questionnaire/session API is hosted at
`https://kang889--voice-survey-api-sg.ap-south.modal.run` (containers in Modal
`ap-southeast`, beside the Singapore Supabase database). It uses the existing
internal AI service and hosted Supabase storage. See
[public API deployment setup](backend/deploy/modal/PUBLIC_API_SETUP.md) for the
deployment entry point, credential handoff and verification evidence. The
frontend is deployed at [hack-rift-26.vercel.app](https://hack-rift-26.vercel.app/).
A bounded fictional Mandarin voice test passed through Vercel, the hosted API,
the real AI service and Supabase. Actual phone microphone and laptop-off checks
remain. This remains a fictional-data prototype; the existing model-quality and
wording-review limitations remain.

- Use the questionnaire/session API above as the frontend backend target;
  R2's internal Modal AI service remains an implementation detail of that API.
- Set frontend server-only `BACKEND_URL` and `BACKEND_SHARED_SECRET`.
  The proxy requires both in production.
- Configure the same shared secret on FastAPI; do not enable
  `ALLOW_NO_PROXY_SECRET` in production.
- Set frontend `NEXT_PUBLIC_MOCK=0` and the appropriate `NEXT_PUBLIC_DEMO`
  value **before building**. Set backend demo/AI configuration consistently.
- Configure backend persistence, service credentials and admin authentication.
- Use HTTPS for phone microphones; plain HTTP LAN addresses are insufficient.
- Verify host request timeouts/body limits accommodate the proxy's bounded uploads
  and 160-second upstream timeout. Browser requests time out after 170 seconds.
- Test from a second device with the development laptop off before claiming R3-08.

## Verification and remaining work

From `frontend/`:

```powershell
npm.cmd test
npm.cmd run lint
npm.cmd run typecheck
npm.cmd run format:check
```

See [frontend/AUDIO_TESTING.md](frontend/AUDIO_TESTING.md) for automated evidence
and manual acceptance checks. Live AI, Android/iPhone, screen-reader and production
deployment checks remain explicit gates. Language choices include seven codes,
but many UI controls remain English and draft prompts are not clinically or
linguistically approved. Do not describe this as reviewed seven-language support.

R1/R3 should review integration behavior together; R2 owns live model validation
and operational measurements; R4 owns visual/mascot design; R5 owns reviewed
questionnaire wording, production data storage and the dashboard.
