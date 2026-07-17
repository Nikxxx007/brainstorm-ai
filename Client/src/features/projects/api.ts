import { endpoints } from "@/lib/api/endpoints";
import { http } from "@/lib/api/client";
import type { CreateProjectInput, Project, WorkflowRun } from "@/lib/types/api";

export function getProjects() {
  return http.get<Project[]>(endpoints.projects);
}

export function getProject(projectId: string) {
  return http.get<Project>(endpoints.project(projectId));
}

export function createProject(input: CreateProjectInput) {
  return http.post<Project, CreateProjectInput>(endpoints.projects, input);
}

export function updateProject(projectId: string, input: Partial<CreateProjectInput>) {
  return http.patch<Project, Partial<CreateProjectInput>>(endpoints.project(projectId), input);
}

export function archiveProject(projectId: string) {
  return http.post<Project, Record<string, never>>(endpoints.archiveProject(projectId), {});
}

export function getProjectRuns(projectId: string) {
  return http.get<WorkflowRun[]>(endpoints.projectRuns(projectId));
}
