import { CalendarDays, GitBranch } from "lucide-react";
import { formatDateTime } from "@/lib/utils/dates";
import type { RunStatus, WorkflowRun } from "@/lib/types/api";
import { titleFromKey } from "@/lib/utils/text";

const graphNodeByStatus: Record<RunStatus, string> = {
  created: "queued",
  analyzing_input: "analyze_input",
  retrieving_context: "retrieve_context",
  concepts_generated: "generate_concepts",
  waiting_for_user_answers: "wait_for_user",
  refining: "refine_concept",
  evaluating: "evaluate_concept",
  needs_improvement: "improve_concept",
  finalized: "save_output",
  failed: "failed"
};

function asRecord(value: unknown): Record<string, unknown> | null {
  return value && typeof value === "object" && !Array.isArray(value) ? (value as Record<string, unknown>) : null;
}

function getLangGraphMetadata(metadata: WorkflowRun["metadata"]) {
  const langGraph = asRecord(metadata?.langgraph);
  if (!langGraph) {
    return null;
  }

  return {
    runtime: typeof langGraph.runtime === "string" ? langGraph.runtime : null,
    status: typeof langGraph.status === "string" ? langGraph.status : null,
    nextNode: typeof langGraph.next_node === "string" ? langGraph.next_node : null
  };
}

function formatRuntime(value?: string | null) {
  if (!value) {
    return "Workflow runtime unavailable";
  }

  return value.toLowerCase() === "langgraph" ? "LangGraph" : titleFromKey(value);
}

function formatGraphStep(value?: string | null) {
  if (!value) {
    return "No next graph node";
  }

  if (value === "wait_for_user") {
    return "Waiting for user answers";
  }

  return titleFromKey(value);
}

function safeMetadataForDisplay(metadata: WorkflowRun["metadata"]) {
  if (!metadata || Object.keys(metadata).length === 0) {
    return null;
  }

  const safeMetadata: Record<string, unknown> = { ...metadata };
  const langGraph = asRecord(metadata.langgraph);
  if (langGraph) {
    const safeLangGraph: Record<string, unknown> = { ...langGraph };
    delete safeLangGraph.state_snapshot;
    safeMetadata.langgraph = safeLangGraph;
  }

  return safeMetadata;
}

export function RunTimeline({ run }: { run: WorkflowRun }) {
  const langGraph = getLangGraphMetadata(run.metadata);
  const safeMetadata = safeMetadataForDisplay(run.metadata);
  const graphNode = graphNodeByStatus[run.status];
  const nextNode = langGraph?.nextNode ?? (run.status === "waiting_for_user_answers" ? graphNode : null);

  return (
    <div className="rounded-lg border bg-surface p-4">
      <h2 className="mb-3 text-sm font-bold">Workflow Runtime</h2>
      <div className="space-y-3 text-sm">
        <div className="flex gap-2 text-muted-foreground">
          <CalendarDays className="mt-0.5 h-4 w-4 shrink-0" />
          <div>
            <p>Created {formatDateTime(run.created_at)}</p>
            {run.updated_at && <p>Updated {formatDateTime(run.updated_at)}</p>}
          </div>
        </div>
        <div className="flex gap-2 rounded-md border bg-background/70 p-3">
          <GitBranch className="mt-0.5 h-4 w-4 shrink-0 text-primary" />
          <div className="space-y-1 text-muted-foreground">
            <p>Workflow runtime: {formatRuntime(langGraph?.runtime)}</p>
            <p>Graph node: {graphNode}</p>
            <p>Next step: {formatGraphStep(nextNode)}</p>
            {langGraph?.status && <p>Graph status: {formatGraphStep(langGraph.status)}</p>}
          </div>
        </div>
        {safeMetadata && (
          <pre className="max-h-48 overflow-auto rounded-md bg-background p-3 font-mono text-xs leading-5 text-muted-foreground">
            {JSON.stringify(safeMetadata, null, 2)}
          </pre>
        )}
      </div>
    </div>
  );
}
