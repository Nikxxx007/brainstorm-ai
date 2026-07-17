# AI Creative Workflow Backend

Backend for a personal AI creative workflow system. The product is a workflow-first creative workbench, not a generic chatbot.

It lets a user create projects, choose a workflow mode, index an Obsidian/Markdown knowledge base, retrieve relevant context, generate concepts, answer clarification questions, refine the selected idea, evaluate it with a rubric, and export the final result to Markdown.

## What This Backend Does

- Manages creative projects and workflow run history.
- Loads workflow modes from YAML files.
- Indexes Markdown/Obsidian notes into PostgreSQL with pgvector embeddings.
- Searches indexed knowledge with mode-aware filters.
- Runs a deterministic LangGraph creative workflow:
  `analyze -> retrieve -> generate concepts -> ask questions -> refine -> evaluate -> improve -> save`.
- Stores concepts, immutable concept versions, questions, answers, evaluations, and final outputs.
- Exports finalized output as Markdown.
- Supports OpenAI, Anthropic, GLM, or OpenRouter for structured LLM generation.
- Includes a development fallback so the backend can be smoke-tested without API keys.

## Tech Stack

- Python 3.11+
- FastAPI
- SQLAlchemy 2.x async
- PostgreSQL
- pgvector
- Alembic
- Pydantic v2
- LangGraph workflow runtime
- OpenAI / Anthropic / GLM / OpenRouter provider abstraction
- Docker Compose for local PostgreSQL

## Project Structure

```txt
.
├── app/
│   ├── main.py                         # FastAPI app creation and router registration
│   ├── api/                            # HTTP route modules
│   │   ├── health.py
│   │   ├── projects.py
│   │   ├── modes.py
│   │   ├── knowledge.py
│   │   ├── runs.py
│   │   ├── concepts.py
│   │   └── evaluations.py
│   ├── core/                           # App config, database, logging, errors, path safety
│   ├── db/
│   │   ├── models.py                   # SQLAlchemy models
│   │   └── repositories/               # Focused database access helpers
│   ├── schemas/                        # Pydantic request/response schemas
│   ├── modes/
│   │   ├── linkedin_post.yaml          # LinkedIn writing workflow
│   │   └── app_idea.yaml               # App idea discovery workflow
│   ├── services/                       # Mode, LLM, embeddings, retrieval, Obsidian, export services
│   ├── workflows/
│   │   ├── creative_workflow.py         # LangGraph workflow engine
│   │   ├── state.py                    # Workflow state shape
│   │   ├── conditions.py               # Improvement loop condition
│   │   └── nodes/                      # Individual workflow steps
│   └── scripts/                        # CLI helpers
├── alembic/
│   ├── env.py
│   └── versions/202605140001_initial_schema.py
├── docker-compose.yml                  # pgvector Postgres for local dev
├── pyproject.toml
├── alembic.ini
└── .env.example
```

## How It Works

The backend is organized around modes and workflow runs.

A mode defines the rules for a specific creative workflow:

- required inputs
- retrieval folders and tags
- number of concepts to generate
- clarification question focus
- refinement style rules
- quality criteria
- Markdown export location

Preset modes are:

- `linkedin_post`
- `app_idea`

Preset mode configs are stored in `app/modes/*.yaml`.

There is also a virtual `auto` mode. It is not backed by a YAML file. For `auto`, the frontend
first creates a mode proposal from the user's initial prompt. The LLM generates a run-specific
mode config, the user can inspect/edit/regenerate it, and accepting the proposal creates an
auto-mode run. The accepted config is stored in `mode_proposals.mode_config` and copied into
`workflow_runs.metadata.generated_mode_config` so the workflow can resume safely later.

## Workflow Lifecycle

The workflow is deterministic and executed through LangGraph. The LLM does not decide which tool or step to run.

```txt
Select mode
  ↓
auto?
  ├─ yes -> create/edit/regenerate/accept mode proposal -> create run
  └─ no  -> create run from preset mode
  ↓
Start run
  ↓
load_mode
  ├─ preset mode -> load app/modes/{mode_key}.yaml
  └─ auto mode -> load accepted generated mode config
  ↓
analyze_input
  ↓
retrieve_knowledge
  ↓
needs_external_research?
  ├─ yes -> research_web
  └─ no
  ↓
generate_concepts
  ↓
rank_concepts
  ↓
generate_questions
  ↓
wait_for_user_selection_and_answers LangGraph interrupt
  ↓
refine_selected_concept
  ↓
evaluate_output
  ↓
improve_output, if score < 4.0 and max improvements not reached
  ↓
save_markdown
  ↓
finalized
```

Concept versions are never overwritten. Refinement and improvement create new `concept_versions` rows.

`wait_for_user_selection_and_answers` is a real LangGraph interrupt node. The first graph phase pauses after concepts and questions are generated. After the user selects a concept and submits answers, the graph resumes with the selected concept id and answer map. The active LangGraph checkpoint is in memory, and the backend also stores a recoverable graph state snapshot in `workflow_runs.metadata.langgraph`.

`research_web` is optional and disabled by default. It only runs when global web research is enabled, the selected mode allows web search, and the `needs_external_research` node decides external research would materially improve the result.

## Database

The database uses PostgreSQL with pgvector.

Core tables:

- `projects`
- `workflow_runs`
- `concepts`
- `concept_versions`
- `questions`
- `answers`
- `evaluations`
- `knowledge_sources`
- `knowledge_chunks`
- `assets`

The initial Alembic migration enables pgvector:

```sql
CREATE EXTENSION IF NOT EXISTS vector;
```

Embeddings use `vector(1536)`. Both OpenAI `text-embedding-3-small` and GLM `embedding-3` are configured to produce 1536-dimensional vectors for this schema.

## Configuration

Copy the example environment file:

```bash
cp .env.example .env
```

Important settings:

```env
APP_ENV=development
APP_NAME=ai-creative-workflow-backend
APP_HOST=0.0.0.0
APP_PORT=8000
CORS_ENABLED=true
CORS_ALLOWED_ORIGINS=http://localhost:3000,http://localhost:3001,http://localhost:5173,http://127.0.0.1:3000,http://127.0.0.1:3001,http://127.0.0.1:5173
CORS_ALLOW_CREDENTIALS=true

POSTGRES_PORT=5432
DATABASE_URL=postgresql+psycopg://postgres:postgres@localhost:5432/creative_ai

OPENAI_API_KEY=
ANTHROPIC_API_KEY=
GLM_API_KEY=
GLM_BASE_URL=https://open.bigmodel.cn/api/paas/v4
OPENROUTER_API_KEY=
OPENROUTER_BASE_URL=https://openrouter.ai/api/v1
OPENROUTER_SITE_URL=http://localhost:3001
OPENROUTER_APP_NAME=Brainstorm AI
DEFAULT_LLM_PROVIDER=openrouter
DEFAULT_TEXT_MODEL=openrouter/owl-alpha
DEFAULT_MAX_OUTPUT_TOKENS=4096
DEFAULT_EMBEDDING_PROVIDER=openrouter
DEFAULT_EMBEDDING_MODEL=qwen/qwen3-embedding-8b
DEFAULT_EMBEDDING_DIMENSIONS=1536

OBSIDIAN_VAULT_PATH=/path/to/obsidian/vault
GENERATED_OUTPUTS_PATH=/path/to/obsidian/vault/Generated

ENABLE_DEV_LLM_FALLBACK=true
```

When `ENABLE_DEV_LLM_FALLBACK=true`, the backend can run without OpenAI, Anthropic, GLM, or OpenRouter keys. It uses deterministic placeholder LLM outputs and local hash-based embeddings. This is useful for API and workflow smoke tests, but real creative output requires a provider key.

### LangSmith

LangSmith tracing is optional. When enabled, LangGraph run names, tags, metadata, and provider calls can be sent to LangSmith for debugging workflow latency and model behavior.

```env
LANGSMITH_TRACING=true
LANGSMITH_API_KEY=your-langsmith-api-key
LANGSMITH_ENDPOINT=https://api.smith.langchain.com
LANGSMITH_PROJECT=ai-creative-workflow
LANGSMITH_TRACE_FULL_PAYLOADS=false
LANGSMITH_TRACE_MAX_CHARS=1200
```

Leave `LANGSMITH_TRACING=false` for local development if you do not want traces sent outside your machine.
The default `LANGSMITH_ENDPOINT` points at LangSmith Cloud. Change it only if you use a self-hosted or custom LangSmith endpoint.

The backend uses LangSmith `@traceable` decorators around workflow phases, graph node wrappers, structured LLM calls, and retrieval. Trace inputs and outputs are compacted before upload so large prompts, state snapshots, and service objects do not flood LangSmith.

If you want to inspect exactly how a final output was created, temporarily enable fuller trace payloads:

```env
LANGSMITH_TRACE_FULL_PAYLOADS=true
LANGSMITH_TRACE_MAX_CHARS=20000
```

With full payloads enabled, LangSmith traces include larger prompt, retrieved context, concept, evaluation, and final-output snapshots. This is useful for debugging a specific run, but it can expose private user/project content to LangSmith and uses more trace storage, so keep it disabled for normal use.

### Optional Web Research

The graph includes an optional `research_web` branch. It is disabled by default so private/local workflows do not send prompts to an external search provider.

```env
WEB_RESEARCH_ENABLED=false
WEB_SEARCH_PROVIDER=tavily
TAVILY_API_KEY=your-tavily-api-key
TAVILY_SEARCH_URL=https://api.tavily.com/search
WEB_SEARCH_MAX_RESULTS=5
WEB_SEARCH_TIMEOUT_SECONDS=30
```

To allow a mode to use web research, set this in the mode YAML:

```yaml
research:
  web_search_enabled: true
  max_results: 5
  search_depth: basic
```

Both the env flag and the mode flag must be enabled. Then `needs_external_research` decides whether to actually call `research_web` for a specific run.

For `mode_key: "auto"`, the mode flag is part of the accepted mode proposal config. The LLM is
instructed to set `research.web_search_enabled=true` only when fresh public facts, examples,
market data, or recent references would materially improve the run. The global
`WEB_RESEARCH_ENABLED` flag and `TAVILY_API_KEY` are still required.

### LLM Providers

The backend supports four text generation providers:

```env
DEFAULT_LLM_PROVIDER=openai
DEFAULT_TEXT_MODEL=gpt-4.1-mini
```

```env
DEFAULT_LLM_PROVIDER=anthropic
DEFAULT_TEXT_MODEL=claude-3-5-haiku-latest
```

```env
DEFAULT_LLM_PROVIDER=glm
DEFAULT_TEXT_MODEL=glm-4.6
GLM_API_KEY=your-glm-api-key
GLM_BASE_URL=https://open.bigmodel.cn/api/paas/v4
```

GLM is called through its OpenAI-compatible Chat Completions API, so the backend uses the existing structured JSON generation flow with a different base URL.

OpenRouter config:

```env
DEFAULT_LLM_PROVIDER=openrouter
DEFAULT_TEXT_MODEL=openrouter/owl-alpha
DEFAULT_MAX_OUTPUT_TOKENS=4096
OPENROUTER_API_KEY=your-openrouter-api-key
OPENROUTER_BASE_URL=https://openrouter.ai/api/v1
OPENROUTER_SITE_URL=http://localhost:3001
OPENROUTER_APP_NAME=Brainstorm AI
```

OpenRouter model names use provider/model slugs, for example `openrouter/owl-alpha`, `z-ai/glm-4.6`, `openai/gpt-5.2`, or `anthropic/claude-sonnet-4`. `OPENROUTER_SITE_URL` and `OPENROUTER_APP_NAME` are optional attribution headers.

### Embedding Providers

Embeddings power semantic search over indexed Obsidian/Markdown chunks. The database column is `vector(1536)`, so keep `DEFAULT_EMBEDDING_DIMENSIONS=1536` unless you also create a migration that changes the pgvector column dimension.

OpenAI embedding config:

```env
DEFAULT_EMBEDDING_PROVIDER=openai
DEFAULT_EMBEDDING_MODEL=text-embedding-3-small
DEFAULT_EMBEDDING_DIMENSIONS=1536
OPENAI_API_KEY=your-openai-api-key
```

GLM embedding config:

```env
DEFAULT_EMBEDDING_PROVIDER=glm
DEFAULT_EMBEDDING_MODEL=embedding-3
DEFAULT_EMBEDDING_DIMENSIONS=1536
GLM_API_KEY=your-glm-api-key
GLM_BASE_URL=https://open.bigmodel.cn/api/paas/v4
```

GLM `embedding-3` supports custom vector dimensions. This project uses 1536 dimensions to stay compatible with the existing `knowledge_chunks.embedding vector(1536)` schema.

OpenRouter embedding config:

```env
DEFAULT_EMBEDDING_PROVIDER=openrouter
DEFAULT_EMBEDDING_MODEL=qwen/qwen3-embedding-8b
DEFAULT_EMBEDDING_DIMENSIONS=1536
OPENROUTER_API_KEY=your-openrouter-api-key
OPENROUTER_BASE_URL=https://openrouter.ai/api/v1
```

OpenRouter can route embedding requests too, but the same pgvector dimension rule still applies. `qwen/qwen3-embedding-8b` supports configurable embedding dimensions, so this project keeps it at 1536 dimensions to match the current database column.

After changing embedding provider or model, re-index the vault so stored vectors are regenerated with the new model:

```bash
python -m app.scripts.index_obsidian /path/to/vault --force
```

### CORS

CORS is controlled by environment variables:

```env
CORS_ENABLED=true
CORS_ALLOWED_ORIGINS=http://localhost:3000,http://localhost:3001,http://localhost:5173
CORS_ALLOW_CREDENTIALS=true
```

To disable CORS middleware completely:

```env
CORS_ENABLED=false
```

When CORS is disabled, the backend does not add `Access-Control-Allow-*` headers. This is useful for same-origin deployments, API-only local testing, or when another proxy handles CORS.

## How To Start The Project

### 1. Create and activate a virtual environment

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 2. Install dependencies

```bash
pip install -e .
```

### 3. Create `.env`

```bash
cp .env.example .env
```

If port `5432` is free, keep the default values.

### 4. Create and start PostgreSQL with pgvector

The project database is created by Docker from `docker-compose.yml`. On first startup this creates:

- container: `creative_ai_postgres`
- database: `creative_ai`
- user: `postgres`
- password: `postgres`

```bash
docker compose up -d postgres
```

This is the recommended command for this repo.

On this machine, port `5432` is already used by another local PostgreSQL process, so use `5433` for this project:

```bash
POSTGRES_PORT=5433 docker compose up -d postgres
```

Then update `.env`:

```env
DATABASE_URL=postgresql+psycopg://postgres:postgres@localhost:5433/creative_ai
```

Equivalent raw Docker command, if you do not want to use Compose:

```bash
docker run -d \
  --name creative_ai_postgres \
  -e POSTGRES_USER=postgres \
  -e POSTGRES_PASSWORD=postgres \
  -e POSTGRES_DB=creative_ai \
  -p 5433:5432 \
  -v creative_ai_postgres_data:/var/lib/postgresql/data \
  pgvector/pgvector:pg16
```

If you use this raw Docker command, keep `.env` on port `5433`:

```env
DATABASE_URL=postgresql+psycopg://postgres:postgres@localhost:5433/creative_ai
```

### 5. Run migrations

```bash
alembic upgrade head
```

### 6. Start the API server

```bash
uvicorn app.main:app --reload
```

The API will be available at:

```txt
http://127.0.0.1:8000
```

### 7. Check health

```bash
curl http://127.0.0.1:8000/health
```

Expected response:

```json
{"status":"ok"}
```

## Local Start With Alternate Postgres Port

Use this when another PostgreSQL instance already owns `5432`:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e .

cp .env.example .env
POSTGRES_PORT=5433 docker compose up -d postgres

DATABASE_URL=postgresql+psycopg://postgres:postgres@localhost:5433/creative_ai alembic upgrade head
DATABASE_URL=postgresql+psycopg://postgres:postgres@localhost:5433/creative_ai uvicorn app.main:app --reload
```

## Main API Flow

### 1. Create a project

```bash
curl -X POST http://127.0.0.1:8000/projects \
  -H 'Content-Type: application/json' \
  -d '{
    "name": "LinkedIn Personal Brand",
    "description": "Backend architecture and engineering content.",
    "goal": "Create strong posts from personal experience."
  }'
```

### 2. Index an Obsidian vault

```bash
curl -X POST http://127.0.0.1:8000/knowledge/index \
  -H 'Content-Type: application/json' \
  -d '{
    "path": "/path/to/obsidian/vault",
    "force": false
  }'
```

### 3. Create a workflow run

```bash
curl -X POST http://127.0.0.1:8000/runs \
  -H 'Content-Type: application/json' \
  -d '{
    "project_id": "PROJECT_UUID",
    "mode_key": "linkedin_post",
    "input_prompt": "I want to write about why SQL optimization should start before production breaks."
  }'
```

### 4. Start the run

```bash
curl -X POST http://127.0.0.1:8000/runs/RUN_UUID/start
```

This executes:

```txt
load_mode -> analyze_input -> retrieve_knowledge -> needs_external_research
-> research_web if needed -> generate_concepts -> rank_concepts -> generate_questions
```

The response includes generated concepts, clarification questions, and retrieved context.

### 5. Select a concept

```bash
curl -X POST http://127.0.0.1:8000/runs/RUN_UUID/select-concept \
  -H 'Content-Type: application/json' \
  -d '{
    "concept_id": "CONCEPT_UUID"
  }'
```

### 6. Submit answers and finalize

```bash
curl -X POST http://127.0.0.1:8000/runs/RUN_UUID/answers \
  -H 'Content-Type: application/json' \
  -d '{
    "answers": [
      {
        "question_id": "QUESTION_UUID",
        "answer_text": "This happened in a SaaS reporting page where filters became slow because the schema was not designed around future query patterns."
      }
    ]
  }'
```

This resumes the workflow:

```txt
refine_selected_concept -> evaluate_output -> improve_output if needed -> save_markdown
```

### 7. Get full run state

```bash
curl http://127.0.0.1:8000/runs/RUN_UUID
```

The response includes:

- run status
- extracted intent
- retrieved context
- concepts
- concept versions
- questions
- answers
- evaluations
- final output
- Markdown export path

## API Endpoints

Health:

- `GET /health`

Projects:

- `POST /projects`
- `GET /projects`
- `GET /projects/{project_id}`
- `PATCH /projects/{project_id}`
- `POST /projects/{project_id}/archive`
- `GET /projects/{project_id}/runs`

Modes:

- `GET /modes`
- `GET /modes/{mode_key}`

Mode proposals:

- `POST /mode-proposals`
- `GET /mode-proposals/{proposal_id}`
- `PATCH /mode-proposals/{proposal_id}`
- `POST /mode-proposals/{proposal_id}/regenerate`
- `POST /mode-proposals/{proposal_id}/accept`

Knowledge:

- `POST /knowledge/index`
- `POST /knowledge/search`

Runs:

- `POST /runs`
- `POST /runs/{run_id}/start`
- `GET /runs/{run_id}`
- `PATCH /runs/{run_id}/prompt`
- `POST /runs/{run_id}/select-concept`
- `POST /runs/{run_id}/answers`
- `POST /runs/{run_id}/evaluate`

Concepts:

- `GET /concepts/{concept_id}`

## Markdown Export

Final outputs are exported to Markdown.

If `OBSIDIAN_VAULT_PATH` is configured, mode save paths are resolved inside that vault. For example:

```txt
{OBSIDIAN_VAULT_PATH}/Generated/LinkedIn/2026-05-14-sql-optimization.md
```

If no vault path is configured, exports go to:

```txt
generated_outputs/
```

Generated Markdown includes:

- frontmatter metadata
- final output
- context sources used
- evaluation score
- critique and suggestions
- run and concept IDs

## Utility Scripts

List available modes:

```bash
python -m app.scripts.seed_modes
```

Index a vault from the CLI:

```bash
python -m app.scripts.index_obsidian /path/to/vault --force
```

## Development Checks

Compile Python files:

```bash
python -m compileall -q app alembic
```

Run migrations:

```bash
alembic upgrade head
```

Check app import:

```bash
python -c "from app.main import app; print(app.title)"
```

## Current Scope

Implemented in this version:

- project management
- mode loading
- Markdown/Obsidian indexing
- pgvector search
- workflow run creation
- concept generation
- clarification questions
- selected concept refinement
- rubric evaluation
- improvement loop
- final output persistence
- Markdown export
- run history and inspection

Not included yet:

- authentication
- multi-user accounts
- background job queue
- image generation
- payments
- graph visualization UI
- team collaboration
- production deployment manifests
