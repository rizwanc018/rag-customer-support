# RAG Customer Support

A customer support assistant built on retrieval-augmented generation (RAG). The assistant answers customer questions using your own support content (help articles, FAQs, policies) instead of relying only on what the language model already knows.

The repository is a monorepo with two apps:

| App | Path | Description |
| --- | --- | --- |
| Web | [apps/web](apps/web) | Next.js frontend for the support chat interface |
| API | [apps/api](apps/api) | FastAPI backend for retrieval and answer generation |

> **Status:** early setup. The API currently exposes a health check endpoint, and the frontend is the default Next.js starter page.

## Technology stack

**Frontend**

- [Next.js](https://nextjs.org/) 16 (App Router) with React 19
- TypeScript
- Tailwind CSS 4
- ESLint
- pnpm workspaces

**Backend**

- Python 3.13
- [FastAPI](https://fastapi.tiangolo.com/) with Uvicorn
- Pydantic Settings
- [uv](https://docs.astral.sh/uv/) for dependency management
- pytest

**Planned services** (configured in [apps/api/.env.example](apps/api/.env.example))

- OpenAI: chat and embedding models
- LanceDB: vector store
- Supabase: database
- MLflow: experiment tracking

**CI**

- GitHub Actions ([.github/workflows/ci.yaml](.github/workflows/ci.yaml)): lints and builds the frontend, runs the backend tests

## Prerequisites

- [Node.js](https://nodejs.org/) 26 (the version used in CI)
- [pnpm](https://pnpm.io/) 10 or later
- [Python](https://www.python.org/) 3.13
- [uv](https://docs.astral.sh/uv/getting-started/installation/)

## Installation

1. Clone the repository:

   ```bash
   git clone <repository-url>
   cd rag-customer-support
   ```

2. Install the frontend dependencies from the repository root:

   ```bash
   pnpm install
   ```

3. Install the backend dependencies:

   ```bash
   cd apps/api
   uv sync
   cd ../..
   ```

4. Create your local environment files (see [Environment variables](#environment-variables)):

   ```bash
   cp apps/web/.env.example apps/web/.env.local
   cp apps/api/.env.example apps/api/.env
   ```

## Running the frontend

From the repository root:

```bash
pnpm dev:web
```

The app runs at [http://localhost:3000](http://localhost:3000).

Other frontend commands:

```bash
pnpm build:web   # production build
pnpm lint:web    # run ESLint
```

## Running the backend

From `apps/api`:

```bash
cd apps/api
uv run uvicorn app.main:app --reload --port 8000
```

The API runs at [http://localhost:8000](http://localhost:8000).

- Health check: [http://localhost:8000/health/live](http://localhost:8000/health/live)
- Interactive API docs: [http://localhost:8000/docs](http://localhost:8000/docs)

## Environment variables

Environment files are ignored by git. Only the `.env.example` templates are committed, so never commit real keys.

### Frontend: `apps/web/.env.local`

| Variable | Description | Example |
| --- | --- | --- |
| `NEXT_PUBLIC_API_BASE_URL` | Base URL of the backend API. It is visible in the browser, so do not put secrets here. | `http://localhost:8000` |

### Backend: `apps/api/.env`

| Variable | Description | Default / example |
| --- | --- | --- |
| `APP_ENV` | Runtime environment | `development` |
| `API_HOST` | Host the API binds to | `0.0.0.0` |
| `API_PORT` | Port the API listens on | `8000` |
| `OPENAI_API_KEY` | OpenAI API key | — |
| `OPENAI_CHAT_MODEL` | Model used to generate answers | — |
| `EMBEDDING_MODEL` | Model used to embed documents and queries | — |
| `SUPABASE_URL` | Supabase project URL | — |
| `SUPABASE_SERVICE_ROLE_KEY` | Supabase service role key. Use it on the server only. | — |
| `LANCEDB_URI` | Location of the LanceDB vector store | `./data/lancedb` |
| `MLFLOW_TRACKING_URI` | MLflow tracking server URL | — |
| `ALLOWED_ORIGINS` | Origins allowed by CORS | `http://localhost:3000` |

> **Note:** The API does not read these variables yet. CORS origins are currently set in [apps/api/app/main.py](apps/api/app/main.py), and the server port is set by the `uvicorn` command.

## Testing

### Backend

From `apps/api`:

```bash
cd apps/api
uv run pytest
```

Tests live in [apps/api/tests](apps/api/tests).

### Frontend

There is no frontend test suite yet. Lint and build checks are run in CI:

```bash
pnpm lint:web
pnpm build:web
```

### Continuous integration

Every push and pull request to `main` runs the same checks in GitHub Actions: frontend lint and build, then backend tests.
