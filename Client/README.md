# Brainstorm AI Client

Frontend for a personal AI creative workflow system.

This is not a chatbot UI. It is a project-based creative workbench that makes the AI workflow visible and controllable:

- project
- mode
- workflow step
- retrieved context
- generated concepts
- clarification questions
- selected concept
- quality evaluation
- final output

The app is designed to work with a local backend API, defaulting to `http://127.0.0.1:8000`.

## Tech Stack

- Next.js 15 App Router
- React 19
- TypeScript
- Tailwind CSS
- TanStack Query
- Zustand
- React Hook Form
- Zod
- Lucide React
- date-fns

## How To Start

Install dependencies:

```bash
npm install
```

Create a local environment file:

```bash
cp .env.local.example .env.local
```

Start the backend API separately. The frontend expects it at:

```txt
http://127.0.0.1:8000
```

Start the frontend dev server:

```bash
npm run dev
```

Open:

```txt
http://localhost:3000
```

## Environment

The app reads the backend URL from:

```txt
NEXT_PUBLIC_API_BASE_URL
```

Example:

```env
NEXT_PUBLIC_API_BASE_URL=http://127.0.0.1:8000
```

If the variable is missing, the client falls back to `http://127.0.0.1:8000`.

## Available Scripts

```bash
npm run dev
```

Starts the Next.js development server.

```bash
npm run build
```

Creates a production build.

```bash
npm run start
```

Starts the production server after `npm run build`.

```bash
npm run lint
```

Runs ESLint.

```bash
npm run typecheck
```

Runs TypeScript without emitting files.

## Main Routes

| Route | Purpose |
| --- | --- |
| `/` | Redirects to `/projects` |
| `/projects` | Project list |
| `/projects/new` | Create a project |
| `/projects/[projectId]` | Project overview and recent runs |
| `/projects/[projectId]/runs/new` | Create and start a workflow run |
| `/runs/[runId]` | Main workflow workspace |
| `/knowledge` | Index and search the knowledge base |
| `/modes` | Browse workflow modes |
| `/modes/[modeKey]` | Inspect mode rules |
| `/settings` | Backend health and configuration |

## How The App Works

The product flow is project-first:

```txt
Project
-> Mode
-> Prompt
-> Context retrieval
-> Concept comparison
-> Clarification questions
-> Refinement
-> Evaluation
-> Final output
```

The frontend keeps server data in TanStack Query and uses Zustand only for local UI state such as collapsed panels.

### Project Flow

1. User opens `/projects`.
2. User creates or selects a project.
3. Project detail shows the goal, recent runs, and suggested modes.
4. User starts a new run from the project.

### Run Flow

1. User selects a workflow mode.
2. User enters a rough prompt.
3. Frontend calls `POST /runs`.
4. Frontend calls `POST /runs/{run_id}/start`.
5. User lands on `/runs/{runId}`.
6. The run workspace shows:
   - workflow status stepper
   - original prompt
   - retrieved context
   - concept comparison
   - clarification questions
   - answer form
   - final output
   - evaluation panel
   - sources and metadata

The run detail page polls every 2 seconds while a run is in one of these processing states:

```txt
analyzing_input
retrieving_context
refining
evaluating
```

### Knowledge Flow

The knowledge page supports two actions:

- index a local Obsidian or Markdown vault with `POST /knowledge/index`
- test semantic search with `POST /knowledge/search`

Search results use the same retrieved chunk display as workflow runs so the user can inspect what context may influence generation.

### Modes Flow

Modes are read-only workflow skill definitions. A mode controls retrieval rules, required inputs, concept generation, clarification focus, and quality criteria.

## Project Structure

```txt
.
+-- src
|   +-- app
|   |   +-- layout.tsx
|   |   +-- page.tsx
|   |   +-- projects
|   |   +-- runs
|   |   +-- knowledge
|   |   +-- modes
|   |   +-- settings
|   +-- components
|   |   +-- layout
|   |   +-- providers
|   |   +-- ui
|   +-- features
|   |   +-- projects
|   |   +-- modes
|   |   +-- runs
|   |   +-- knowledge
|   |   +-- evaluation
|   +-- lib
|   |   +-- api
|   |   +-- types
|   |   +-- utils
|   +-- stores
+-- .env.local.example
+-- eslint.config.mjs
+-- next.config.ts
+-- package.json
+-- tailwind.config.ts
+-- tsconfig.json
```

## Important Directories

### `src/app`

Next.js App Router routes. Page files stay thin and delegate real UI logic to feature components.

### `src/components/layout`

Shared app shell and structural components:

- `AppShell`
- `LeftSidebar`
- `TopBar`
- `PageHeader`
- `EmptyState`
- `LoadingState`
- `ErrorState`
- `SettingsPanel`

### `src/components/ui`

Small shadcn-style primitives used across features:

- button
- badge
- card
- input
- textarea
- select
- checkbox
- label

### `src/features/projects`

Project API calls, hooks, and UI:

- project list
- project cards
- project creation form
- project overview
- project run history

### `src/features/modes`

Workflow mode API calls, hooks, and UI:

- mode cards
- mode selector
- mode detail page
- mode badges

### `src/features/runs`

Core workflow UI:

- new run form
- run workspace
- workflow stepper
- run status badge
- prompt panel
- concept comparison
- concept cards
- questions panel
- answer form
- final output panel
- run metadata timeline

### `src/features/knowledge`

Knowledge base UI:

- vault indexing form
- semantic search panel
- retrieved context panel
- retrieved chunk cards
- source list

### `src/features/evaluation`

Quality evaluation UI:

- total score
- criteria list
- critique
- suggestions

### `src/lib/api`

Typed backend client and endpoint map:

- `client.ts` defines `apiClient`, `http`, `ApiError`, and API base URL handling.
- `endpoints.ts` centralizes all backend endpoint paths.
- `useHealth.ts` provides the backend health query.

### `src/lib/types`

Shared TypeScript types for backend response data:

- projects
- modes
- workflow runs
- concepts
- questions
- answers
- evaluations
- retrieved context
- knowledge search and indexing

### `src/stores`

Zustand state for local workspace UI only. Server data should stay in TanStack Query.

## Backend API Contract

The frontend expects these endpoints:

### Health

```txt
GET /health
```

### Projects

```txt
GET /projects
POST /projects
GET /projects/{project_id}
PATCH /projects/{project_id}
POST /projects/{project_id}/archive
GET /projects/{project_id}/runs
```

### Modes

```txt
GET /modes
GET /modes/{mode_key}
```

### Runs

```txt
POST /runs
POST /runs/{run_id}/start
GET /runs/{run_id}
POST /runs/{run_id}/select-concept
POST /runs/{run_id}/answers
POST /runs/{run_id}/regenerate-concepts
POST /runs/{run_id}/evaluate
```

### Knowledge

```txt
POST /knowledge/index
POST /knowledge/search
```

## State Management

Server state:

```txt
TanStack Query
```

Used for projects, modes, runs, knowledge operations, and health checks.

Local UI state:

```txt
Zustand
```

Used for:

- left sidebar collapsed state
- right context panel collapsed state

Forms:

```txt
React Hook Form + Zod
```

Used for:

- project creation
- new run creation
- clarification answers
- knowledge indexing
- knowledge search

## Styling

The interface uses Tailwind CSS with CSS variables in `src/app/globals.css`.

The visual direction is a practical creative production workspace:

- persistent navigation
- dense but readable cards
- visible workflow status
- comparable concept cards
- right-side context and evaluation panel
- no primary chat interface

## Verification

Run before shipping changes:

```bash
npm run lint
npm run typecheck
npm run build
```

## Notes

- The backend must be running for data-backed pages to load.
- The frontend does not expose API keys.
- The knowledge vault path is passed to the backend because the backend needs local filesystem access.
- Generated build and type artifacts are ignored by Git.
