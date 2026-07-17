"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { Loader2, PanelRightClose, PanelRightOpen, Play, Plus } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { ErrorState } from "@/components/layout/ErrorState";
import { LoadingState } from "@/components/layout/LoadingState";
import { ApiError } from "@/lib/api/client";
import { EvaluationPanel } from "@/features/evaluation/components/EvaluationPanel";
import { KnowledgeSourceList } from "@/features/knowledge/components/KnowledgeSourceList";
import { RetrievedContextPanel } from "@/features/knowledge/components/RetrievedContextPanel";
import { useMode } from "@/features/modes/hooks/useModes";
import { useProject, useProjectRuns } from "@/features/projects/hooks/useProjects";
import { ProjectRunsList } from "@/features/projects/components/ProjectRunsList";
import { AnswerForm } from "@/features/runs/components/AnswerForm";
import { ConceptComparison } from "@/features/runs/components/ConceptComparison";
import { FinalOutputPanel } from "@/features/runs/components/FinalOutputPanel";
import { PromptPanel } from "@/features/runs/components/PromptPanel";
import { QuestionsPanel } from "@/features/runs/components/QuestionsPanel";
import { RunFailurePanel } from "@/features/runs/components/RunFailurePanel";
import { RunStatusBadge } from "@/features/runs/components/RunStatusBadge";
import { RunTimeline } from "@/features/runs/components/RunTimeline";
import { SelectedConceptVersionPanel } from "@/features/runs/components/SelectedConceptVersionPanel";
import { WorkflowStepper } from "@/features/runs/components/WorkflowStepper";
import {
  useEvaluateRun,
  useRegenerateConcepts,
  useRun,
  useSelectConcept,
  useStartRun,
  useSubmitAnswers,
  useUpdateRunPrompt
} from "@/features/runs/hooks/useRuns";
import { cn } from "@/lib/utils/cn";
import { titleFromKey, truncateText } from "@/lib/utils/text";
import { useWorkspaceStore } from "@/stores/workspace-store";
import type { RunStatus } from "@/lib/types/api";

function getGeneratedModeName(metadata: Record<string, unknown> | null | undefined) {
  const generatedModeConfig = metadata?.generated_mode_config;
  if (!generatedModeConfig || typeof generatedModeConfig !== "object" || Array.isArray(generatedModeConfig)) {
    return null;
  }

  const name = (generatedModeConfig as Record<string, unknown>).name;
  return typeof name === "string" && name.trim().length > 0 ? name : null;
}

const promptEditableStatuses: RunStatus[] = [
  "created",
  "failed",
  "concepts_generated",
  "waiting_for_user_answers"
];

export function RunWorkspace({ runId }: { runId: string }) {
  const runQuery = useRun(runId);
  const run = runQuery.data;
  const projectQuery = useProject(run?.project_id);
  const projectRunsQuery = useProjectRuns(run?.project_id);
  const modeQuery = useMode(run?.mode_key);
  const selectConcept = useSelectConcept(runId, run?.project_id);
  const submitAnswers = useSubmitAnswers(runId, run?.project_id);
  const regenerateConcepts = useRegenerateConcepts(runId, run?.project_id);
  const evaluateRun = useEvaluateRun(runId);
  const startRun = useStartRun();
  const updateRunPrompt = useUpdateRunPrompt(runId, run?.project_id);
  const [promptEditError, setPromptEditError] = useState<string | null>(null);
  const [promptEditBlockedMessage, setPromptEditBlockedMessage] = useState<string | null>(null);
  const [startAgainError, setStartAgainError] = useState<string | null>(null);
  const { rightPanelCollapsed, toggleRightPanel } = useWorkspaceStore();

  useEffect(() => {
    const status = run?.status;
    if (status && promptEditableStatuses.includes(status)) {
      setPromptEditBlockedMessage(null);
    }
  }, [run?.status]);

  if (runQuery.isLoading) {
    return <LoadingState label="Loading workflow run..." />;
  }

  if (runQuery.isError || !run) {
    return <ErrorState title="Could not load run" error={runQuery.error} />;
  }

  const loadedRun = run;
  const selectedConcept = loadedRun.concepts?.find((concept) => concept.selected);
  const latestEvaluation = loadedRun.evaluations?.[loadedRun.evaluations.length - 1] ?? null;
  const exportedMarkdownPath =
    typeof loadedRun.metadata?.exported_markdown_path === "string" ? loadedRun.metadata.exported_markdown_path : null;
  const leftRuns = (projectRunsQuery.data ?? []).filter((item) => item.id !== loadedRun.id).slice(0, 5);
  const isProcessing = ["analyzing_input", "retrieving_context", "refining", "evaluating", "needs_improvement"].includes(loadedRun.status);
  const isInteractivePause = loadedRun.status === "waiting_for_user_answers";
  const needsConceptSelection = isInteractivePause && !selectedConcept;
  const displayModeName =
    getGeneratedModeName(loadedRun.metadata) ?? modeQuery.data?.name ?? titleFromKey(loadedRun.mode_key);
  const canEditPrompt = promptEditableStatuses.includes(loadedRun.status) && !promptEditBlockedMessage;

  async function handleSavePromptEdit(nextPrompt: string) {
    try {
      setPromptEditError(null);
      setPromptEditBlockedMessage(null);
      await updateRunPrompt.mutateAsync(nextPrompt);
    } catch (error) {
      if (error instanceof ApiError && error.code === "INVALID_WORKFLOW_STATE") {
        setPromptEditBlockedMessage(
          "This run is currently busy or already finalized, so the prompt cannot be edited right now."
        );
        void runQuery.refetch();
        return;
      }

      setPromptEditError(error instanceof Error ? error.message : "Could not save prompt edit.");
    }
  }

  async function handleStartAgain() {
    try {
      setStartAgainError(null);
      await startRun.mutateAsync(loadedRun.id);
    } catch (error) {
      setStartAgainError(error instanceof Error ? error.message : "Could not start workflow again.");
    }
  }

  return (
    <div
      className={cn(
        "grid gap-5",
        rightPanelCollapsed ? "xl:grid-cols-[280px_1fr]" : "xl:grid-cols-[280px_minmax(0,1fr)_360px]"
      )}
    >
      <aside className="space-y-4">
        <Card>
          <CardHeader>
            <div className="flex flex-wrap items-center gap-2">
              <RunStatusBadge status={run.status} />
              <Badge variant="accent">{displayModeName}</Badge>
            </div>
            <CardTitle className="leading-snug">
              {projectQuery.data?.name ?? `Project ${run.project_id}`}
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-3 text-sm">
            <p className="text-muted-foreground">
              {projectQuery.data?.goal ? truncateText(projectQuery.data.goal, 160) : "Project goal unavailable."}
            </p>
            <div className="flex flex-wrap gap-2">
              <Button asChild size="sm">
                <Link href={`/projects/${run.project_id}/runs/new`}>
                  <Plus className="h-4 w-4" />
                  New Run
                </Link>
              </Button>
              <Button asChild size="sm" variant="outline">
                <Link href={`/projects/${run.project_id}`}>Project</Link>
              </Button>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Mode Info</CardTitle>
          </CardHeader>
          <CardContent className="space-y-2 text-sm text-muted-foreground">
            <p className="font-semibold text-foreground">{displayModeName}</p>
            {modeQuery.data?.description && <p>{modeQuery.data.description}</p>}
            {run.mode_proposal_id && (
              <p className="rounded-md bg-muted p-2 font-mono text-xs">Proposal {run.mode_proposal_id}</p>
            )}
          </CardContent>
        </Card>

        <section className="space-y-3">
          <h2 className="text-sm font-bold">Other Runs</h2>
          <ProjectRunsList runs={leftRuns} />
        </section>
      </aside>

      <div className="min-w-0 space-y-5">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h1 className="font-display text-3xl font-bold">Run Workspace</h1>
            <p className="mt-1 text-sm text-muted-foreground">
              Prompt to context retrieval, concepts, questions, refinement, evaluation, and final output.
            </p>
          </div>
          <Button variant="outline" onClick={toggleRightPanel}>
            {rightPanelCollapsed ? <PanelRightOpen className="h-4 w-4" /> : <PanelRightClose className="h-4 w-4" />}
            {rightPanelCollapsed ? "Show Context" : "Hide Context"}
          </Button>
        </div>

        <WorkflowStepper status={run.status} />

        {loadedRun.status === "created" && (
          <div className="space-y-3 rounded-lg border border-primary/25 bg-primary/10 p-4 text-sm text-primary">
            <div className="flex flex-col gap-3 md:flex-row md:items-center md:justify-between">
              <p className="font-semibold">
                This run is in draft state. Start it again to analyze the prompt, retrieve context, and generate concepts.
              </p>
              <Button type="button" onClick={() => void handleStartAgain()} disabled={startRun.isPending}>
                {startRun.isPending ? <Loader2 className="h-4 w-4 animate-spin" /> : <Play className="h-4 w-4" />}
                Start again
              </Button>
            </div>
            {startAgainError && (
              <p className="rounded-md border border-destructive/25 bg-destructive/10 p-3 text-destructive">
                {startAgainError}
              </p>
            )}
          </div>
        )}

        {isProcessing && (
          <div className="rounded-lg border border-accent/30 bg-accent/10 p-4 text-sm font-semibold text-accent">
            {(run.status === "analyzing_input" || run.status === "retrieving_context") &&
              "Analyzing prompt and retrieving context..."}
            {run.status === "refining" && "Refining selected concept..."}
            {run.status === "evaluating" && "Evaluating selected concept..."}
            {run.status === "needs_improvement" && "Improving concept after evaluation..."}
          </div>
        )}

        {isInteractivePause && (
          <div className="rounded-lg border border-primary/25 bg-primary/10 p-4 text-sm font-semibold text-primary">
            LangGraph is paused at user input. Choose a concept, answer the clarification questions, then resume refinement.
          </div>
        )}

        {run.status === "failed" && <RunFailurePanel run={run} />}

        {promptEditBlockedMessage && (
          <div className="rounded-lg border border-destructive/25 bg-destructive/10 p-4 text-sm font-semibold text-destructive">
            {promptEditBlockedMessage}
          </div>
        )}

        <PromptPanel
          prompt={run.input_prompt}
          extractedIntent={run.extracted_intent}
          canEditPrompt={canEditPrompt}
          savingPrompt={updateRunPrompt.isPending}
          promptEditError={promptEditError}
          onSavePromptEdit={handleSavePromptEdit}
        />

        <ConceptComparison
          runId={run.id}
          concepts={run.concepts ?? []}
          selectedConceptId={selectedConcept?.id}
          selecting={selectConcept.isPending}
          onSelectConcept={(conceptId) => selectConcept.mutateAsync(conceptId).then(() => undefined)}
          onRegenerate={() => regenerateConcepts.mutateAsync(undefined).then(() => undefined)}
        />

        <QuestionsPanel questions={run.questions ?? []} />
        <AnswerForm
          runId={run.id}
          questions={run.questions ?? []}
          submitting={submitAnswers.isPending}
          disabledReason={needsConceptSelection ? "Choose a concept before submitting answers." : undefined}
          onSubmitAnswers={(answers) => submitAnswers.mutateAsync(answers).then(() => undefined)}
        />
        {run.status === "finalized" && <SelectedConceptVersionPanel concept={selectedConcept} />}
        <FinalOutputPanel finalOutput={run.final_output} exportedMarkdownPath={exportedMarkdownPath} />
      </div>

      {!rightPanelCollapsed && (
        <aside className="space-y-4">
          <RetrievedContextPanel context={run.retrieved_context} />
          <EvaluationPanel
            evaluation={latestEvaluation}
            evaluating={evaluateRun.isPending}
            onReevaluate={() => evaluateRun.mutateAsync().then(() => undefined)}
          />
          <KnowledgeSourceList context={run.retrieved_context} />
          <RunTimeline run={run} />
        </aside>
      )}
    </div>
  );
}
