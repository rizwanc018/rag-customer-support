# RAG Customer Support

A customer support assistant built on retrieval-augmented generation (RAG). The assistant answers customer questions using your own support content (products and FAQs) instead of relying only on what the language model already knows.

The repository is a monorepo with two apps:

| App | Path | Description |
| --- | --- | --- |
| Web | [apps/web](apps/web) | Next.js frontend with the chat widget and agent dashboard |
| API | [apps/api](apps/api) | FastAPI backend for retrieval, answer generation and conversations |

## Features

- Chat widget for visitors
- Agent login and dashboard for handling conversations
- Query understanding with metadata filters
- Hybrid search (vector + full-text) with cross-encoder reranking
- Answer generation with conversation history and fallback handling
- RAG evaluation script and MLflow tracing

## How it works

```
Question
  → Query understanding   (search query + metadata filters)
  → Hybrid search         (vector + full-text in LanceDB)
  → Reranking             (cross-encoder, low scores are dropped)
  → Answer generation     (OpenAI, with conversation history)
```

Products and FAQs are stored in Supabase and indexed into LanceDB for search.

## Tech stack

**Frontend**

- [Next.js](https://nextjs.org/) 16 (App Router) with React 19
- TypeScript
- Tailwind CSS 4
- pnpm workspaces

**Backend**

- Python 3.13
- [FastAPI](https://fastapi.tiangolo.com/) with Uvicorn
- [OpenAI](https://platform.openai.com/) for query understanding and answer generation
- [sentence-transformers](https://sbert.net/) for embeddings (`BAAI/bge-base-en-v1.5`) and reranking (`cross-encoder/ms-marco-MiniLM-L6-v2`)
- [LanceDB](https://lancedb.com/) for vector and full-text search
- [Supabase](https://supabase.com/) for the database and agent authentication
- [MLflow](https://mlflow.org/) for tracing
- [uv](https://docs.astral.sh/uv/) for dependency management

## Prerequisites

- [Node.js](https://nodejs.org/) 26
- [pnpm](https://pnpm.io/) 10 or later
- [Python](https://www.python.org/) 3.13
- [uv](https://docs.astral.sh/uv/getting-started/installation/)
- A [Supabase](https://supabase.com/) project and the [Supabase CLI](https://supabase.com/docs/guides/local-development/cli/getting-started)
- An [OpenAI API key](https://platform.openai.com/api-keys)

## Installation

1. Clone the repository:

   ```bash
   git clone <repository-url>
   cd rag-customer-support
   ```

2. Install the dependencies:

   ```bash
   pnpm install
   cd apps/api && uv sync && cd ../..
   ```

3. Create your environment files:

   ```bash
   cp apps/web/.env.example apps/web/.env.local
   cp apps/api/.env.example apps/api/.env
   ```

   Fill in your Supabase and OpenAI keys, and set `NEXT_PUBLIC_API_BASE_URL=http://localhost:8000` in `apps/web/.env.local`.

4. Set up the database. This applies the [migrations](supabase/migrations) and loads the sample products and FAQs from [seed.sql](supabase/seed.sql):

   ```bash
   supabase login
   supabase link --project-ref <your-project-ref>
   supabase db push --include-seed
   ```

5. To use the agent dashboard, create a user under **Authentication** in the Supabase dashboard, then add that user as an agent in the SQL editor:

   ```sql
   insert into public.agents (id, name)
   values ('<auth-user-id>', 'Agent name');
   ```

## Build the knowledge index

The API needs a search index and will not start without one. Build it from `apps/api`:

```bash
cd apps/api
uv run python -m app.api.scripts.rebuild_knowledge_index
```

This reads the active products and FAQs from Supabase, generates embeddings, and creates the LanceDB table with its full-text index. The first run downloads the embedding model.

After you add, edit or delete products or FAQs, apply the pending changes to the index:

```bash
uv run python -m app.api.scripts.sync_knowledge
```

Each run processes up to 10 changes.

To recreate only the full-text index:

```bash
uv run python -m app.api.scripts.create_fts_index
```

## Running the app

Start the backend and frontend in separate terminals.

**Backend**

```bash
cd apps/api
uv run uvicorn app.main:app --reload --port 8000
```

- API: [http://localhost:8000](http://localhost:8000)
- API docs: [http://localhost:8000/docs](http://localhost:8000/docs)
- Liveness check: [http://localhost:8000/health/live](http://localhost:8000/health/live)
- Readiness check (includes the database connection): [http://localhost:8000/health/ready](http://localhost:8000/health/ready)

**Frontend** (from the repository root)

```bash
pnpm dev:web
```

- App: [http://localhost:3000](http://localhost:3000)
- Agent login: [http://localhost:3000/agent/login](http://localhost:3000/agent/login)

## MLflow tracing (optional)

MLflow records a trace of each RAG request, so you can inspect what was retrieved and generated. It is disabled by default.

1. Start the MLflow server in a separate terminal:

   ```bash
   cd apps/api
   mkdir -p app/data/mlflow
   uv run mlflow server \
     --backend-store-uri sqlite:///app/data/mlflow/mlflow.db \
     --artifacts-destination ./app/data/mlflow/artifacts \
     --host 127.0.0.1 \
     --port 5000 \
     --workers 1
   ```

2. Enable it in `apps/api/.env`:

   ```bash
   MLFLOW_ENABLED=true
   MLFLOW_TRACKING_URI=http://127.0.0.1:5000
   MLFLOW_EXPERIMENT_NAME=rag-customer-support
   ```

3. Restart the backend, then open [http://127.0.0.1:5000](http://127.0.0.1:5000) and select the `rag-customer-support` experiment. Traces appear after you send a message in the chat.
