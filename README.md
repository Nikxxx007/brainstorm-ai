# Brainstorm AI

Brainstorm AI is a local, project-based creative workflow workbench. It is split into a FastAPI backend in `Server/` and a Next.js frontend in `Client/`.

The app is designed for structured creative runs rather than open-ended chat. A user creates a project, chooses or generates a workflow mode, writes an initial prompt, lets the backend retrieve relevant Markdown/Obsidian context, compares generated concepts, answers clarification questions, and receives an evaluated final output that can be exported to Markdown.

## Repository Layout

```txt
.
+-- Client/                 # Next.js 15 frontend
+-- Server/                 # FastAPI, LangGraph, Postgres, pgvector backend
+-- README.md               # This root guide
+-- LICENSE
```

The subprojects also have focused docs:

- `Client/README.md` describes the UI routes, client API layer, state management, and frontend scripts.
- `Server/README.md` describes backend configuration, database setup, API flow, LangGraph workflow details, and utility scripts.

## What The System Does

At a high level, Brainstorm AI turns a rough idea into a reviewed final artifact:

```txt
Project
-> Mode
-> Prompt
-> Intent analysis
-> Knowledge retrieval
-> Optional web research
-> Concept generation
-> Concept ranking
-> Clarification questions
-> User concept selection and answers
-> Refinement
-> Evaluation
-> Optional improvement loop
-> Markdown export
```

The workflow is deterministic. The LLM generates structured content inside fixed steps; it does not decide which tools or workflow nodes run next.

## Backend

The backend lives in `Server/`.

Main technologies:

- Python 3.11+
- FastAPI
- SQLAlchemy async
- PostgreSQL
- pgvector
- Alembic
- Pydantic v2
- LangGraph
- LangSmith tracing support
- OpenAI, Anthropic, GLM, and OpenRouter provider support

Important backend directories:

```txt
Server/app/api/              # FastAPI route modules
Server/app/core/             # Config, database, logging, errors, tracing, redaction
Server/app/db/               # SQLAlchemy models and repositories
Server/app/modes/            # YAML workflow modes
Server/app/schemas/          # Pydantic request/response schemas
Server/app/services/         # LLM, embedding, retrieval, modes, exports, web research
Server/app/workflows/        # LangGraph workflow engine and nodes
Server/alembic/              # Database migrations
Server/docker-compose.yml    # Local pgvector PostgreSQL
```

Core persisted entities include projects, workflow runs, concepts, immutable concept versions, clarification questions, answers, evaluations, knowledge sources, knowledge chunks, and generated assets.

## Frontend

The frontend lives in `Client/`.

Main technologies:

- Next.js 15 App Router
- React 19
- TypeScript
- Tailwind CSS
- TanStack Query
- Zustand
- React Hook Form
- Zod
- Lucide React

Important frontend directories:

```txt
Client/src/app/              # App Router pages and layouts
Client/src/components/       # Shared layout, provider, and UI components
Client/src/features/         # Feature-specific API, hooks, components, and types
Client/src/lib/api/          # Fetch client and endpoint helpers
Client/src/stores/           # Local UI state
```

Main routes:

| Route | Purpose |
| --- | --- |
| `/projects` | Project list |
| `/projects/new` | Create a project |
| `/projects/[projectId]` | Project overview and recent runs |
| `/projects/[projectId]/runs/new` | Create and start a workflow run |
| `/runs/[runId]` | Main workflow workspace |
| `/knowledge` | Index and search Markdown/Obsidian knowledge |
| `/modes` | Browse workflow modes |
| `/modes/[modeKey]` | Inspect mode rules |
| `/settings` | Backend health and local configuration |

## UI Screenshots

### Main Page

![Brainstorm AI main page](assets/MainPage.png)

### Project Page

![Brainstorm AI project page](assets/ProjectPage.png)

### Run Workspace

![Brainstorm AI run workspace](assets/RunPage.png)

### Knowledge Page

![Brainstorm AI knowledge page](assets/KnowledgePage.png)

### Modes Page

![Brainstorm AI modes page](assets/ModesPage.png)

## Local Setup

### 1. Backend

```bash
cd Server
python3 -m venv .venv
source .venv/bin/activate
pip install -e .
cp .env.example .env
docker compose up -d postgres
alembic upgrade head
uvicorn app.main:app --reload
```

The backend defaults to:

```txt
http://127.0.0.1:8000
```

Health check:

```bash
curl http://127.0.0.1:8000/health
```

Expected response:

```json
{"status":"ok"}
```

If local port `5432` is already taken, start Postgres on another host port and update `DATABASE_URL` in `Server/.env`:

```bash
POSTGRES_PORT=5433 docker compose up -d postgres
```

```env
DATABASE_URL=postgresql+psycopg://postgres:postgres@localhost:5433/creative_ai
```

### 2. Frontend

```bash
cd Client
npm install
cp .env.local.example .env.local
npm run dev
```

The frontend defaults to:

```txt
http://localhost:3000
```

It calls the backend using:

```env
NEXT_PUBLIC_API_BASE_URL=http://127.0.0.1:8000
```

## Environment And Secrets

Local environment files are intentionally ignored by Git:

```txt
Server/.env
Client/.env.local
```

Example files are intentionally allowed:

```txt
Server/.env.example
Client/.env.local.example
```

Do not put real tokens in example files or docs. Real API keys belong only in ignored local env files or a deployment secret manager.

Backend settings commonly used with real providers:

```env
OPENAI_API_KEY=
ANTHROPIC_API_KEY=
GLM_API_KEY=
OPENROUTER_API_KEY=
LANGSMITH_API_KEY=
TAVILY_API_KEY=
```

The backend has `ENABLE_DEV_LLM_FALLBACK=true` by default for local smoke tests. With that enabled, the app can run without provider API keys, but generated outputs are deterministic placeholders instead of real LLM output.

## Private Data Protection

This repo includes a root `.gitignore` that excludes:

- `.env` and `.env.*` files while keeping `.env.example` files
- private keys and credential files
- local databases and dumps
- Python virtualenvs, caches, build output, and egg metadata
- Node dependencies, Next.js build output, and coverage
- logs, temporary files, generated exports, and OS/editor files

The backend also redacts likely credentials before returning API error details, storing workflow failure metadata, and sending compact trace inputs/outputs to LangSmith. Redaction covers obvious sensitive keys such as `api_key`, `token`, `secret`, `password`, `authorization`, `database_url`, and common inline token formats.

LangSmith tracing is optional. Keep this disabled unless you explicitly want workflow traces sent outside your machine:

```env
LANGSMITH_TRACING=false
LANGSMITH_TRACE_FULL_PAYLOADS=false
```

If `LANGSMITH_TRACE_FULL_PAYLOADS=true`, larger prompt, concept, retrieved-context, evaluation, and final-output snapshots can be sent to LangSmith. That is useful for debugging but can expose private project content to LangSmith, so keep it off for normal local work.

Optional web research is also disabled by default:

```env
WEB_RESEARCH_ENABLED=false
```

When enabled, selected workflow prompts or derived research queries can be sent to the configured search provider.

## Workflow Modes

Preset modes are stored as YAML in `Server/app/modes/`.

Current preset modes:

- `linkedin_post`
- `app_idea`

There is also an `auto` mode. In auto mode, the backend first creates a mode proposal from the user's initial prompt. The user can inspect, edit, regenerate, and accept the proposed mode. Accepted generated mode configuration is stored with the mode proposal and copied into workflow run metadata so the run can resume safely.

## Knowledge Retrieval

The backend can index a local Markdown or Obsidian vault into PostgreSQL. Files become knowledge sources and chunks; chunks receive embeddings and are searched during workflow runs.

Typical API flow:

```bash
curl -X POST http://127.0.0.1:8000/knowledge/index \
  -H 'Content-Type: application/json' \
  -d '{"path": "/path/to/obsidian/vault", "force": false}'
```

Embeddings are stored as `vector(1536)`, so `DEFAULT_EMBEDDING_DIMENSIONS` should stay at `1536` unless a migration changes the pgvector column size.

## Main Development Commands

Backend:

```bash
cd Server
source .venv/bin/activate
alembic upgrade head
uvicorn app.main:app --reload
pytest
ruff check .
```

Frontend:

```bash
cd Client
npm run dev
npm run lint
npm run typecheck
npm run build
```

## Before Committing

Run these checks from the repo root:

```bash
git status --short --ignored
git ls-files --others --exclude-standard
```

The first command should show ignored local files like `.env`, `.venv`, `node_modules`, and `.next` under ignored output only. The second command should not list private env files or generated local data.
