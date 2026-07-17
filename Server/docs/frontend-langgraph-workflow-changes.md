# Frontend Changes for the LangGraph Workflow Runtime

This backend now executes creative runs through a real LangGraph workflow. The public API shape is intentionally close to the previous flow, but the frontend should treat runs as resumable graph executions rather than one-off API calls.

## What Changed in the Backend

The workflow is now modeled as this graph:

```txt
START
  -> load_mode
  -> analyze_input
  -> retrieve_knowledge
  -> needs_external_research
  -> research_web, if needed
  -> generate_concepts
  -> rank_concepts
  -> generate_questions
  -> wait_for_user_selection_and_answers
  -> refine_selected_concept
  -> evaluate_output
  -> improve_output, if score < 4.0 and max improvements not reached
  -> evaluate_output
  -> save_markdown
  -> END
```

`wait_for_user_selection_and_answers` is a real LangGraph interrupt node. The backend pauses there after concepts and questions are generated. When the user selects a concept and submits answers, the backend resumes the graph with:

```ts
{
  selected_concept_id: string;
  user_answers: Record<string, string>;
}
```

LangGraph checkpointing is currently in-memory for live resume. The backend also stores a graph state snapshot in `workflow_runs.metadata.langgraph` so the run can still finish after a server restart by rebuilding the finish phase from Postgres.

## Existing API Flow to Keep

The frontend should keep this high-level flow:

```txt
POST /runs
POST /runs/{run_id}/start
GET /runs/{run_id}
POST /runs/{run_id}/select-concept
POST /runs/{run_id}/answers
GET /runs/{run_id}
```

No new required endpoint is needed for the first frontend update.

## Type Changes

Keep `WorkflowRun` as the full run detail response from:

```txt
GET /runs/{run_id}
POST /runs/{run_id}/answers
```

Use a separate type for start responses:

```ts
export interface RunStartResponse {
  run_id: string;
  status: RunStatus;
  concepts: Concept[];
  questions: Question[];
  retrieved_context?: RetrievedContext | null;
}
```

Do not type `POST /runs/{run_id}/start` as `WorkflowRun`. It does not return full project/run metadata.

Recommended `RunStatus` values:

```ts
export type RunStatus =
  | "created"
  | "analyzing_input"
  | "retrieving_context"
  | "concepts_generated"
  | "waiting_for_user_answers"
  | "refining"
  | "evaluating"
  | "needs_improvement"
  | "finalized"
  | "failed";
```

## API Client Changes

The API client should catch network-level fetch failures and convert them into a normal UI error. Without this, browser failures show as raw `Failed to fetch` errors in the Next.js dev overlay.

Recommended behavior:

```ts
try {
  response = await fetch(url, options);
} catch (error) {
  throw new ApiError(
    `Could not reach backend API at ${baseUrl}. Check that Uvicorn is running and NEXT_PUBLIC_API_BASE_URL is correct.`,
    0,
    "NETWORK_ERROR",
    error
  );
}
```

## Start Run UX

`POST /runs/{run_id}/start` is still synchronous. It can take a while because it may call:

- the text model for input analysis
- the embedding model for context retrieval
- the text model for concept generation
- the text model for question generation

Frontend behavior should be:

```txt
Creating run...
Retrieving context and generating concepts...
Navigate to /runs/{run_id}
```

The form submit handler should catch `mutateAsync` errors and render an inline error instead of throwing.

## Run Detail UX

The run detail page should treat `waiting_for_user_answers` as the main interactive pause state.

When status is `waiting_for_user_answers`, show:

- generated concepts
- retrieved context summary/sources
- clarification questions
- concept selection action
- answer form

When status is `finalized`, show:

- final output
- latest selected concept version
- evaluation score and critique
- exported Markdown path, if available

When status is `failed`, show:

- user-friendly failure message
- technical details from `run.metadata.errors`, if available

## Polling Changes

Current backend endpoints are synchronous, so polling is only partially useful today. Still, the frontend should poll for these active statuses so it is ready for background execution later:

```ts
const pollingStatuses: RunStatus[] = [
  "created",
  "analyzing_input",
  "retrieving_context",
  "concepts_generated",
  "refining",
  "evaluating",
  "needs_improvement"
];
```

Do not poll indefinitely for:

```txt
waiting_for_user_answers
finalized
failed
```

`waiting_for_user_answers` is not a loading state. It is a user action state.

## Graph Metadata Display

`WorkflowRun.metadata` may now contain:

```json
{
  "langgraph": {
    "runtime": "langgraph",
    "thread_id": "RUN_UUID",
    "status": "waiting_for_user",
    "next_node": "wait_for_user_selection_and_answers",
    "state_snapshot": {}
  }
}
```

The frontend does not need to render `state_snapshot`. It is mainly a backend recovery/debugging field.

Useful fields for the UI:

- `metadata.langgraph.runtime`
- `metadata.langgraph.status`
- `metadata.langgraph.next_node`

Suggested display:

```txt
Workflow runtime: LangGraph
Next step: Waiting for user answers
```

## Timeline Mapping

The run timeline should map backend statuses to graph nodes:

```txt
created                  -> queued/load_mode
analyzing_input          -> analyze_input
retrieving_context       -> retrieve_knowledge
concepts_generated       -> generate_concepts/rank_concepts
waiting_for_user_answers -> wait_for_user_selection_and_answers
refining                 -> refine_selected_concept
evaluating               -> evaluate_output
needs_improvement        -> improve_output
finalized                -> save_markdown
failed                   -> failed
```

This keeps the UI aligned with the real graph instead of showing generic loading text.

## Future Frontend Upgrade

The next backend step should be background execution for long-running graph calls:

```txt
POST /runs/{run_id}/start -> returns immediately with status
frontend polls GET /runs/{run_id}
```

If that is added, the frontend will only need to change start/answer submit behavior:

- call mutation
- navigate immediately to run page
- poll until `waiting_for_user_answers`, `finalized`, or `failed`

For now, keep the current synchronous mutation flow but make the UI tolerant of long requests.
