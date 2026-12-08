# Voice Survey starter

Step 0 foundation only: the official Next.js App Router starter and a minimal
FastAPI application. The architecture reference is [BUILD (5).md](<BUILD (5).md>).
No survey features, models, cloud services, or database are required to run this
starter.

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

No backend environment variables are currently required. `.env.example` documents
that baseline; future `.env` loading must be added when settings are introduced.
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
