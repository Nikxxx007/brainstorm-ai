"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  createRun,
  evaluateRun,
  getRun,
  regenerateConcepts,
  selectConcept,
  startRun,
  submitAnswers,
  updateRunPrompt
} from "@/features/runs/api";
import { projectKeys } from "@/features/projects/hooks/useProjects";
import type { CreateRunInput, RunStatus } from "@/lib/types/api";

export const runKeys = {
  detail: (runId: string) => ["runs", runId] as const
};

const pollingStatuses: RunStatus[] = [
  "created",
  "analyzing_input",
  "retrieving_context",
  "concepts_generated",
  "refining",
  "evaluating",
  "needs_improvement"
];

export function useRun(runId?: string) {
  return useQuery({
    queryKey: runKeys.detail(runId ?? ""),
    queryFn: () => getRun(runId!),
    enabled: Boolean(runId),
    refetchInterval: (query) => {
      const status = query.state.data?.status;
      return status && pollingStatuses.includes(status) ? 2000 : false;
    }
  });
}

export function useCreateRun() {
  return useMutation({
    mutationFn: (input: CreateRunInput) => createRun(input)
  });
}

export function useStartRun() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (runId: string) => startRun(runId),
    onSuccess: (run) => {
      void queryClient.invalidateQueries({ queryKey: runKeys.detail(run.run_id) });
    }
  });
}

export function useUpdateRunPrompt(runId: string, projectId?: string) {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (inputPrompt: string) => updateRunPrompt(runId, inputPrompt),
    onSuccess: (run) => {
      queryClient.setQueryData(runKeys.detail(runId), run);
      if (projectId) {
        void queryClient.invalidateQueries({ queryKey: projectKeys.runs(projectId) });
      }
    }
  });
}

export function useSelectConcept(runId: string, projectId?: string) {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (conceptId: string) => selectConcept(runId, conceptId),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: runKeys.detail(runId) });
      if (projectId) {
        void queryClient.invalidateQueries({ queryKey: projectKeys.runs(projectId) });
      }
    }
  });
}

export function useSubmitAnswers(runId: string, projectId?: string) {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (answers: Array<{ question_id: string; answer_text: string }>) =>
      submitAnswers(runId, answers),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: runKeys.detail(runId) });
      if (projectId) {
        void queryClient.invalidateQueries({ queryKey: projectKeys.runs(projectId) });
      }
    }
  });
}

export function useRegenerateConcepts(runId: string, projectId?: string) {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (instruction?: string) => regenerateConcepts(runId, instruction),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: runKeys.detail(runId) });
      if (projectId) {
        void queryClient.invalidateQueries({ queryKey: projectKeys.runs(projectId) });
      }
    }
  });
}

export function useEvaluateRun(runId: string) {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: () => evaluateRun(runId),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: runKeys.detail(runId) });
    }
  });
}
