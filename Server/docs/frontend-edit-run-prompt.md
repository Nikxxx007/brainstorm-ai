# Frontend Changes: Edit Prompt For Paused Runs

## Goal

Allow the user to edit a run prompt after a run has started but before it is finalized.

This is a reset operation, not an in-place mutation of existing generated concepts. When the
prompt changes, the backend clears generated artifacts and puts the run back into `created` so the
workflow can be started again with the new prompt.

## Endpoint

```http
PATCH /runs/{runId}/prompt
```

Request:

```json
{
  "input_prompt": "Updated prompt text"
}
```

Response: full `RunRead`.

## Allowed Statuses

The backend allows editing in these statuses:

```ts
const PROMPT_EDITABLE_STATUSES = [
  "created",
  "failed",
  "concepts_generated",
  "waiting_for_user_answers",
];
```

The backend rejects edits for active/final states such as:

```txt
analyzing_input
retrieving_context
refining
evaluating
needs_improvement
finalized
```

## Backend Behavior

When the prompt actually changes, the backend:

- updates `workflow_runs.input_prompt`
- sets `workflow_runs.status = "created"`
- clears `extracted_intent`
- clears `retrieved_context`
- clears `final_output`
- deletes generated `questions`
- deletes generated `concepts`
- cascades concept versions, evaluations, and answers through database relationships
- removes stale LangGraph metadata/checkpoint pointer from `metadata.langgraph`
- increments `metadata.prompt_revision`
- stores `metadata.last_prompt_edit`

For auto-mode runs, the accepted generated mode config stays attached to the run. The prompt edit
does not regenerate the mode proposal. If the prompt changes the workflow type significantly, the
frontend should recommend creating a new auto proposal instead.

## UI Flow

On a run page, show an `Edit prompt` action only when:

```ts
PROMPT_EDITABLE_STATUSES.includes(run.status)
```

Suggested interaction:

```txt
Edit prompt
  -> modal or inline editor
  -> user saves
  -> PATCH /runs/{runId}/prompt
  -> replace run state with response
  -> show "Start again" action
  -> POST /runs/{runId}/start
```

Use clear UI copy because this removes generated work:

```txt
Changing the prompt will clear generated concepts, questions, answers, retrieved context, and
evaluations for this run. The run will return to draft state and can be started again.
```

## Error Handling

If the backend returns:

```json
{
  "error": {
    "code": "INVALID_WORKFLOW_STATE",
    "message": "Run prompt can only be edited before finalization while the workflow is paused.",
    "details": {
      "status": "evaluating"
    }
  }
}
```

Then hide/disable the editor and tell the user the run is currently busy or finalized.

## Type Updates

Add API method:

```ts
export async function updateRunPrompt(runId: string, inputPrompt: string) {
  return apiClient<RunRead>(`/runs/${runId}/prompt`, {
    method: "PATCH",
    body: JSON.stringify({ input_prompt: inputPrompt }),
  });
}
```

If your frontend models server fields in camelCase, map:

```ts
input_prompt -> inputPrompt
```

## After Save

After successful prompt edit:

- concepts list should be empty
- questions list should be empty
- evaluations list should be empty
- retrieved context should be null
- run status should be `created`

The next user action should be the same as a new run:

```ts
await startRun(run.id);
```
