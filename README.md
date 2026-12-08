# Lantern — multilingual patient voice interviewer (prototype)

Architecture: [BUILD (5).md](<BUILD (5).md>). Work plan: [TEAM_PLAN.md](TEAM_PLAN.md).

## Run the demo (Windows PowerShell)

Once: `cd frontend; npm ci; cd ../backend; uv sync --locked; cd ..`
Then: `./start-demo.ps1` and open http://localhost:3000. Ctrl+C stops both.

**Real AI (R2's service):** ask the R2 owner for the token and create
`backend/.env.local` with one line, `AI_SERVICE_TOKEN=<token>`. Run the script
again. Recordings then go to the team's Modal and Azure services, and GPU use costs
credits. Without the token it runs in demo mode: your voice is not transcribed and
answers are simulated. Use fictional details only either way. Pitch script: [frontend/demo/STORYBOARD.md](frontend/demo/STORYBOARD.md).

## Left for the team

- **R2:** the service is wired in through `backend/app/ai.py`; R2-08 onwards is
  still R2's. A live run with the real token has not been done yet.
- **R5:** replace the draft `backend/config/survey.json`, review the translations,
  move storage to Supabase and build the paramedic dashboard. Starting points that
  already exist: `repository.py` (SQLite), `summary.py`, and the `/admin` API
  routes. The dashboard's routes must be added to the proxy allowlist.
- **Deploy (R3-08):** needs a hosted backend, `BACKEND_URL` and
  `BACKEND_SHARED_SECRET` on the frontend host, and HTTPS for the microphone.

## Structure

```text
frontend/                 Next.js, TypeScript, Tailwind CSS, ESLint, Prettier
  app/                    Default framework page and layout
  public/                 Default framework assets
backend/
  app/main.py             FastAPI entrypoint and GET /health
  deploy/modal/           Reserved for future Modal deployment support
  pyproject.toml          Python dependencies and Ruff configuration
  uv.lock                 Locked Python dependencies
supabase/migrations/      Reserved for future SQL migrations
```

The two applications have independent dependency files and lockfiles. No monorepo
task runner is needed. The original build document is unchanged.

## Prerequisites

- Node.js 22 or newer (an active LTS release is recommended), with npm.
- Python 3.13 and [uv](https://docs.astral.sh/uv/getting-started/installation/).

Run commands from the repository root unless a directory change is shown.

## Frontend

```sh
cd frontend
npm ci
npm run dev
```

Open http://localhost:3000. This displays the default create-next-app page.
The starter's Google fonts require network access during compilation.
No environment variables are required. If needed later, copy `.env.example` to
`.env.local`; `BACKEND_URL` is reserved and currently unused.

For a production build, run `npm run build`, then `npm start`.

## Backend (second terminal)

```sh
cd backend
uv sync --locked
uv run uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

`uv sync` creates `backend/.venv` and installs runtime and development dependencies.
Activation is unnecessary when using `uv run`.

- Health: http://127.0.0.1:8000/health returns `{"status":"ok"}`.
- Interactive API docs: http://127.0.0.1:8000/docs.

Every route except `/health` needs `BACKEND_SHARED_SECRET`. For local development
only, set `$env:ALLOW_NO_PROXY_SECRET = "1"` before starting. See
`backend/.env.example`; `.env` files are not auto-loaded.

Patient routes also need `Authorization: Bearer <session_token>`. Without the model
services (R2-07), language detection and audio answers return 503; manual language
selection, skip/decline and stop work. Sessions are held in memory and are lost on
restart until R5-04. `backend/config/survey.json` is an unreviewed English draft.
The health response reports only process health, not future model readiness.

Stop either development server with Ctrl+C in its terminal.

## Development checks

From `frontend/`:

```sh
npm run lint
npm run typecheck
npm run format:check
```

Use `npm run format` to apply formatting. From `backend/`:

```sh
uv run ruff check .
uv run ruff format --check .
```

Use `uv run ruff format .` to apply Python formatting. Update Python dependencies
with `uv add` / `uv add --dev`; commit `uv.lock`. Commit `package-lock.json` after
npm dependency changes.

## Conventions and future work

- Use UTF-8, LF line endings, two-space frontend indentation and four-space Python
  indentation, as defined in `.editorconfig`.
- Use `PascalCase` for React components, `camelCase` for TypeScript functions and
  variables, `snake_case` for Python modules/functions, and `UPPER_SNAKE_CASE` for
  environment variables. Follow App Router's reserved filenames and use kebab-case
  for new route segments and non-component frontend files.
- Keep real credentials in ignored local environment files. Only example files
  belong in Git; `NEXT_PUBLIC_` values are visible in the browser.
- `backend/deploy/modal/` is a placeholder, not a working deployment. Add the Modal
  entrypoint and SDK only during a future deployment step.
- `supabase/migrations/` is empty. A future integration can initialise the Supabase
  CLI configuration and add migrations; no SQL schema or cloud connection exists.

The starter follows relevant structure and tooling conventions from the
[Next.js project guide](https://nextjs.org/docs/app/getting-started/project-structure),
[FastAPI tutorial](https://fastapi.tiangolo.com/tutorial/bigger-applications/), and
[full-stack FastAPI template](https://github.com/fastapi/full-stack-fastapi-template).
Future deployment work should follow the [Modal docs](https://modal.com/docs) and
[Supabase local development guide](https://supabase.com/docs/guides/local-development).
