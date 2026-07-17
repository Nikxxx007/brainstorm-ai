import { endpoints } from "@/lib/api/endpoints";
import { http } from "@/lib/api/client";
import type { Concept, CreateRunInput, CreateRunResponse, Evaluation, RunStartResponse, WorkflowRun } from "@/lib/types/api";

export function createRun(input: CreateRunInput) {
  return http.post<CreateRunResponse, CreateRunInput>(endpoints.runs, input);
}

export function startRun(runId: string) {
  return http.post<RunStartResponse, Record<string, never>>(endpoints.startRun(runId), {});
}

export function getRun(runId: string) {
  return http.get<WorkflowRun>(endpoints.run(runId));
}

export function updateRunPrompt(runId: string, inputPrompt: string) {
  return http.patch<WorkflowRun, { input_prompt: string }>(`${endpoints.run(runId)}/prompt`, {
    input_prompt: inputPrompt
  });
}

export function selectConcept(runId: string, conceptId: string) {
  return http.post<Concept, { concept_id: string }>(endpoints.selectConcept(runId), {
    concept_id: conceptId
  });
}

export function submitAnswers(
  runId: string,
  answers: Array<{ question_id: string; answer_text: string }>
) {
  return http.post<WorkflowRun, { answers: Array<{ question_id: string; answer_text: string }> }>(
    endpoints.submitAnswers(runId),
    { answers }
  );
}

export function regenerateConcepts(runId: string, instruction?: string) {
  return http.post<WorkflowRun, { instruction?: string }>(endpoints.regenerateConcepts(runId), {
    instruction
  });
}

export function evaluateRun(runId: string) {
  return http.post<Evaluation, Record<string, never>>(endpoints.evaluateRun(runId), {});
}
